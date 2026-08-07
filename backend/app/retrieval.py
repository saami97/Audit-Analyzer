"""Hybrid retrieval: BM25 (exact-term match) + dense embeddings (semantic),
combined and then reranked with a cross-encoder.

Compliance text leans heavily on exact defined terms ("material weakness",
"Section 404", "Article 17") where pure semantic search underperforms
keyword match. Pure BM25 misses paraphrased questions. Combining both and
reranking the merged candidate set materially improves precision@k versus
either alone.
"""

import logging
import re
import threading
from dataclasses import dataclass
from typing import Optional

import numpy as np
from rank_bm25 import BM25Okapi

from .config import settings
from .llm import embed_texts
from .store import vector_store

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]+")

_reranker = None
_reranker_lock = threading.Lock()
_reranker_unavailable = False


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _min_max_normalize(values: np.ndarray) -> np.ndarray:
    if values.size == 0:
        return values
    lo, hi = values.min(), values.max()
    if hi - lo < 1e-9:
        return np.zeros_like(values)
    return (values - lo) / (hi - lo)


def _get_reranker():
    global _reranker, _reranker_unavailable
    if _reranker_unavailable:
        return None
    if _reranker is None:
        with _reranker_lock:
            if _reranker is None and not _reranker_unavailable:
                try:
                    from sentence_transformers import CrossEncoder

                    _reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
                except Exception as exc:  # offline env, first-run download failure, etc.
                    logger.warning("Cross-encoder reranker unavailable, falling back to hybrid score: %s", exc)
                    _reranker_unavailable = True
                    return None
    return _reranker


@dataclass
class RetrievedChunk:
    chunk_id: str
    doc_id: str
    text: str
    heading_path: str
    filename: str
    page: Optional[int]
    dense_score: float
    bm25_score: float
    hybrid_score: float
    rerank_score: Optional[float] = None

    @property
    def final_score(self) -> float:
        return self.rerank_score if self.rerank_score is not None else self.hybrid_score


def hybrid_retrieve(query: str, doc_ids: list[str], top_k: Optional[int] = None) -> list[RetrievedChunk]:
    top_k = top_k or settings.top_k_final
    records = vector_store.get_doc_chunks(doc_ids)
    if not records:
        return []

    query_emb = embed_texts([query])[0]

    stored_dim = len(records[0]["embedding"])
    if query_emb.shape[0] != stored_dim:
        raise RuntimeError(
            f"Embedding dimension mismatch: the index holds {stored_dim}-dim vectors but the "
            f"configured embedding model produces {query_emb.shape[0]}-dim. Delete "
            "backend/data/vectors.sqlite3 and re-upload the documents after changing the "
            "embedding model."
        )

    dense_scores = np.array([float(np.dot(query_emb, np.array(r["embedding"]))) for r in records])

    tokenized_corpus = [_tokenize(r["text"]) for r in records]
    bm25 = BM25Okapi(tokenized_corpus)
    bm25_scores = np.array(bm25.get_scores(_tokenize(query)), dtype=float)

    dense_norm = _min_max_normalize(dense_scores)
    bm25_norm = _min_max_normalize(bm25_scores)
    hybrid = settings.hybrid_dense_weight * dense_norm + settings.hybrid_bm25_weight * bm25_norm

    candidate_count = min(len(records), max(top_k * 3, settings.top_k_dense))
    candidate_idx = np.argsort(-hybrid)[:candidate_count]

    candidates = [
        RetrievedChunk(
            chunk_id=records[i]["chunk_id"],
            doc_id=records[i]["metadata"]["doc_id"],
            text=records[i]["text"],
            heading_path=records[i]["metadata"]["heading_path"],
            filename=records[i]["metadata"]["filename"],
            page=records[i]["metadata"]["page"] if records[i]["metadata"]["page"] != -1 else None,
            dense_score=float(dense_scores[i]),
            bm25_score=float(bm25_scores[i]),
            hybrid_score=float(hybrid[i]),
        )
        for i in candidate_idx
    ]

    reranker = _get_reranker()
    if reranker is not None and candidates:
        pairs = [(query, c.text) for c in candidates]
        try:
            scores = reranker.predict(pairs)
            for c, s in zip(candidates, scores):
                c.rerank_score = float(s)
        except Exception as exc:
            logger.warning("Reranker inference failed, using hybrid score: %s", exc)

    candidates.sort(key=lambda c: c.final_score, reverse=True)
    return candidates[:top_k]
