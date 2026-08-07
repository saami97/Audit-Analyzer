"""Persistent chunk + embedding storage.

Retrieval in this app always scores the full candidate set exhaustively in
numpy (see retrieval.py) rather than doing approximate nearest-neighbor
search -- at hackathon/demo document volumes (dozens to a few hundred
chunks per document set), exact scoring is both fast enough and simpler
than standing up an ANN index. That means the storage layer only needs to
persist chunk text, metadata, and embedding vectors and hand them back on
request -- a plain SQLite table does that with no native/compiled
dependencies, which matters on a machine without a C++ build toolchain.
"""

import sqlite3
import threading
from contextlib import contextmanager
from typing import Optional

import numpy as np
from sentence_transformers import SentenceTransformer

from .config import VECTOR_DB_PATH, settings
from .ingestion import Chunk

_embedder_lock = threading.Lock()
_embedder: Optional[SentenceTransformer] = None
_db_lock = threading.Lock()


def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        with _embedder_lock:
            if _embedder is None:
                _embedder = SentenceTransformer(settings.embedding_model)
    return _embedder


@contextmanager
def _db():
    with _db_lock:
        conn = sqlite3.connect(str(VECTOR_DB_PATH))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


class VectorStore:
    def __init__(self):
        self._init_db()

    def _init_db(self) -> None:
        with _db() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    doc_type TEXT NOT NULL,
                    heading_path TEXT NOT NULL,
                    page INTEGER,
                    order_idx INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    embedding BLOB NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id)")

    def add_chunks(self, chunks: list[Chunk], filename: str, doc_type: str) -> None:
        if not chunks:
            return
        embedder = get_embedder()
        embeddings = embedder.encode(
            [c.text for c in chunks], normalize_embeddings=True, show_progress_bar=False
        ).astype(np.float32)

        rows = [
            (
                c.chunk_id,
                c.doc_id,
                filename,
                doc_type,
                c.heading_path,
                c.page,
                c.order,
                c.text,
                embeddings[i].tobytes(),
            )
            for i, c in enumerate(chunks)
        ]
        with _db() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO chunks
                    (chunk_id, doc_id, filename, doc_type, heading_path, page, order_idx, text, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

    def get_doc_chunks(self, doc_ids: list[str]) -> list[dict]:
        if not doc_ids:
            return []
        placeholders = ",".join("?" for _ in doc_ids)
        with _db() as conn:
            rows = conn.execute(
                f"SELECT * FROM chunks WHERE doc_id IN ({placeholders})", doc_ids
            ).fetchall()

        records = []
        for r in rows:
            records.append(
                {
                    "chunk_id": r["chunk_id"],
                    "text": r["text"],
                    "metadata": {
                        "doc_id": r["doc_id"],
                        "filename": r["filename"],
                        "doc_type": r["doc_type"],
                        "heading_path": r["heading_path"],
                        "page": r["page"] if r["page"] is not None else -1,
                        "order": r["order_idx"],
                    },
                    "embedding": np.frombuffer(r["embedding"], dtype=np.float32),
                }
            )
        return records

    def delete_document(self, doc_id: str) -> None:
        with _db() as conn:
            conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))


vector_store = VectorStore()
