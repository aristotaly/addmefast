from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import OrdersCache, StoreIntegrationShopify
from shopassist.integrations.shopify.client import ShopifyClient, ShopifyConfig
from shopassist.security.crypto import decrypt_str
from shopassist.security.pii import hash_email


async def lookup_order_status(
    session: AsyncSession,
    *,
    store_id: uuid.UUID,
    order_number: str,
    customer_email: str,
    max_age_minutes: int = 15,
) -> dict | None:
    """
    Returns a minimal order status dict:
      { order_id, name, financial_status, fulfillment_status, tracking_numbers[], tracking_urls[] }
    """
    email_h = hash_email(customer_email)
    cutoff = datetime.utcnow() - timedelta(minutes=max_age_minutes)

    cached = (
        await session.execute(
            select(OrdersCache).where(
                OrdersCache.store_id == store_id,
                OrdersCache.order_number == order_number,
                OrdersCache.customer_email_hash == email_h,
                OrdersCache.fetched_at >= cutoff,
            )
        )
    ).scalar_one_or_none()
    if cached is not None:
        return cached.status_json

    integ = (
        await session.execute(select(StoreIntegrationShopify).where(StoreIntegrationShopify.store_id == store_id))
    ).scalar_one_or_none()
    if integ is None:
        return None

    token = decrypt_str(integ.access_token_encrypted)
    client = ShopifyClient(ShopifyConfig(shop_domain=integ.shop_domain, access_token=token))

    # GraphQL order lookup by name + email.
    # Note: Shopify order "name" is often like "#1001".
    query = """
    query($q: String!) {
      orders(first: 1, query: $q) {
        edges {
          node {
            id
            name
            processedAt
            displayFinancialStatus
            displayFulfillmentStatus
            lineItems(first: 50) {
              nodes {
                title
                quantity
                variantTitle
              }
            }
            fulfillments(first: 10) {
              nodes {
                trackingInfo {
                  number
                  url
                }
              }
            }
          }
        }
      }
    }
    """
    q = f"name:{order_number} email:{customer_email}"
    data = await client.graphql(query, variables={"q": q})
    edges = (((data or {}).get("orders") or {}).get("edges") or [])
    if not edges:
        return None
    node = edges[0]["node"]

    tracking_numbers: list[str] = []
    tracking_urls: list[str] = []
    for fulfillment in (node.get("fulfillments") or {}).get("nodes") or []:
        for t in fulfillment.get("trackingInfo") or []:
            if t.get("number"):
                tracking_numbers.append(t["number"])
            if t.get("url"):
                tracking_urls.append(t["url"])

    status = {
        "order_id": node.get("id"),
        "name": node.get("name"),
        "processed_at": node.get("processedAt"),
        "financial_status": node.get("displayFinancialStatus"),
        "fulfillment_status": node.get("displayFulfillmentStatus"),
        "items": (node.get("lineItems") or {}).get("nodes") or [],
        "tracking_numbers": tracking_numbers,
        "tracking_urls": tracking_urls,
    }

    session.add(
        OrdersCache(
            store_id=store_id,
            order_id=str(node.get("id")),
            order_number=order_number,
            customer_email_hash=email_h,
            status_json=status,
            fetched_at=datetime.utcnow(),
        )
    )
    await session.commit()
    return status

