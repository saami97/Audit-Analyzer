"""Gap / conflict detector: compares an uploaded policy against an uploaded
regulation clause-by-clause and flags where the policy conflicts with,
partially covers, fully covers, or is silent on a regulatory requirement.

This is the key differentiator called out in the brainstorm: reframing the
tool from "ask a question, get an answer" to "find the risk" -- which
speaks directly to the problem statement's "inconsistent audit outcomes"
and "increased compliance risk" pain points.

For hackathon/demo scale we run the whole comparison in a single model
call over a bounded number of regulation clauses. A production version
would map-reduce this across batches for large regulations (e.g. full
GDPR) instead of capping clause count.
"""

import json
import re
import time
from typing import Optional

from .config import settings
from .llm import complete_chat
from .models import Citation, GapFinding
from .retrieval import hybrid_retrieve
from .store import vector_store

MAX_REGULATION_CLAUSES = 20
_ALLOWED_SEVERITIES = {"conflict", "gap", "partial", "aligned"}

GAP_ANALYSIS_SYSTEM = """You are AuditLens's gap-analysis engine. You compare a company \
policy against a regulation, clause by clause, and classify how well the policy covers \
each regulatory requirement.

For each regulation clause tag given, classify severity as exactly one of:
- "conflict": the policy text directly contradicts the regulation.
- "gap": the policy has no relevant provision at all for this regulation clause.
- "partial": the policy addresses the topic but does not fully satisfy the requirement.
- "aligned": the policy fully satisfies the regulation clause.

Use ONLY the excerpts provided. Do not use outside knowledge of the named regulation.

Respond with ONLY a JSON object of this exact shape, no other text:
{"summary": "<2-4 sentence executive summary of overall compliance posture>",
 "findings": [
   {"clause_tag": "<the R-tag>", "severity": "conflict|gap|partial|aligned",
    "matched_policy_tags": ["<P-tags used, if any>"],
    "explanation": "<one or two sentence justification citing what the policy does or doesn't say>"}
 ]}
"""


def _build_comparison_blocks(
    policy_doc_id: str, regulation_doc_id: str, focus_question: Optional[str]
) -> tuple[list[str], dict[str, dict]]:
    if focus_question:
        reg_matches = hybrid_retrieve(focus_question, [regulation_doc_id], top_k=MAX_REGULATION_CLAUSES)
        reg_records = [
            {"chunk_id": m.chunk_id, "text": m.text, "metadata": {
                "filename": m.filename, "heading_path": m.heading_path, "page": m.page, "doc_id": m.doc_id,
            }}
            for m in reg_matches
        ]
    else:
        reg_records = vector_store.get_doc_chunks([regulation_doc_id])[:MAX_REGULATION_CLAUSES]

    blocks: list[str] = []
    citation_lookup: dict[str, dict] = {}

    for i, reg in enumerate(reg_records, start=1):
        reg_tag = f"R{i}"
        meta = reg["metadata"]
        page = meta.get("page")
        page = None if page in (-1, None) else page
        citation_lookup[reg_tag] = {
            "chunk_id": reg["chunk_id"],
            "doc_id": meta["doc_id"],
            "filename": meta["filename"],
            "heading_path": meta["heading_path"],
            "page": page,
            "snippet": reg["text"][:400],
        }
        lines = [f"[{reg_tag}] REGULATION - {meta['filename']} > {meta['heading_path']}\n{reg['text']}"]

        matches = hybrid_retrieve(reg["text"], [policy_doc_id], top_k=settings.gap_policy_matches_per_clause)
        if matches:
            for j, m in enumerate(matches, start=1):
                p_tag = f"{reg_tag}P{j}"
                citation_lookup[p_tag] = {
                    "chunk_id": m.chunk_id,
                    "doc_id": m.doc_id,
                    "filename": m.filename,
                    "heading_path": m.heading_path,
                    "page": m.page,
                    "snippet": m.text[:400],
                }
                lines.append(f"[{p_tag}] POLICY - {m.filename} > {m.heading_path}\n{m.text}")
        else:
            lines.append("(no matching policy excerpt found in the uploaded policy)")

        blocks.append("\n".join(lines))

    return blocks, citation_lookup


def compare_documents(
    policy_doc_id: str, regulation_doc_id: str, focus_question: Optional[str] = None
) -> dict:
    start = time.time()
    blocks, citation_lookup = _build_comparison_blocks(policy_doc_id, regulation_doc_id, focus_question)

    if not blocks:
        return {
            "findings": [],
            "summary": "No regulation content was found to compare against. Upload a regulation document first.",
            "latency_ms": int((time.time() - start) * 1000),
        }

    user_content = (
        f"Focus question: {focus_question}\n\n" if focus_question else ""
    ) + "\n\n---\n\n".join(blocks)

    messages = [
        {"role": "system", "content": GAP_ANALYSIS_SYSTEM},
        {"role": "user", "content": user_content},
    ]
    raw_text = complete_chat(settings.generation_model, messages, max_tokens=2048)

    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    try:
        parsed = json.loads(match.group(0)) if match else {}
    except json.JSONDecodeError:
        parsed = {}

    summary = parsed.get("summary", "Gap analysis could not be parsed from the model response.")
    findings: list[GapFinding] = []

    for item in parsed.get("findings", []):
        reg_tag = item.get("clause_tag")
        reg_info = citation_lookup.get(reg_tag)
        if not reg_info:
            continue

        severity = item.get("severity", "gap")
        if severity not in _ALLOWED_SEVERITIES:
            severity = "gap"

        citations = [Citation(**reg_info)]
        policy_clause_label = None
        for tag in item.get("matched_policy_tags", []):
            info = citation_lookup.get(tag)
            if info:
                citations.append(Citation(**info))
                policy_clause_label = policy_clause_label or info["heading_path"]

        findings.append(
            GapFinding(
                severity=severity,
                regulation_clause=reg_info["heading_path"],
                policy_clause=policy_clause_label,
                explanation=item.get("explanation", ""),
                citations=citations,
            )
        )

    return {
        "findings": findings,
        "summary": summary,
        "latency_ms": int((time.time() - start) * 1000),
    }
