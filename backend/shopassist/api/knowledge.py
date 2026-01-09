"""Knowledge management API endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from shopassist.api.deps import CurrentUser, DbSession, get_store
from shopassist.api.schemas import (
    KnowledgeChunkResponse,
    KnowledgeDocumentCreate,
    KnowledgeDocumentResponse,
    KnowledgeDocumentUpdate,
    ReindexResponse,
)
from shopassist.db.models import KnowledgeChunk, KnowledgeDocument, Store

router = APIRouter(tags=["knowledge"])


@router.get("/stores/{store_id}/knowledge/docs", response_model=list[KnowledgeDocumentResponse])
async def list_documents(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> list[KnowledgeDocument]:
    """List all knowledge documents for a store."""
    result = await db.execute(
        select(KnowledgeDocument)
        .where(KnowledgeDocument.store_id == store.id)
        .order_by(KnowledgeDocument.created_at.desc())
    )
    return list(result.scalars().all())


@router.post(
    "/stores/{store_id}/knowledge/docs",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_document(
    doc_data: KnowledgeDocumentCreate,
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> KnowledgeDocument:
    """Create a new knowledge document."""
    doc = KnowledgeDocument(
        store_id=store.id,
        source_type=doc_data.source_type,
        title=doc_data.title,
        content=doc_data.content,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    # TODO: Trigger async indexing task
    # This will be implemented in Phase 3

    return doc


@router.get("/knowledge/docs/{doc_id}", response_model=KnowledgeDocumentResponse)
async def get_document(
    doc_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> KnowledgeDocument:
    """Get a knowledge document by ID."""
    result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Check access
    store_result = await db.execute(select(Store).where(Store.id == doc.store_id))
    store = store_result.scalar_one_or_none()

    if not store or store.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this document",
        )

    return doc


@router.patch("/knowledge/docs/{doc_id}", response_model=KnowledgeDocumentResponse)
async def update_document(
    doc_id: uuid.UUID,
    doc_data: KnowledgeDocumentUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> KnowledgeDocument:
    """Update a knowledge document."""
    result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Check access
    store_result = await db.execute(select(Store).where(Store.id == doc.store_id))
    store = store_result.scalar_one_or_none()

    if not store or store.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this document",
        )

    # Update fields
    if doc_data.title is not None:
        doc.title = doc_data.title
    if doc_data.content is not None:
        doc.content = doc_data.content
        doc.version += 1  # Increment version on content change
    if doc_data.is_active is not None:
        doc.is_active = doc_data.is_active

    await db.commit()
    await db.refresh(doc)

    # TODO: Trigger async re-indexing task

    return doc


@router.delete("/knowledge/docs/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    doc_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> None:
    """Delete a knowledge document."""
    result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Check access
    store_result = await db.execute(select(Store).where(Store.id == doc.store_id))
    store = store_result.scalar_one_or_none()

    if not store or store.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this document",
        )

    await db.delete(doc)
    await db.commit()


@router.get("/knowledge/docs/{doc_id}/chunks", response_model=list[KnowledgeChunkResponse])
async def list_document_chunks(
    doc_id: uuid.UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> list[KnowledgeChunk]:
    """List chunks for a document."""
    result = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id)
    )
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Check access
    store_result = await db.execute(select(Store).where(Store.id == doc.store_id))
    store = store_result.scalar_one_or_none()

    if not store or store.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this document",
        )

    chunks_result = await db.execute(
        select(KnowledgeChunk)
        .where(KnowledgeChunk.document_id == doc_id)
        .order_by(KnowledgeChunk.chunk_index)
    )
    return list(chunks_result.scalars().all())


@router.post("/stores/{store_id}/knowledge/reindex", response_model=ReindexResponse)
async def reindex_knowledge(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> ReindexResponse:
    """Trigger a full reindex of store knowledge."""
    # Count documents
    count_result = await db.execute(
        select(func.count())
        .select_from(KnowledgeDocument)
        .where(
            KnowledgeDocument.store_id == store.id,
            KnowledgeDocument.is_active == True,
        )
    )
    doc_count = count_result.scalar() or 0

    # TODO: Trigger async reindex task
    # For now, return a pending status

    return ReindexResponse(
        status="pending",
        documents_count=doc_count,
        chunks_created=0,  # Will be updated by async task
    )
