"""Store management API endpoints."""

import secrets
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.deps import CurrentUser, DbSession, get_store
from shopassist.api.schemas import (
    StoreCreate,
    StoreResponse,
    StoreSettingsUpdate,
    StoreUpdate,
)
from shopassist.db.models import Store

router = APIRouter(prefix="/stores", tags=["stores"])


def generate_store_key() -> str:
    """Generate a unique store key."""
    return secrets.token_urlsafe(32)


@router.post("", response_model=StoreResponse, status_code=status.HTTP_201_CREATED)
async def create_store(
    store_data: StoreCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> Store:
    """Create a new store."""
    store = Store(
        owner_id=current_user.id,
        name=store_data.name,
        domain=store_data.domain,
        store_key=generate_store_key(),
        settings_json={
            "auto_send_enabled": False,
            "min_confidence_autosend": 0.80,
            "min_similarity_threshold": 0.25,
            "refund_sensitive_mode": True,
            "always_escalate_intents": ["complaint", "legal_threat"],
            "retention_days": 365,
        },
    )
    db.add(store)
    await db.commit()
    await db.refresh(store)

    return store


@router.get("", response_model=list[StoreResponse])
async def list_stores(
    current_user: CurrentUser,
    db: DbSession,
) -> list[Store]:
    """List all stores for the current user."""
    result = await db.execute(
        select(Store).where(Store.owner_id == current_user.id).order_by(Store.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{store_id}", response_model=StoreResponse)
async def get_store_detail(
    store: Annotated[Store, Depends(get_store)],
) -> Store:
    """Get store details."""
    return store


@router.patch("/{store_id}", response_model=StoreResponse)
async def update_store(
    store_data: StoreUpdate,
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> Store:
    """Update store details."""
    if store_data.name is not None:
        store.name = store_data.name
    if store_data.domain is not None:
        store.domain = store_data.domain
    if store_data.settings_json is not None:
        # Merge settings instead of replacing
        current_settings = store.settings_json or {}
        current_settings.update(store_data.settings_json)
        store.settings_json = current_settings

    await db.commit()
    await db.refresh(store)

    return store


@router.get("/{store_id}/settings", response_model=dict)
async def get_store_settings(
    store: Annotated[Store, Depends(get_store)],
) -> dict:
    """Get store settings."""
    return store.settings_json or {}


@router.patch("/{store_id}/settings", response_model=dict)
async def update_store_settings(
    settings: StoreSettingsUpdate,
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> dict:
    """Update store automation and retention settings."""
    current_settings = store.settings_json or {}

    if settings.auto_send_enabled is not None:
        current_settings["auto_send_enabled"] = settings.auto_send_enabled
    if settings.min_confidence_autosend is not None:
        current_settings["min_confidence_autosend"] = settings.min_confidence_autosend
    if settings.min_similarity_threshold is not None:
        current_settings["min_similarity_threshold"] = settings.min_similarity_threshold
    if settings.refund_sensitive_mode is not None:
        current_settings["refund_sensitive_mode"] = settings.refund_sensitive_mode
    if settings.always_escalate_intents is not None:
        current_settings["always_escalate_intents"] = settings.always_escalate_intents
    if settings.retention_days is not None:
        current_settings["retention_days"] = settings.retention_days

    store.settings_json = current_settings
    await db.commit()
    await db.refresh(store)

    return store.settings_json


@router.delete("/{store_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_store(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> None:
    """Delete a store."""
    await db.delete(store)
    await db.commit()
