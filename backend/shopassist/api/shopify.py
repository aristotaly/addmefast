"""Shopify integration API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.api.deps import CurrentUser, DbSession, get_store
from shopassist.api.schemas import ShopifyConnect, ShopifyStatusResponse
from shopassist.core.encryption import encrypt_value
from shopassist.db.models import Store, StoreIntegrationShopify
from shopassist.integrations.shopify.client import ShopifyClient
from shopassist.integrations.shopify.sync import ShopifySyncService

router = APIRouter(tags=["shopify"])


@router.post("/stores/{store_id}/shopify/connect", response_model=ShopifyStatusResponse)
async def connect_shopify(
    connect_data: ShopifyConnect,
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> ShopifyStatusResponse:
    """Connect Shopify store using access token."""
    # Validate connection
    client = ShopifyClient(
        shop_domain=connect_data.shop_domain,
        access_token=connect_data.access_token,
        encrypted=False,
    )

    try:
        is_valid = await client.verify_connection()
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid Shopify credentials",
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to connect to Shopify: {str(e)}",
        )

    # Check for existing integration
    result = await db.execute(
        select(StoreIntegrationShopify).where(
            StoreIntegrationShopify.store_id == store.id
        )
    )
    existing = result.scalar_one_or_none()

    # Encrypt the access token
    encrypted_token = encrypt_value(connect_data.access_token)

    if existing:
        existing.shop_domain = connect_data.shop_domain
        existing.access_token_encrypted = encrypted_token
        existing.sync_status = "connected"
    else:
        integration = StoreIntegrationShopify(
            store_id=store.id,
            shop_domain=connect_data.shop_domain,
            access_token_encrypted=encrypted_token,
            sync_status="connected",
        )
        db.add(integration)

    await db.commit()

    return ShopifyStatusResponse(
        connected=True,
        shop_domain=connect_data.shop_domain,
        sync_status="connected",
    )


@router.get("/stores/{store_id}/shopify/status", response_model=ShopifyStatusResponse)
async def get_shopify_status(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> ShopifyStatusResponse:
    """Get Shopify connection status."""
    result = await db.execute(
        select(StoreIntegrationShopify).where(
            StoreIntegrationShopify.store_id == store.id
        )
    )
    integration = result.scalar_one_or_none()

    if not integration:
        return ShopifyStatusResponse(connected=False)

    return ShopifyStatusResponse(
        connected=True,
        shop_domain=integration.shop_domain,
        last_sync_at=integration.last_sync_at,
        sync_status=integration.sync_status,
    )


@router.post("/stores/{store_id}/shopify/sync")
async def sync_shopify(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> dict:
    """Trigger a Shopify sync."""
    result = await db.execute(
        select(StoreIntegrationShopify).where(
            StoreIntegrationShopify.store_id == store.id
        )
    )
    integration = result.scalar_one_or_none()

    if not integration:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Shopify not connected",
        )

    # Create client and sync service
    client = ShopifyClient(
        shop_domain=integration.shop_domain,
        access_token=integration.access_token_encrypted,
        encrypted=True,
    )
    sync_service = ShopifySyncService(client)

    # Update status
    integration.sync_status = "syncing"
    await db.flush()

    try:
        # Perform sync
        sync_result = await sync_service.full_sync(db, store, integration)
        await db.commit()

        return {
            "status": "completed",
            "result": sync_result,
        }

    except Exception as e:
        integration.sync_status = f"error: {str(e)}"
        await db.commit()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sync failed: {str(e)}",
        )


@router.delete("/stores/{store_id}/shopify")
async def disconnect_shopify(
    store: Annotated[Store, Depends(get_store)],
    db: DbSession,
) -> dict:
    """Disconnect Shopify integration."""
    result = await db.execute(
        select(StoreIntegrationShopify).where(
            StoreIntegrationShopify.store_id == store.id
        )
    )
    integration = result.scalar_one_or_none()

    if integration:
        await db.delete(integration)
        await db.commit()

    return {"status": "disconnected"}
