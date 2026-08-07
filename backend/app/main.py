"""AuditLens API: upload policy/regulation documents, ask grounded
conversational questions with citations, run gap analysis against a
regulation, export transcripts, and expose the demo metrics dashboard."""

import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from . import audit_log, export, gap_analysis, rag
from .config import FRONTEND_DIR, UPLOAD_DIR, settings
from .ingestion import parse_and_chunk
from .models import (
    ChatRequest,
    ChatResponse,
    DocumentInfo,
    FeedbackRequest,
    GapAnalysisRequest,
    GapAnalysisResponse,
    MetricsResponse,
)
from .store import vector_store

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

app = FastAPI(title="AuditLens API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    audit_log.init_db()


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "llm_configured": rag.has_provider_key(settings.generation_model),
        "generation_model": settings.generation_model,
    }


@app.post("/api/documents/upload", response_model=DocumentInfo)
async def upload_document(file: UploadFile = File(...), doc_type: str = Form("policy")):
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type '{suffix}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}")
    if doc_type not in ("policy", "regulation", "other"):
        raise HTTPException(400, "doc_type must be one of: policy, regulation, other")

    doc_id = uuid.uuid4().hex[:12]
    dest_path = UPLOAD_DIR / f"{doc_id}{suffix}"
    with dest_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        chunks, num_pages, redacted_count = parse_and_chunk(
            dest_path, doc_id, settings.chunk_target_tokens, settings.chunk_overlap_tokens
        )
    except ValueError as exc:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(400, str(exc))

    if not chunks:
        dest_path.unlink(missing_ok=True)
        raise HTTPException(422, "No extractable text found in the document.")

    vector_store.add_chunks(chunks, filename=file.filename, doc_type=doc_type)
    audit_log.register_document(doc_id, file.filename, doc_type, len(chunks), num_pages, redacted_count)

    return DocumentInfo(
        doc_id=doc_id,
        filename=file.filename,
        doc_type=doc_type,
        num_chunks=len(chunks),
        num_pages=num_pages,
        redacted_pii_count=redacted_count,
    )


@app.get("/api/documents", response_model=list[DocumentInfo])
def list_documents():
    rows = audit_log.list_documents()
    return [
        DocumentInfo(
            doc_id=r["doc_id"],
            filename=r["filename"],
            doc_type=r["doc_type"],
            num_chunks=r["num_chunks"],
            num_pages=r["num_pages"],
            redacted_pii_count=r["redacted_pii_count"],
        )
        for r in rows
    ]


@app.get("/api/documents/{doc_id}/content")
def get_document_content(doc_id: str):
    doc = audit_log.get_document(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    records = vector_store.get_doc_chunks([doc_id])
    records.sort(key=lambda r: r["metadata"]["order"])
    return {
        "doc_id": doc_id,
        "filename": doc["filename"],
        "chunks": [
            {
                "chunk_id": r["chunk_id"],
                "heading_path": r["metadata"]["heading_path"],
                "page": r["metadata"]["page"] if r["metadata"]["page"] != -1 else None,
                "text": r["text"],
                "order": r["metadata"]["order"],
            }
            for r in records
        ],
    }


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str):
    doc = audit_log.get_document(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    vector_store.delete_document(doc_id)
    audit_log.delete_document(doc_id)
    for f in UPLOAD_DIR.glob(f"{doc_id}.*"):
        f.unlink(missing_ok=True)
    return {"status": "deleted"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(400, "message must not be empty")
    try:
        result = rag.generate_answer(req.session_id, req.message, req.doc_ids)
    except RuntimeError as exc:
        raise HTTPException(500, str(exc))
    return ChatResponse(**result)


@app.post("/api/chat/feedback")
def chat_feedback(req: FeedbackRequest):
    ok = audit_log.set_feedback(req.qa_id, req.rating)
    if not ok:
        raise HTTPException(404, "qa_id not found")
    return {"status": "ok"}


@app.post("/api/gap-analysis", response_model=GapAnalysisResponse)
def gap_analysis_endpoint(req: GapAnalysisRequest):
    if not audit_log.get_document(req.policy_doc_id):
        raise HTTPException(404, "policy_doc_id not found")
    if not audit_log.get_document(req.regulation_doc_id):
        raise HTTPException(404, "regulation_doc_id not found")
    try:
        result = gap_analysis.compare_documents(req.policy_doc_id, req.regulation_doc_id, req.focus_question)
    except RuntimeError as exc:
        raise HTTPException(500, str(exc))
    return GapAnalysisResponse(**result)


@app.get("/api/export/{session_id}")
def export_transcript(session_id: str, format: str = "pdf"):
    if format == "markdown":
        content = export.build_markdown(session_id)
        return PlainTextResponse(
            content,
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="auditlens_transcript_{session_id}.md"'},
        )
    if format == "pdf":
        content = export.build_pdf(session_id)
        return Response(
            content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="auditlens_transcript_{session_id}.pdf"'},
        )
    raise HTTPException(400, "format must be 'pdf' or 'markdown'")


@app.get("/api/metrics", response_model=MetricsResponse)
def metrics():
    return MetricsResponse(**audit_log.get_metrics())


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
