from typing import Literal, Optional

from pydantic import BaseModel, Field


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str
    # Only two kinds matter: a policy is the thing being audited, a regulation is
    # what it's audited against. Gap Analysis pairs exactly one of each, so a third
    # catch-all type had no behaviour attached beyond a grey badge.
    doc_type: Literal["policy", "regulation"]
    num_chunks: int
    num_pages: Optional[int] = None
    redacted_pii_count: int = 0
    # {"EMAIL": 1, "PHONE": 1} -- which kinds of PII were scrubbed, not just how many.
    redacted_pii: dict[str, int] = Field(default_factory=dict)
    redacted_pii_summary: str = ""


class Citation(BaseModel):
    chunk_id: str
    doc_id: str
    filename: str
    heading_path: str
    page: Optional[int] = None
    snippet: str


class ChatRequest(BaseModel):
    session_id: str
    message: str
    doc_ids: list[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    qa_id: str
    answer: str
    citations: list[Citation]
    confidence: float
    grounded: bool
    escalate: bool
    escalate_reason: Optional[str] = None
    latency_ms: int


class GapAnalysisRequest(BaseModel):
    policy_doc_id: str
    regulation_doc_id: str
    focus_question: Optional[str] = None


class GapFinding(BaseModel):
    severity: Literal["conflict", "gap", "partial", "aligned"]
    regulation_clause: str
    policy_clause: Optional[str] = None
    explanation: str
    citations: list[Citation]


class GapAnalysisResponse(BaseModel):
    findings: list[GapFinding]
    summary: str
    latency_ms: int


class FeedbackRequest(BaseModel):
    qa_id: str
    rating: Literal["up", "down"]


class ExportRequest(BaseModel):
    session_id: str
    format: Literal["markdown", "pdf"] = "pdf"


class MetricsResponse(BaseModel):
    total_questions: int
    thumbs_up: int
    thumbs_down: int
    accuracy_rate: Optional[float]
    avg_latency_ms: float
    escalation_rate: float
    # The baseline is a configured assumption; the saving is derived from it minus
    # measured response time. Exposed separately so the UI can attribute it honestly.
    manual_baseline_minutes: float
    avg_time_saved_minutes: float
    total_time_saved_minutes: float
