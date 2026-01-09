from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.schemas import ShopifyConnectRequest, ShopifyStatusResponse
from shopassist.core.auth import get_current_user
from shopassist.db.models import AuditLog, Store, StoreIntegrationShopify, User
from shopassist.db.session import db_session
from shopassist.integrations.shopify.sync import sync_shopify_to_knowledge
from shopassist.knowledge.indexing import reindex_store
from shopassist.security.crypto import encrypt_str

router = APIRouter()


async def _require_store_access(session: AsyncSession, *, store_id: uuid.UUID, user: User) -> Store:
    store = (await session.execute(select(Store).where(Store.id == store_id))).scalar_one_or_none()
    if store is None or store.owner_user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    return store


@router.post("/stores/{store_id}/shopify/connect")
async def shopify_connect(
    store_id: str,
    req: ShopifyConnectRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> dict[str, str]:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    encrypted = encrypt_str(req.access_token)
    integ = (
        await session.execute(select(StoreIntegrationShopify).where(StoreIntegrationShopify.store_id == store_uuid))
    ).scalar_one_or_none()
    if integ is None:
        integ = StoreIntegrationShopify(
            store_id=store_uuid,
            shop_domain=req.shop_domain,
            access_token_encrypted=encrypted,
            scope=req.scope,
            installed_at=datetime.utcnow(),
        )
        session.add(integ)
    else:
        integ.shop_domain = req.shop_domain
        integ.access_token_encrypted = encrypted
        integ.scope = req.scope

    session.add(
        AuditLog(
            store_id=store_uuid,
            actor_user_id=current_user.id,
            action="shopify.connect",
            meta_json={"shop_domain": req.shop_domain},
        )
    )
    await session.commit()
    return {"status": "connected"}


@router.get("/stores/{store_id}/shopify/status", response_model=ShopifyStatusResponse)
async def shopify_status(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> ShopifyStatusResponse:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    integ = (
        await session.execute(select(StoreIntegrationShopify).where(StoreIntegrationShopify.store_id == store_uuid))
    ).scalar_one_or_none()
    if integ is None:
        return ShopifyStatusResponse(connected=False)
    return ShopifyStatusResponse(connected=True, shop_domain=integ.shop_domain, last_sync_at=integ.last_sync_at)


@router.post("/stores/{store_id}/shopify/sync")
async def shopify_sync(
    store_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(db_session),
) -> dict[str, int]:
    try:
        store_uuid = uuid.UUID(store_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Store not found")
    await _require_store_access(session, store_id=store_uuid, user=current_user)

    counts = await sync_shopify_to_knowledge(session, store_id=store_uuid)
    # MVP: reindex inline (Phase 3+: enqueue)
    chunks = await reindex_store(session, store_id=store_uuid)
    await session.commit()
    return {"products": counts["products"], "policies": counts["policies"], "chunks_indexed": chunks}

