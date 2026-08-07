# AuditLens — AI-Powered Policy & Audit Assistant

A conversational compliance co-pilot for audit and compliance teams. Upload policy/regulation
documents (PDF, DOCX, TXT), ask natural-language questions and get concise, cited answers, and
run a clause-by-clause **gap/conflict analysis** between a company policy and a regulation.

Built for the hackathon problem statement: *"Auditors require quick access to relevant policy
interpretations and clarifications during fieldwork... existing tools do not provide an
interactive, conversational means to query policy documents contextually."*

## Why this isn't just a RAG chatbot

- **Gap/Conflict Detector** — compares a policy against a regulation clause-by-clause and
  classifies each requirement as `aligned` / `partial` / `gap` / `conflict`, reframing the tool
  from "ask a question" to "find the risk."
- **Citation-anchored answers** — every claim is tagged `[1]`, `[2]`... and clicking it jumps to
  and highlights the exact clause in a side-by-side source viewer.
- **Grounding verification** — a second, independent model call fact-checks the generated
  answer against the retrieved source text before it's returned, rather than trusting the
  generator's own citations.
- **Confidence + escalation flag** — low-confidence or ungrounded answers are visibly flagged
  "needs compliance officer review" instead of returned as a confident guess.
- **Full audit trail** — every Q&A pair is logged with its citations, confidence, and grounding
  verdict — the tool produces the same kind of evidence trail an auditor needs to justify their
  own findings.

## Architecture

```
frontend/            Vanilla HTML/JS + Tailwind (CDN) — no build step
backend/app/
  ingestion.py        Structure-aware chunking (headings/clauses, not fixed-size windows)
  redaction.py         Regex PII redaction pass, applied before anything is indexed
  store.py             SQLite-backed embedding store + local sentence-transformers embeddings
  retrieval.py         Hybrid retrieval: BM25 (exact terms) + dense embeddings + cross-encoder rerank
  rag.py                Grounded generation (via litellm, any provider) + grounding verification + confidence scoring
  gap_analysis.py       Clause-by-clause policy-vs-regulation comparison
  audit_log.py          SQLite: full Q&A audit trail + document registry + metrics
  export.py             Markdown/PDF transcript export
  main.py                FastAPI app wiring it all together, serves the frontend
sample_data/           Synthetic, fictional demo policy + regulation (generate_samples.py)
```

### Why these choices (architecture justification)

- **RAG, not fine-tuning** — policies differ per client/engagement; RAG swaps document sets
  without retraining.
- **Hybrid search over pure vector search** — compliance text leans on exact defined terms
  ("Article 17", "material weakness") that pure semantic search underperforms on.
- **Structure-preserving chunking over naive fixed-size chunking** — citation accuracy collapses
  if a chunk splits mid-clause; chunks are built from the heading/clause hierarchy first.
- **A second grounding pass over trusting raw generation** — the asymmetric cost of a false
  compliance answer justifies the extra latency/cost of an independent verifier call.
- **Local embeddings (sentence-transformers) over a hosted embeddings API** — keeps the
  retrieval layer working offline/on-prem with only one external LLM dependency to configure,
  which also matters for the "sensitive policy content" data consideration in the brief.
- **SQLite + exhaustive numpy scoring over a vector database** — at hackathon/demo document
  volumes, exact cosine + BM25 scoring over the full candidate set is fast and removes the need
  for an ANN index (and the native/compiled dependencies that come with one) entirely.
- **litellm over a provider SDK (e.g. the `anthropic` package) for LLM calls** — the app talks to
  models through litellm's unified `completion()` interface instead of a vendor-specific client.
  `GENERATION_MODEL`/`GROUNDING_MODEL` are plain `"<provider>/<model>"` strings (see
  [config.py](backend/app/config.py)); swapping to `openai/gpt-4o` or `gemini/gemini-2.5-pro` is a
  one-line `.env` change, not a code change. `rag.complete_chat()` is the single call site both
  `rag.py` and `gap_analysis.py` route through.

## Responsible AI

- Refusal is a first-class output: the system prompt requires the model to say "not addressed in
  the document" rather than fill gaps with outside knowledge.
- No legal-advice overreach: the system prompt explicitly frames answers as interpretation, and
  defers final judgment calls to a human compliance officer.
- PII-like patterns (emails, phone numbers, SSNs, card numbers) are redacted before indexing.
- Every answer is logged with its full evidence trail (citations, confidence, grounding verdict).
- Demo data is synthetic/fictional (see `sample_data/`) — no real corporate policy content.

## Setup

**Requirements:** Python 3.11+, an API key for whichever LLM provider you point at (Anthropic by
default; see below for others).

```bash
cd backend
python -m venv .venv
./.venv/Scripts/activate        # Windows (bash: source .venv/Scripts/activate)
pip install -r requirements.txt
```

Copy the env template and add your key:

```bash
cp ../.env.example ../.env
# edit .env and set ANTHROPIC_API_KEY=sk-ant-...
```

**Using a different provider:** all LLM calls go through [litellm](https://github.com/BerriAI/litellm),
so swapping providers is a `.env` change, not a code change. Set `GENERATION_MODEL` /
`GROUNDING_MODEL` to a litellm `"<provider>/<model>"` string (e.g. `openai/gpt-4o`,
`gemini/gemini-2.5-pro`) and add that provider's API key. See `.env.example` for the full list of
provider key names litellm looks for.

Generate the synthetic demo documents (optional, but recommended for the demo):

```bash
python ../sample_data/generate_samples.py
```

## Run

```bash
cd backend
./.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000** — the API is served under `/api/*` and the frontend is served
from the same origin (no CORS/build step needed).

The first run will download the local embedding model (~90MB) and the cross-encoder reranker
(~90MB) from Hugging Face; if there's no network access at demo time, retrieval automatically
falls back from reranked to plain hybrid-score ordering.

## Troubleshooting (Windows)

Two environment issues showed up when standing this up on Windows and are worth knowing about:

- **`OSError: [WinError 206] The filename or extension is too long`** during `pip install` (from
  `torch`'s deeply-nested license file tree). This is Windows' 260-character path limit combined
  with a long project folder path. Fix: create the venv at a short path outside the project, e.g.
  `python -m venv C:\avenv`, install there, and run `C:\avenv\Scripts\python.exe -m uvicorn
  app.main:app --app-dir backend --port 8000`. (Alternatively, enable "Win32 long paths" via
  Group Policy/registry, which requires admin rights.)
- **SSL certificate errors downloading the embedding/reranker models** from Hugging Face on a
  corporate network with a TLS-inspecting proxy (Python's bundled `certifi` CA list doesn't
  include the corporate root CA that Windows already trusts). Fix: `pip install
  pip-system-certs` (already in `requirements.txt`), which makes Python defer to the OS
  certificate store instead of its bundled list.

## Demo flow

1. Upload `sample_data/northwind_data_retention_policy.docx` as **Company Policy**.
2. Upload `sample_data/synthetic_data_protection_regulation.txt` as **Regulation**.
3. Ask: *"How long do we retain marketing data?"* → cited, highlighted answer.
4. Go to **Gap Analysis**, select both documents, run it → see the flagged `conflict` (72-hour
   vs 30/45-day breach notification) and `gap` (no defined erasure-request process) findings.
5. Ask a follow-up that references the earlier answer (tests conversation memory).
6. Ask something the documents don't cover → watch the explicit refusal + no false citation.
7. Click **Export** for a PDF transcript; check the **Metrics** tab for the demo dashboard.

## Known limitations (by design, for hackathon scope)

- Conversation history and per-session state are in-memory (reset on server restart); the audit
  log and document/embedding index are persisted to SQLite.
- Gap analysis caps at 20 regulation clauses per run to bound latency/cost; a production version
  would map-reduce across batches for large regulations.
- PII redaction is regex-based, not a full NER pipeline — sufficient for the demo, not a
  production-grade DLP control.
