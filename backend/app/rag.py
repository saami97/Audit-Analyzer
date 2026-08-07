"""Core conversational RAG pipeline: retrieval -> grounded generation ->
independent grounding verification -> confidence scoring -> audit log.

Two Responsible-AI design choices worth calling out:

* The system prompt makes "not addressed in the document" a first-class,
  expected output rather than something the model has to be tricked into
  saying -- it is never rewarded for filling a gap with general knowledge.
* Grounding verification is a second, independent model call rather than
  trusting the generator's own citations. The generator that produced a
  claim is the worst judge of whether that claim is actually supported;
  a fresh pass with only the source text and the answer, no memory of why
  it was written, is a materially better hallucination check.

LLM calls go through litellm rather than a provider SDK directly, so
GENERATION_MODEL/GROUNDING_MODEL can point at any litellm-supported
provider ("anthropic/...", "openai/...", "gemini/...", ...) purely via
config -- swapping providers never touches this file.
"""

import json
import math
import os
import re
import time
from dataclasses import dataclass, field
from typing import Optional

import litellm

from . import audit_log
from .config import settings
from .models import Citation
from .retrieval import RetrievedChunk, hybrid_retrieve

_REFUSAL_MARKERS = [
    "do not address",
    "does not address",
    "not addressed in",
    "outside the scope",
    "no documents uploaded",
    "no matching content",
]

# litellm resolves provider credentials from the process environment based on the
# model's "<provider>/..." prefix. This map lets us fail fast with a clear message
# instead of surfacing litellm's raw auth error when a key is missing.
_PROVIDER_ENV_VARS = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "azure": "AZURE_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "vertex_ai": "GOOGLE_APPLICATION_CREDENTIALS",
    "groq": "GROQ_API_KEY",
    "mistral": "MISTRAL_API_KEY",
    "cohere": "COHERE_API_KEY",
    "bedrock": "AWS_ACCESS_KEY_ID",
}


def _provider_env_var(model: str) -> Optional[str]:
    provider = model.split("/", 1)[0] if "/" in model else "anthropic"
    return _PROVIDER_ENV_VARS.get(provider)


def has_provider_key(model: str) -> bool:
    """Used by the /api/health check -- true if the configured model's provider
    either needs no key (e.g. a local Ollama model) or its key is present."""
    env_var = _provider_env_var(model)
    return env_var is None or bool(os.environ.get(env_var))


def _ensure_provider_key(model: str) -> None:
    env_var = _provider_env_var(model)
    if env_var and not os.environ.get(env_var):
        raise RuntimeError(f"Model '{model}' requires {env_var} to be set. Add it to a .env file at the project root.")


def complete_chat(model: str, messages: list[dict], max_tokens: int) -> str:
    """Run one chat completion through litellm and return the response text."""
    _ensure_provider_key(model)
    try:
        resp = litellm.completion(model=model, messages=messages, max_tokens=max_tokens)
    except Exception as exc:
        raise RuntimeError(f"LLM call to '{model}' failed: {exc}") from exc
    return (resp.choices[0].message.content or "").strip()


SYSTEM_PROMPT = """You are AuditLens, a compliance co-pilot that helps auditors interpret \
uploaded policy and regulatory documents.

Rules you must follow strictly:
1. Answer ONLY using the numbered context excerpts provided below. Never use outside \
knowledge, training data, or assumptions about what a "typical" policy says.
2. Every factual claim must be followed by a citation marker like [1] or [2] referencing \
the excerpt number it came from. If you combine multiple excerpts, cite all of them.
3. If the provided context does not address the question, say so explicitly, e.g. \
"The uploaded document(s) do not address this." Do not guess or fill the gap with general \
knowledge.
4. You interpret policy text; you do not give legal advice and do not make final compliance \
determinations. Where judgment is required, note that the finding should be confirmed by a \
qualified compliance officer.
5. Be concise. Auditors are reading this during fieldwork, not for prose quality.
"""

GROUNDING_PROMPT = """You are a strict fact-checking verifier. Given source excerpts and a \
generated answer, judge whether every factual claim in the answer is directly supported by \
the excerpts.

Respond with ONLY a compact JSON object, no other text:
{{"grounded": true|false, "confidence": <0.0-1.0>, "reason": "<one short sentence>"}}

Source excerpts:
{context}

Generated answer:
{answer}
"""


@dataclass
class SessionState:
    turns: list[dict] = field(default_factory=list)
    summary: str = ""


_sessions: dict[str, SessionState] = {}


def _get_session(session_id: str) -> SessionState:
    return _sessions.setdefault(session_id, SessionState())


def _is_refusal(answer: str) -> bool:
    lowered = answer.lower()
    return any(marker in lowered for marker in _REFUSAL_MARKERS)


def _format_context(chunks: list[RetrievedChunk]) -> str:
    lines = []
    for i, c in enumerate(chunks, start=1):
        page_str = f", page {c.page}" if c.page else ""
        lines.append(f"[{i}] {c.filename} > {c.heading_path}{page_str}\n{c.text}")
    return "\n\n".join(lines)


def _parse_cited_indices(answer: str, n: int) -> list[int]:
    found: list[int] = []
    for m in re.finditer(r"\[(\d+)\]", answer):
        idx = int(m.group(1))
        if 1 <= idx <= n and idx not in found:
            found.append(idx)
    return found


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _retrieval_confidence(chunks: list[RetrievedChunk]) -> float:
    if not chunks:
        return 0.0
    scores = [
        _sigmoid(c.rerank_score) if c.rerank_score is not None else max(0.0, min(1.0, c.hybrid_score))
        for c in chunks
    ]
    return sum(scores) / len(scores)


def _verify_grounding(answer: str, context: str) -> tuple[bool, float, str]:
    if not answer.strip():
        return False, 0.0, "Empty answer"
    if _is_refusal(answer):
        # An explicit, honest refusal is grounded by definition -- it asserts nothing
        # the context doesn't support.
        return True, 0.9, "Explicit refusal; no unsupported claim made"

    prompt = GROUNDING_PROMPT.format(context=context[:6000], answer=answer)
    try:
        text = complete_chat(settings.grounding_model, [{"role": "user", "content": prompt}], max_tokens=200)
        match = re.search(r"\{.*\}", text, re.DOTALL)
        data = json.loads(match.group(0)) if match else {}
        grounded = bool(data.get("grounded", False))
        confidence = float(data.get("confidence", 0.5))
        reason = str(data.get("reason", ""))
        return grounded, max(0.0, min(1.0, confidence)), reason
    except Exception as exc:
        return False, 0.3, f"Grounding check failed to run: {exc}"


def _summarize_history(state: SessionState) -> None:
    """Collapse older turns into a running summary once the window is exceeded,
    so token cost and latency don't grow unbounded across a long audit session."""
    if len(state.turns) <= settings.max_history_turns:
        return
    to_summarize = state.turns[: -settings.max_history_turns]
    remaining = state.turns[-settings.max_history_turns :]
    convo_text = "\n".join(f"{t['role']}: {t['content']}" for t in to_summarize)
    try:
        prompt = (
            "Summarize this audit Q&A conversation in 3-5 bullet points, preserving any "
            "specific document sections, defined terms, or conclusions mentioned. "
            f"Prior summary (if any): {state.summary}\n\nConversation:\n{convo_text}"
        )
        state.summary = complete_chat(settings.grounding_model, [{"role": "user", "content": prompt}], max_tokens=300)
    except Exception:
        pass  # keep prior summary; not fatal to the conversation
    state.turns = remaining


def generate_answer(session_id: str, message: str, doc_ids: list[str]):
    start = time.time()
    state = _get_session(session_id)

    chunks = hybrid_retrieve(message, doc_ids, top_k=settings.top_k_final)
    context = _format_context(chunks)

    history_messages = []
    if state.summary:
        history_messages.append(
            {"role": "user", "content": f"[Earlier conversation summary]\n{state.summary}"}
        )
        history_messages.append({"role": "assistant", "content": "Understood, I'll keep that in mind."})
    history_messages.extend({"role": t["role"], "content": t["content"]} for t in state.turns)

    user_content = (
        "Context excerpts from the uploaded document(s):\n\n"
        f"{context if context else '(no documents selected, or no matching content found)'}"
        f"\n\nQuestion: {message}"
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history_messages,
        {"role": "user", "content": user_content},
    ]
    answer = complete_chat(settings.generation_model, messages, max_tokens=1024)

    cited_indices = _parse_cited_indices(answer, len(chunks))
    citations = [
        Citation(
            chunk_id=chunks[i - 1].chunk_id,
            doc_id=chunks[i - 1].doc_id,
            filename=chunks[i - 1].filename,
            heading_path=chunks[i - 1].heading_path,
            page=chunks[i - 1].page,
            snippet=chunks[i - 1].text[:400],
        )
        for i in cited_indices
    ]

    if cited_indices:
        # Renumber markers to sequential 1..len(citations) in order of first
        # appearance, so the frontend can index directly into `citations`
        # without needing to know the original retrieval-slot numbers.
        remap = {orig: pos + 1 for pos, orig in enumerate(cited_indices)}
        answer = re.sub(r"\[(\d+)\]", lambda m: f"[{remap[int(m.group(1))]}]" if int(m.group(1)) in remap else m.group(0), answer)

    grounded, grounding_confidence, grounding_reason = _verify_grounding(answer, context)
    retrieval_confidence = _retrieval_confidence(chunks)
    confidence = round(0.4 * retrieval_confidence + 0.6 * grounding_confidence, 3)
    is_refusal = _is_refusal(answer)

    escalate = False
    escalate_reason: Optional[str] = None
    if not grounded:
        escalate = True
        escalate_reason = f"Grounding check flagged this answer: {grounding_reason}"
    elif confidence < settings.low_confidence_threshold and not (is_refusal and not chunks):
        escalate = True
        escalate_reason = "Low overall confidence in retrieval and grounding checks."
    elif chunks and not citations and not is_refusal:
        escalate = True
        escalate_reason = "Answer produced no traceable citation to source text."

    state.turns.append({"role": "user", "content": message})
    state.turns.append({"role": "assistant", "content": answer})
    _summarize_history(state)

    latency_ms = int((time.time() - start) * 1000)

    qa_id = audit_log.log_qa(
        session_id=session_id,
        question=message,
        answer=answer,
        doc_ids=doc_ids,
        citations=[c.model_dump() for c in citations],
        confidence=confidence,
        grounded=grounded,
        escalate=escalate,
        escalate_reason=escalate_reason,
        latency_ms=latency_ms,
    )

    return {
        "qa_id": qa_id,
        "answer": answer,
        "citations": citations,
        "confidence": confidence,
        "grounded": grounded,
        "escalate": escalate,
        "escalate_reason": escalate_reason,
        "latency_ms": latency_ms,
    }
