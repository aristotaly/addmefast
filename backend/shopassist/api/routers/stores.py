from __future__ import annotations

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import StoreCreateRequest, StorePublic
from shopassist.core.auth import get_current_user
from shopassist.core.settings import settings
from shopassist.db.models import Store, StoreSettings, User
from shopassist.db.session import db_session

router = APIRouter()


def _new_store_key() -> str:
    return secrets.token_urlsafe(24)


@router.post("", response_model=StorePublic)
async def create_store(
    req: StoreCreateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> StorePublic:
    store = Store(
        owner_user_id=current_user.id,
        name=req.name,
        domain=req.domain,
        store_key=_new_store_key(),
    )
    session.add(store)
    await session.flush()

    settings_row = StoreSettings(
        store_id=store.id,
        auto_send_enabled=False,
        min_confidence_autosend=settings.default_min_confidence_autosend,
        min_similarity_threshold=settings.default_min_similarity_threshold,
        refund_sensitive_mode=True,
        escalation_keywords=[],
        always_escalate_intents=["complaint", "legal_threat"],
        retention_days=180,
    )
    session.add(settings_row)

    await session.commit()
    await session.refresh(store)
    return StorePublic.model_validate(store, from_attributes=True)


@router.get("", response_model=list[StorePublic])
async def list_stores(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> list[StorePublic]:
    result = await session.execute(select(Store).where(Store.owner_user_id == current_user.id))
    stores = result.scalars().all()
    return [StorePublic.model_validate(s, from_attributes=True) for s in stores]


@router.get("/{store_id}", response_model=StorePublic)
async def get_store(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> StorePublic:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    result = await session.execute(select(Store).where(Store.id == store_uuid))
    store = result.scalar_one_or_none()
    if store is None or store.owner_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    return StorePublic.model_validate(store, from_attributes=True)

