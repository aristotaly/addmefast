from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import StoreSettingsPublic, StoreSettingsUpdateRequest
from shopassist.core.auth import get_current_user
from shopassist.db.models import AuditLog, Store, StoreSettings, User
from shopassist.db.session import db_session

router = APIRouter()


async def _require_store_access(session: AsyncSession, *, store_id: uuid.UUID, user: User) -> None:
    store = (await session.execute(select(Store).where(Store.id == store_id))).scalar_one_or_none()
    if store is None or store.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")


@router.get("/stores/{store_id}/settings", response_model=StoreSettingsPublic)
async def get_settings(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> StoreSettingsPublic:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)
    ss = (await session.execute(select(StoreSettings).where(StoreSettings.store_id == store_uuid))).scalar_one()
    return StoreSettingsPublic.model_validate(ss, from_attributes=True)


@router.patch("/stores/{store_id}/settings", response_model=StoreSettingsPublic)
async def update_settings(
    store_id: str,
    req: StoreSettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> StoreSettingsPublic:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)
    ss = (await session.execute(select(StoreSettings).where(StoreSettings.store_id == store_uuid))).scalar_one()

    changes = {}
    for field in req.model_fields_set:
        value = getattr(req, field)
        setattr(ss, field, value)
        changes[field] = value

    session.add(
        AuditLog(
            store_id=store_uuid,
            actor_user_id=current_user.id,
            action="settings.update",
            meta_json={"changes": changes},
        )
    )
    await session.commit()
    await session.refresh(ss)
    return StoreSettingsPublic.model_validate(ss, from_attributes=True)

