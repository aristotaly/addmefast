"""Knowledge indexing background tasks."""

import asyncio
import uuid

from shopassist.workers.celery_app import celery_app


@celery_app.task(name="index_document")
def index_document_task(document_id: str) -> dict:
    """
    Index a single knowledge document.

    Args:
        document_id: Document UUID string

    Returns:
        Result dict with chunk count
    """
    return asyncio.run(_index_document(document_id))


async def _index_document(document_id: str) -> dict:
    """Async implementation of document indexing."""
    from sqlalchemy import select

    from shopassist.db.session import AsyncSessionLocal
    from shopassist.db.models import KnowledgeDocument
    from shopassist.knowledge.indexer import Indexer

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.id == uuid.UUID(document_id)
            )
        )
        document = result.scalar_one_or_none()

        if not document:
            return {"error": "Document not found"}

        indexer = Indexer()
        chunks_created = await indexer.index_document(db, document)
        await db.commit()

        return {
            "document_id": document_id,
            "chunks_created": chunks_created,
        }


@celery_app.task(name="reindex_store")
def reindex_store_task(store_id: str) -> dict:
    """
    Reindex all documents for a store.

    Args:
        store_id: Store UUID string

    Returns:
        Result dict with counts
    """
    return asyncio.run(_reindex_store(store_id))


async def _reindex_store(store_id: str) -> dict:
    """Async implementation of store reindexing."""
    from shopassist.db.session import AsyncSessionLocal
    from shopassist.knowledge.indexer import Indexer

    async with AsyncSessionLocal() as db:
        indexer = Indexer()
        result = await indexer.reindex_store(db, uuid.UUID(store_id))
        await db.commit()

        return result
