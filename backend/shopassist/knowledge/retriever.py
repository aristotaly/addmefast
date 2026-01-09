"""Hybrid retrieval for RAG pipeline."""

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.core.config import settings
from shopassist.core.exceptions import RetrievalError
from shopassist.db.models import KnowledgeChunk, KnowledgeDocument
from shopassist.knowledge.embedder import Embedder, get_embedder


@dataclass
class RetrievedChunk:
    """A retrieved chunk with relevance score."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    content: str
    snippet: str
    source: str
    source_type: str
    similarity: float
    bm25_score: float | None = None
    combined_score: float | None = None


class HybridRetriever:
    """
    Hybrid retriever combining vector similarity and BM25.

    Uses Reciprocal Rank Fusion (RRF) to combine results.
    """

    def __init__(
        self,
        embedder: Embedder | None = None,
        top_k: int | None = None,
        min_similarity: float | None = None,
        rrf_k: int = 60,
    ):
        """
        Initialize the hybrid retriever.

        Args:
            embedder: Embedder instance for query encoding
            top_k: Number of results to return
            min_similarity: Minimum similarity threshold
            rrf_k: RRF constant (default 60)
        """
        self.embedder = embedder or get_embedder()
        self.top_k = top_k or settings.rag_top_k
        self.min_similarity = min_similarity or settings.rag_min_similarity
        self.rrf_k = rrf_k

    async def retrieve(
        self,
        db: AsyncSession,
        store_id: uuid.UUID,
        query: str,
        top_k: int | None = None,
        min_similarity: float | None = None,
    ) -> list[RetrievedChunk]:
        """
        Retrieve relevant chunks using hybrid search.

        Args:
            db: Database session
            store_id: Store ID to search within
            query: Search query
            top_k: Override default top_k
            min_similarity: Override default min_similarity

        Returns:
            List of retrieved chunks with scores
        """
        top_k = top_k or self.top_k
        min_similarity = min_similarity or self.min_similarity

        try:
            # Get vector results
            vector_results = await self._vector_search(
                db, store_id, query, top_k * 2  # Get more for fusion
            )

            # Get BM25 results
            bm25_results = await self._bm25_search(
                db, store_id, query, top_k * 2
            )

            # Fuse results using RRF
            fused_results = self._reciprocal_rank_fusion(
                vector_results, bm25_results
            )

            # Filter by minimum similarity and take top_k
            filtered = [
                r for r in fused_results
                if r.similarity >= min_similarity
            ][:top_k]

            return filtered

        except Exception as e:
            raise RetrievalError(f"Failed to retrieve chunks: {e}")

    async def _vector_search(
        self,
        db: AsyncSession,
        store_id: uuid.UUID,
        query: str,
        limit: int,
    ) -> list[RetrievedChunk]:
        """Perform vector similarity search."""
        # Embed the query
        query_embedding = await self.embedder.embed([query])
        if not query_embedding:
            return []

        embedding_vector = query_embedding[0]

        # Query using pgvector cosine distance
        # 1 - distance = similarity (cosine distance ranges 0-2)
        query_stmt = (
            select(
                KnowledgeChunk,
                KnowledgeDocument.title,
                KnowledgeDocument.source_type,
                (1 - KnowledgeChunk.embedding.cosine_distance(embedding_vector)).label(
                    "similarity"
                ),
            )
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .where(
                KnowledgeChunk.store_id == store_id,
                KnowledgeDocument.is_active == True,
                KnowledgeChunk.embedding.isnot(None),
            )
            .order_by(text("similarity DESC"))
            .limit(limit)
        )

        result = await db.execute(query_stmt)
        rows = result.all()

        chunks = []
        for row in rows:
            chunk = row[0]
            title = row[1]
            source_type = row[2]
            similarity = float(row[3])

            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    content=chunk.content,
                    snippet=self._make_snippet(chunk.content),
                    source=title,
                    source_type=source_type.value if source_type else "unknown",
                    similarity=similarity,
                )
            )

        return chunks

    async def _bm25_search(
        self,
        db: AsyncSession,
        store_id: uuid.UUID,
        query: str,
        limit: int,
    ) -> list[RetrievedChunk]:
        """Perform BM25 full-text search using PostgreSQL."""
        # Use PostgreSQL ts_rank for BM25-like scoring
        # This requires a tsvector column or on-the-fly conversion
        query_stmt = (
            select(
                KnowledgeChunk,
                KnowledgeDocument.title,
                KnowledgeDocument.source_type,
                func.ts_rank(
                    func.to_tsvector("english", KnowledgeChunk.content),
                    func.plainto_tsquery("english", query),
                ).label("rank"),
            )
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .where(
                KnowledgeChunk.store_id == store_id,
                KnowledgeDocument.is_active == True,
                func.to_tsvector("english", KnowledgeChunk.content).op("@@")(
                    func.plainto_tsquery("english", query)
                ),
            )
            .order_by(text("rank DESC"))
            .limit(limit)
        )

        result = await db.execute(query_stmt)
        rows = result.all()

        chunks = []
        for row in rows:
            chunk = row[0]
            title = row[1]
            source_type = row[2]
            rank = float(row[3])

            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    content=chunk.content,
                    snippet=self._make_snippet(chunk.content),
                    source=title,
                    source_type=source_type.value if source_type else "unknown",
                    similarity=0.0,  # Will be filled from vector search
                    bm25_score=rank,
                )
            )

        return chunks

    def _reciprocal_rank_fusion(
        self,
        vector_results: list[RetrievedChunk],
        bm25_results: list[RetrievedChunk],
    ) -> list[RetrievedChunk]:
        """
        Combine results using Reciprocal Rank Fusion.

        RRF score = sum(1 / (k + rank)) for each result list
        """
        # Build score map
        scores: dict[uuid.UUID, float] = {}
        chunks: dict[uuid.UUID, RetrievedChunk] = {}

        # Add vector scores
        for rank, chunk in enumerate(vector_results, 1):
            score = 1 / (self.rrf_k + rank)
            scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0) + score
            chunks[chunk.chunk_id] = chunk

        # Add BM25 scores
        for rank, chunk in enumerate(bm25_results, 1):
            score = 1 / (self.rrf_k + rank)
            scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0) + score
            if chunk.chunk_id not in chunks:
                chunks[chunk.chunk_id] = chunk
            else:
                # Merge BM25 score into existing chunk
                chunks[chunk.chunk_id].bm25_score = chunk.bm25_score

        # Sort by combined score
        sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

        # Build result list with combined scores
        results = []
        for chunk_id in sorted_ids:
            chunk = chunks[chunk_id]
            chunk.combined_score = scores[chunk_id]
            results.append(chunk)

        return results

    def _make_snippet(self, content: str, max_length: int = 200) -> str:
        """Create a snippet from content."""
        if len(content) <= max_length:
            return content
        return content[:max_length].rsplit(" ", 1)[0] + "..."
