from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import KnowledgeDocument, StoreIntegrationShopify
from shopassist.integrations.shopify.client import ShopifyClient, ShopifyConfig
from shopassist.security.crypto import decrypt_str


async def sync_shopify_to_knowledge(session: AsyncSession, *, store_id: uuid.UUID) -> dict[str, int]:
    integ = (
        await session.execute(select(StoreIntegrationShopify).where(StoreIntegrationShopify.store_id == store_id))
    ).scalar_one()
    token = decrypt_str(integ.access_token_encrypted)
    client = ShopifyClient(ShopifyConfig(shop_domain=integ.shop_domain, access_token=token))

    counts = {"products": 0, "policies": 0}

    # Products (REST)
    products = await client.get("/products.json", params={"limit": 250})
    for p in products.get("products", []):
        pid = str(p.get("id"))
        title = p.get("title") or "Product"
        handle = p.get("handle") or ""
        body = p.get("body_html") or ""
        tags = p.get("tags") or ""
        variants = p.get("variants") or []
        variant_lines = []
        for v in variants:
            variant_lines.append(
                f"- {v.get('title')} · price {v.get('price')} · sku {v.get('sku')}"
            )
        content = "\n".join(
            [
                f"# {title}",
                f"Handle: {handle}",
                f"Tags: {tags}",
                "",
                body,
                "",
                "## Variants",
                "\n".join(variant_lines) if variant_lines else "(none)",
            ]
        ).strip()

        doc = (
            await session.execute(
                select(KnowledgeDocument).where(
                    KnowledgeDocument.store_id == store_id,
                    KnowledgeDocument.source_type == "product",
                    KnowledgeDocument.source_id == pid,
                )
            )
        ).scalar_one_or_none()
        if doc is None:
            doc = KnowledgeDocument(
                store_id=store_id,
                source_type="product",
                source_id=pid,
                title=f"Product: {title}",
                content=content,
                version=1,
            )
            session.add(doc)
        else:
            doc.title = f"Product: {title}"
            doc.content = content
            doc.version += 1
        counts["products"] += 1

    # Policies (GraphQL). Some shops may return null.
    policies_query = """
    query {
      shop {
        name
        privacyPolicy { body }
        refundPolicy { body }
        shippingPolicy { body }
        termsOfService { body }
      }
    }
    """
    data = await client.graphql(policies_query)
    shop = data.get("shop") or {}
    policy_map = {
        "privacy": shop.get("privacyPolicy", {}) or {},
        "refund": shop.get("refundPolicy", {}) or {},
        "shipping": shop.get("shippingPolicy", {}) or {},
        "terms": shop.get("termsOfService", {}) or {},
    }
    for key, obj in policy_map.items():
        body = (obj.get("body") or "").strip()
        if not body:
            continue
        pid = key
        title = f"Policy: {key}"
        content = f"# {title}\n\n{body}"
        doc = (
            await session.execute(
                select(KnowledgeDocument).where(
                    KnowledgeDocument.store_id == store_id,
                    KnowledgeDocument.source_type == "policy",
                    KnowledgeDocument.source_id == pid,
                )
            )
        ).scalar_one_or_none()
        if doc is None:
            doc = KnowledgeDocument(
                store_id=store_id,
                source_type="policy",
                source_id=pid,
                title=title,
                content=content,
                version=1,
            )
            session.add(doc)
        else:
            doc.content = content
            doc.version += 1
        counts["policies"] += 1

    integ.last_sync_at = datetime.utcnow()
    await session.commit()
    return counts

