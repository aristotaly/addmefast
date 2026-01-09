"""Shopify sync background tasks."""

import asyncio
import uuid

from shopassist.workers.celery_app import celery_app


@celery_app.task(name="sync_shopify_store")
def sync_shopify_store_task(store_id: str) -> dict:
    """
    Sync Shopify data for a store.

    Args:
        store_id: Store UUID string

    Returns:
        Sync result dict
    """
    return asyncio.run(_sync_shopify_store(store_id))


async def _sync_shopify_store(store_id: str) -> dict:
    """Async implementation of Shopify sync."""
    from sqlalchemy import select

    from shopassist.db.session import AsyncSessionLocal
    from shopassist.db.models import Store, StoreIntegrationShopify
    from shopassist.integrations.shopify.client import ShopifyClient
    from shopassist.integrations.shopify.sync import ShopifySyncService

    async with AsyncSessionLocal() as db:
        # Get store and integration
        store_result = await db.execute(
            select(Store).where(Store.id == uuid.UUID(store_id))
        )
        store = store_result.scalar_one_or_none()

        if not store:
            return {"error": "Store not found"}

        integration_result = await db.execute(
            select(StoreIntegrationShopify).where(
                StoreIntegrationShopify.store_id == store.id
            )
        )
        integration = integration_result.scalar_one_or_none()

        if not integration:
            return {"error": "Shopify not connected"}

        try:
            # Create client and sync
            client = ShopifyClient(
                shop_domain=integration.shop_domain,
                access_token=integration.access_token_encrypted,
                encrypted=True,
            )
            sync_service = ShopifySyncService(client)

            result = await sync_service.full_sync(db, store, integration)
            await db.commit()

            return {"status": "completed", "result": result}

        except Exception as e:
            integration.sync_status = f"error: {str(e)}"
            await db.commit()

            return {"error": str(e)}
