"""Full audit trail for every Q&A pair, plus the metrics the problem
statement calls out (question accuracy, review-time reduction, CSAT).

A tool built for auditors should itself produce an auditable trail: every
answer is logged with its source citations, confidence, and grounding
verdict so the assistant's own output can be reviewed the same way it
reviews policy documents.
"""

import json
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from typing import Optional

from .config import AUDIT_DB_PATH, settings

_lock = threading.Lock()


def _connect():
    conn = sqlite3.connect(str(AUDIT_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def _db():
    with _lock:
        conn = _connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


def init_db() -> None:
    with _db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS qa_log (
                qa_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                created_at REAL NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                doc_ids TEXT NOT NULL,
                citations_json TEXT NOT NULL,
                confidence REAL NOT NULL,
                grounded INTEGER NOT NULL,
                escalate INTEGER NOT NULL,
                escalate_reason TEXT,
                latency_ms INTEGER NOT NULL,
                rating TEXT
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_qa_session ON qa_log(session_id)")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                doc_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                doc_type TEXT NOT NULL,
                num_chunks INTEGER NOT NULL,
                num_pages INTEGER,
                redacted_pii_count INTEGER NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        # Added after the first release: per-type redaction breakdown. Documents
        # indexed before this column existed keep working and simply report no
        # breakdown alongside their total.
        cols = {r[1] for r in conn.execute("PRAGMA table_info(documents)")}
        if "redacted_pii_json" not in cols:
            conn.execute("ALTER TABLE documents ADD COLUMN redacted_pii_json TEXT")


def register_document(
    doc_id: str,
    filename: str,
    doc_type: str,
    num_chunks: int,
    num_pages: Optional[int],
    redacted_pii: dict,
) -> None:
    with _db() as conn:
        conn.execute(
            """
            INSERT INTO documents (doc_id, filename, doc_type, num_chunks, num_pages,
                                   redacted_pii_count, redacted_pii_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id,
                filename,
                doc_type,
                num_chunks,
                num_pages,
                sum(redacted_pii.values()),
                json.dumps(dict(redacted_pii)),
                time.time(),
            ),
        )


def list_documents() -> list[dict]:
    with _db() as conn:
        rows = conn.execute("SELECT * FROM documents ORDER BY created_at ASC").fetchall()
        return [dict(r) for r in rows]


def get_document(doc_id: str) -> Optional[dict]:
    with _db() as conn:
        row = conn.execute("SELECT * FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
        return dict(row) if row else None


def delete_document(doc_id: str) -> None:
    with _db() as conn:
        conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))


def log_qa(
    session_id: str,
    question: str,
    answer: str,
    doc_ids: list[str],
    citations: list[dict],
    confidence: float,
    grounded: bool,
    escalate: bool,
    escalate_reason: Optional[str],
    latency_ms: int,
) -> str:
    qa_id = uuid.uuid4().hex
    with _db() as conn:
        conn.execute(
            """
            INSERT INTO qa_log (qa_id, session_id, created_at, question, answer, doc_ids,
                                 citations_json, confidence, grounded, escalate, escalate_reason,
                                 latency_ms, rating)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
            """,
            (
                qa_id,
                session_id,
                time.time(),
                question,
                answer,
                json.dumps(doc_ids),
                json.dumps(citations),
                confidence,
                int(grounded),
                int(escalate),
                escalate_reason,
                latency_ms,
            ),
        )
    return qa_id


def set_feedback(qa_id: str, rating: str) -> bool:
    with _db() as conn:
        cur = conn.execute("UPDATE qa_log SET rating = ? WHERE qa_id = ?", (rating, qa_id))
        return cur.rowcount > 0


def get_session_transcript(session_id: str) -> list[dict]:
    with _db() as conn:
        rows = conn.execute(
            "SELECT * FROM qa_log WHERE session_id = ? ORDER BY created_at ASC", (session_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_metrics() -> dict:
    with _db() as conn:
        total = conn.execute("SELECT COUNT(*) AS n FROM qa_log").fetchone()["n"]
        up = conn.execute("SELECT COUNT(*) AS n FROM qa_log WHERE rating = 'up'").fetchone()["n"]
        down = conn.execute("SELECT COUNT(*) AS n FROM qa_log WHERE rating = 'down'").fetchone()["n"]
        avg_latency = conn.execute("SELECT AVG(latency_ms) AS v FROM qa_log").fetchone()["v"] or 0.0
        escalations = conn.execute("SELECT COUNT(*) AS n FROM qa_log WHERE escalate = 1").fetchone()["n"]

    rated = up + down
    accuracy_rate = (up / rated) if rated else None
    escalation_rate = (escalations / total) if total else 0.0

    # Net saving per question = assumed manual effort minus the time the tool
    # actually took. Only the baseline is assumed; the subtrahend is measured from
    # the audit log, so the figure degrades honestly when responses are slow.
    baseline = settings.manual_lookup_minutes
    answered_minutes = (avg_latency / 60000.0) if total else 0.0
    net_per_query = max(0.0, baseline - answered_minutes) if total else 0.0

    return {
        "total_questions": total,
        "thumbs_up": up,
        "thumbs_down": down,
        "accuracy_rate": accuracy_rate,
        "avg_latency_ms": avg_latency,
        "escalation_rate": escalation_rate,
        "manual_baseline_minutes": baseline,
        "avg_time_saved_minutes": round(net_per_query, 2),
        "total_time_saved_minutes": round(net_per_query * total, 1),
    }
