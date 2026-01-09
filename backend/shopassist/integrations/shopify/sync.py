"""Shopify data synchronization service."""

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import (
    KnowledgeDocument,
    KnowledgeSourceType,
    Store,
    StoreIntegrationShopify,
)
from shopassist.integrations.shopify.client import ShopifyClient


class ShopifySyncService:
    """Service for syncing Shopify data to knowledge base."""

    def __init__(self, client: ShopifyClient):
        """
        Initialize sync service.

        Args:
            client: Shopify API client
        """
        self.client = client

    async def sync_products(
        self,
        db: AsyncSession,
        store: Store,
    ) -> dict[str, int]:
        """
        Sync products from Shopify to knowledge documents.

        Args:
            db: Database session
            store: Store to sync

        Returns:
            Dict with counts of created, updated, deleted
        """
        products = await self.client.get_all_products()

        created = 0
        updated = 0
        seen_ids: set[str] = set()

        for product in products:
            product_id = str(product["id"])
            seen_ids.add(product_id)

            # Check if document exists
            result = await db.execute(
                select(KnowledgeDocument).where(
                    KnowledgeDocument.store_id == store.id,
                    KnowledgeDocument.source_type == KnowledgeSourceType.PRODUCT,
                    KnowledgeDocument.source_id == product_id,
                )
            )
            existing = result.scalar_one_or_none()

            # Format product content
            content = self._format_product(product)

            if existing:
                if existing.content != content:
                    existing.content = content
                    existing.title = product.get("title", "Untitled Product")
                    existing.version += 1
                    updated += 1
            else:
                doc = KnowledgeDocument(
                    store_id=store.id,
                    source_type=KnowledgeSourceType.PRODUCT,
                    source_id=product_id,
                    title=product.get("title", "Untitled Product"),
                    content=content,
                )
                db.add(doc)
                created += 1

        # Mark products that no longer exist as inactive
        result = await db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.store_id == store.id,
                KnowledgeDocument.source_type == KnowledgeSourceType.PRODUCT,
                KnowledgeDocument.source_id.notin_(seen_ids),
            )
        )
        deleted = 0
        for doc in result.scalars():
            doc.is_active = False
            deleted += 1

        await db.flush()

        return {"created": created, "updated": updated, "deleted": deleted}

    async def sync_policies(
        self,
        db: AsyncSession,
        store: Store,
    ) -> dict[str, int]:
        """
        Sync shop policies to knowledge documents.

        Args:
            db: Database session
            store: Store to sync

        Returns:
            Dict with counts
        """
        policies = await self.client.get_policies()

        created = 0
        updated = 0

        for policy in policies:
            policy_title = policy.get("title", "")
            policy_body = policy.get("body", "")

            if not policy_body:
                continue

            # Use title as source_id
            source_id = policy_title.lower().replace(" ", "_")

            result = await db.execute(
                select(KnowledgeDocument).where(
                    KnowledgeDocument.store_id == store.id,
                    KnowledgeDocument.source_type == KnowledgeSourceType.POLICY,
                    KnowledgeDocument.source_id == source_id,
                )
            )
            existing = result.scalar_one_or_none()

            # Format content as markdown
            content = f"# {policy_title}\n\n{policy_body}"

            if existing:
                if existing.content != content:
                    existing.content = content
                    existing.version += 1
                    updated += 1
            else:
                doc = KnowledgeDocument(
                    store_id=store.id,
                    source_type=KnowledgeSourceType.POLICY,
                    source_id=source_id,
                    title=policy_title,
                    content=content,
                )
                db.add(doc)
                created += 1

        await db.flush()

        return {"created": created, "updated": updated}

    async def full_sync(
        self,
        db: AsyncSession,
        store: Store,
        integration: StoreIntegrationShopify,
    ) -> dict[str, Any]:
        """
        Perform full sync of all Shopify data.

        Args:
            db: Database session
            store: Store to sync
            integration: Shopify integration record

        Returns:
            Sync results summary
        """
        products_result = await self.sync_products(db, store)
        policies_result = await self.sync_policies(db, store)

        # Update last sync timestamp
        integration.last_sync_at = datetime.now(timezone.utc)
        integration.sync_status = "completed"

        await db.flush()

        return {
            "products": products_result,
            "policies": policies_result,
            "synced_at": integration.last_sync_at.isoformat(),
        }

    def _format_product(self, product: dict[str, Any]) -> str:
        """Format a product as markdown content."""
        lines = [f"# {product.get('title', 'Untitled Product')}"]

        # Description
        body_html = product.get("body_html", "")
        if body_html:
            # Simple HTML stripping - in production use proper HTML parser
            import re

            description = re.sub(r"<[^>]+>", "", body_html)
            lines.append(f"\n## Description\n{description}")

        # Variants
        variants = product.get("variants", [])
        if variants:
            lines.append("\n## Variants")
            for variant in variants:
                title = variant.get("title", "Default")
                price = variant.get("price", "N/A")
                available = variant.get("inventory_quantity", 0)
                lines.append(f"- **{title}**: ${price} ({available} available)")

        # Tags
        tags = product.get("tags", "")
        if tags:
            lines.append(f"\n## Tags\n{tags}")

        # Product type
        product_type = product.get("product_type", "")
        if product_type:
            lines.append(f"\n**Category**: {product_type}")

        # URL
        handle = product.get("handle", "")
        if handle:
            lines.append(f"\n**URL**: /products/{handle}")

        return "\n".join(lines)
