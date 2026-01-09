from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from shopassist.api import deps
from shopassist.db.session import get_db
from shopassist.db.models import Store, StoreIntegrationShopify
from shopassist.integrations.shopify.client import ShopifyClient

router = APIRouter()

class ShopifyConnect(BaseModel):
    shop_domain: str
    access_token: str

@router.post("/{store_id}/shopify/connect")
async def connect_shopify(
    store_id: int,
    data: ShopifyConnect,
    db: AsyncSession = Depends(get_db),
    current_user: Any = Depends(deps.get_current_user),
) -> Any:
    """
    Connect a store to Shopify using an Access Token (Custom App).
    """
    store_result = await db.execute(select(Store).where(Store.id == store_id, Store.owner_user_id == current_user.id))
    store = store_result.scalar_one_or_none()
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")

    # Verify connection by fetching shop info
    client = ShopifyClient(data.shop_domain, data.access_token)
    try:
        shop_info = await client.get_shop_info()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to connect to Shopify: {str(e)}")

    # Save integration
    integration = await db.execute(select(StoreIntegrationShopify).where(StoreIntegrationShopify.store_id == store_id))
    existing = integration.scalar_one_or_none()
    
    if existing:
        existing.shop_domain = data.shop_domain
        existing.access_token_encrypted = data.access_token # In real app, encrypt this!
        existing.scope = "read_products,read_orders"
    else:
        new_integration = StoreIntegrationShopify(
            store_id=store_id,
            shop_domain=data.shop_domain,
            access_token_encrypted=data.access_token, # Encrypt!
            scope="read_products,read_orders"
        )
        db.add(new_integration)
    
    await db.commit()
    return {"status": "connected", "shop_name": shop_info.get("name")}
