from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import KnowledgeChunk
from shopassist.knowledge.embeddings import EmbeddingProviderError, embed_texts


async def hybrid_retrieve(
    session: AsyncSession,
    *,
    store_id: uuid.UUID,
    query: str,
    top_k: int = 6,
    min_similarity_threshold: float = 0.25,
) -> list[dict]:
    """
    Hybrid retrieval:
    - vector cosine similarity (pgvector)
    - keyword full-text search (tsvector)
    - merge + dedupe, return top_k with score + snippet.

    Returns dicts with:
      chunk_id, document_id, content, score, match_type
    """
    query_vec: list[float] | None = None
    try:
        query_vec = embed_texts([query])[0]
    except EmbeddingProviderError:
        query_vec = None

    # Vector search: smaller distance => more similar
    vec_rows = []
    if query_vec is not None:
        vec_stmt = (
            select(
                KnowledgeChunk.id,
                KnowledgeChunk.document_id,
                KnowledgeChunk.content,
                (1.0 - KnowledgeChunk.embedding.cosine_distance(query_vec)).label("score"),
            )
            .where(KnowledgeChunk.store_id == store_id, KnowledgeChunk.embedding.is_not(None))
            .order_by(KnowledgeChunk.embedding.cosine_distance(query_vec).asc())
            .limit(top_k * 3)
        )
        vec_rows = (await session.execute(vec_stmt)).all()

    # Full-text search: higher rank => more relevant
    ts_query = func.plainto_tsquery("english", query)
    kw_stmt = (
        select(
            KnowledgeChunk.id,
            KnowledgeChunk.document_id,
            KnowledgeChunk.content,
            func.ts_rank_cd(KnowledgeChunk.search_tsv, ts_query).label("score"),
        )
        .where(KnowledgeChunk.store_id == store_id, KnowledgeChunk.search_tsv.is_not(None))
        .order_by(func.ts_rank_cd(KnowledgeChunk.search_tsv, ts_query).desc())
        .limit(top_k * 3)
    )
    kw_rows = (await session.execute(kw_stmt)).all()

    merged: dict[uuid.UUID, dict] = {}
    for row in vec_rows:
        cid: uuid.UUID = row.id
        merged[cid] = {
            "chunk_id": str(row.id),
            "document_id": str(row.document_id),
            "content": row.content,
            "score": float(row.score or 0.0),
            "match_type": "vector",
        }
    for row in kw_rows:
        cid = row.id
        score = float(row.score or 0.0)
        if cid in merged:
            merged[cid]["score"] = max(float(merged[cid]["score"]), score)
            merged[cid]["match_type"] = "hybrid"
        else:
            merged[cid] = {
                "chunk_id": str(row.id),
                "document_id": str(row.document_id),
                "content": row.content,
                "score": score,
                "match_type": "keyword",
            }

    # Similarity gate: only applies to vector similarity
    gated = list(merged.values())
    gated.sort(key=lambda x: x["score"], reverse=True)
    if not gated:
        return []

    # If we have any vector/hybrid results, enforce similarity threshold using their score.
    have_vec = any(r["match_type"] in ("vector", "hybrid") for r in gated)
    if have_vec:
        gated = [r for r in gated if r["score"] >= min_similarity_threshold]

    return gated[:top_k]

