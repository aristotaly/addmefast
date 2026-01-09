"""Knowledge indexing service."""

import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import KnowledgeChunk, KnowledgeDocument
from shopassist.knowledge.chunker import Chunker
from shopassist.knowledge.embedder import Embedder, get_embedder


class Indexer:
    """Service for indexing knowledge documents."""

    def __init__(
        self,
        chunker: Chunker | None = None,
        embedder: Embedder | None = None,
        batch_size: int = 10,
    ):
        """
        Initialize the indexer.

        Args:
            chunker: Chunker instance
            embedder: Embedder instance
            batch_size: Batch size for embedding generation
        """
        self.chunker = chunker or Chunker()
        self.embedder = embedder or get_embedder()
        self.batch_size = batch_size

    async def index_document(
        self,
        db: AsyncSession,
        document: KnowledgeDocument,
    ) -> int:
        """
        Index a single document.

        Args:
            db: Database session
            document: Document to index

        Returns:
            Number of chunks created
        """
        # Delete existing chunks for this document
        await db.execute(
            delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id)
        )

        # Chunk the document
        chunks = self.chunker.chunk_document(
            content=document.content,
            title=document.title,
            source_type=document.source_type.value,
            metadata={"document_id": str(document.id)},
        )

        if not chunks:
            return 0

        # Generate embeddings in batches
        chunk_texts = [c.content for c in chunks]
        all_embeddings: list[list[float]] = []

        for i in range(0, len(chunk_texts), self.batch_size):
            batch = chunk_texts[i : i + self.batch_size]
            embeddings = await self.embedder.embed(batch)
            all_embeddings.extend(embeddings)

        # Create chunk records
        chunk_records = []
        for i, chunk in enumerate(chunks):
            chunk_record = KnowledgeChunk(
                store_id=document.store_id,
                document_id=document.id,
                chunk_index=chunk.index,
                content=chunk.content,
                embedding=all_embeddings[i] if i < len(all_embeddings) else None,
                metadata_json=chunk.metadata,
            )
            chunk_records.append(chunk_record)

        db.add_all(chunk_records)
        await db.flush()

        return len(chunk_records)

    async def reindex_store(
        self,
        db: AsyncSession,
        store_id: uuid.UUID,
    ) -> dict[str, int]:
        """
        Reindex all documents for a store.

        Args:
            db: Database session
            store_id: Store ID

        Returns:
            Dict with documents_processed and chunks_created counts
        """
        # Get all active documents
        result = await db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.store_id == store_id,
                KnowledgeDocument.is_active == True,
            )
        )
        documents = list(result.scalars().all())

        total_chunks = 0
        for doc in documents:
            chunks_created = await self.index_document(db, doc)
            total_chunks += chunks_created

        return {
            "documents_processed": len(documents),
            "chunks_created": total_chunks,
        }

    async def delete_document_chunks(
        self,
        db: AsyncSession,
        document_id: uuid.UUID,
    ) -> int:
        """
        Delete all chunks for a document.

        Args:
            db: Database session
            document_id: Document ID

        Returns:
            Number of chunks deleted
        """
        result = await db.execute(
            delete(KnowledgeChunk)
            .where(KnowledgeChunk.document_id == document_id)
            .returning(KnowledgeChunk.id)
        )
        deleted_ids = list(result.scalars().all())
        return len(deleted_ids)
