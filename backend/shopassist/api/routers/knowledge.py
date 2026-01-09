from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import KnowledgeDocCreateRequest, KnowledgeDocPublic, KnowledgeDocUpdateRequest
from shopassist.core.auth import get_current_user
from shopassist.db.models import KnowledgeDocument, Store, User
from shopassist.db.session import db_session
from shopassist.knowledge.indexing import reindex_store

router = APIRouter()


async def _require_store_access(session: AsyncSession, *, store_id: uuid.UUID, user: User) -> Store:
    store = (await session.execute(select(Store).where(Store.id == store_id))).scalar_one_or_none()
    if store is None or store.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    return store


@router.get("/stores/{store_id}/knowledge/docs", response_model=list[KnowledgeDocPublic])
async def list_docs(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> list[KnowledgeDocPublic]:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)
    docs = (
        await session.execute(
            select(KnowledgeDocument).where(KnowledgeDocument.store_id == store_uuid).order_by(KnowledgeDocument.created_at.desc())
        )
    ).scalars().all()
    return [KnowledgeDocPublic.model_validate(d, from_attributes=True) for d in docs]


@router.post("/stores/{store_id}/knowledge/docs", response_model=KnowledgeDocPublic)
async def create_doc(
    store_id: str,
    req: KnowledgeDocCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> KnowledgeDocPublic:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    doc = KnowledgeDocument(
        store_id=store_uuid,
        source_type=req.source_type,
        source_id=None,
        title=req.title,
        content=req.content,
        version=1,
    )
    session.add(doc)
    await session.commit()
    await session.refresh(doc)
    return KnowledgeDocPublic.model_validate(doc, from_attributes=True)


@router.patch("/knowledge/docs/{doc_id}", response_model=KnowledgeDocPublic)
async def update_doc(
    doc_id: str,
    req: KnowledgeDocUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> KnowledgeDocPublic:
    try:
        doc_uuid = uuid.UUID(doc_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doc not found")
    doc = (await session.execute(select(KnowledgeDocument).where(KnowledgeDocument.id == doc_uuid))).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doc not found")
    await _require_store_access(session, store_id=doc.store_id, user=current_user)

    if req.title is not None:
        doc.title = req.title
    if req.content is not None:
        doc.content = req.content
    doc.version += 1
    await session.commit()
    await session.refresh(doc)
    return KnowledgeDocPublic.model_validate(doc, from_attributes=True)


@router.delete("/knowledge/docs/{doc_id}")
async def delete_doc(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> dict[str, str]:
    try:
        doc_uuid = uuid.UUID(doc_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doc not found")
    doc = (await session.execute(select(KnowledgeDocument).where(KnowledgeDocument.id == doc_uuid))).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doc not found")
    await _require_store_access(session, store_id=doc.store_id, user=current_user)
    await session.execute(delete(KnowledgeDocument).where(KnowledgeDocument.id == doc_uuid))
    await session.commit()
    return {"status": "deleted"}


@router.post("/stores/{store_id}/knowledge/reindex")
async def reindex(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> dict[str, int]:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    # MVP: do it inline; Phase 3: enqueue Celery task.
    total = await reindex_store(session, store_id=store_uuid)
    await session.commit()
    return {"chunks_indexed": total}

