"""Shopify order lookup service."""

import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopassist.db.models import OrdersCache, Store
from shopassist.integrations.shopify.client import ShopifyClient


def hash_email(email: str) -> str:
    """Hash email for privacy."""
    return hashlib.sha256(email.lower().strip().encode()).hexdigest()


class OrderLookupService:
    """Service for looking up and caching Shopify orders."""

    CACHE_TTL_MINUTES = 15

    def __init__(self, client: ShopifyClient):
        """
        Initialize order lookup service.

        Args:
            client: Shopify API client
        """
        self.client = client

    async def lookup_order(
        self,
        db: AsyncSession,
        store: Store,
        order_number: str,
        customer_email: str,
    ) -> dict[str, Any] | None:
        """
        Look up an order by number and verify customer email.

        Args:
            db: Database session
            store: Store context
            order_number: Order number (e.g., #1234)
            customer_email: Customer email for verification

        Returns:
            Order info dict or None if not found/not authorized
        """
        email_hash = hash_email(customer_email)

        # Clean order number
        order_number = order_number.strip().lstrip("#")

        # Check cache first
        cached = await self._get_cached_order(db, store.id, order_number, email_hash)
        if cached:
            return cached

        # Search in Shopify
        orders = await self.client.search_orders(name=order_number, limit=5)

        for order in orders:
            # Verify email matches
            order_email = order.get("email", "")
            if order_email and hash_email(order_email) == email_hash:
                # Found matching order
                order_info = await self._format_order(order)

                # Cache the result
                await self._cache_order(
                    db,
                    store.id,
                    str(order["id"]),
                    order.get("name", order_number),
                    email_hash,
                    order_info,
                )

                return order_info

        return None

    async def _get_cached_order(
        self,
        db: AsyncSession,
        store_id: uuid.UUID,
        order_number: str,
        email_hash: str,
    ) -> dict[str, Any] | None:
        """Get order from cache if still valid."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=self.CACHE_TTL_MINUTES)

        result = await db.execute(
            select(OrdersCache).where(
                OrdersCache.store_id == store_id,
                OrdersCache.order_number == order_number,
                OrdersCache.customer_email_hash == email_hash,
                OrdersCache.fetched_at >= cutoff,
            )
        )
        cached = result.scalar_one_or_none()

        if cached:
            return cached.status_json

        return None

    async def _cache_order(
        self,
        db: AsyncSession,
        store_id: uuid.UUID,
        order_id: str,
        order_number: str,
        email_hash: str,
        status_json: dict[str, Any],
    ) -> None:
        """Cache order lookup result."""
        # Check for existing cache entry
        result = await db.execute(
            select(OrdersCache).where(
                OrdersCache.store_id == store_id,
                OrdersCache.order_id == order_id,
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            existing.status_json = status_json
            existing.fetched_at = datetime.now(timezone.utc)
        else:
            cache_entry = OrdersCache(
                store_id=store_id,
                order_id=order_id,
                order_number=order_number,
                customer_email_hash=email_hash,
                status_json=status_json,
            )
            db.add(cache_entry)

        await db.flush()

    async def _format_order(self, order: dict[str, Any]) -> dict[str, Any]:
        """Format Shopify order data for display."""
        # Get fulfillment info
        fulfillments = order.get("fulfillments", [])
        tracking_info = []

        for fulfillment in fulfillments:
            tracking_number = fulfillment.get("tracking_number")
            tracking_url = fulfillment.get("tracking_url")
            tracking_company = fulfillment.get("tracking_company")

            if tracking_number or tracking_url:
                tracking_info.append({
                    "number": tracking_number,
                    "url": tracking_url,
                    "company": tracking_company,
                })

        # Determine overall status
        fulfillment_status = order.get("fulfillment_status") or "unfulfilled"
        financial_status = order.get("financial_status") or "pending"

        if fulfillment_status == "fulfilled":
            status = "Delivered" if not tracking_info else "Shipped"
        elif fulfillment_status == "partial":
            status = "Partially Shipped"
        else:
            status = "Processing"

        # Get line items
        items = []
        for item in order.get("line_items", []):
            items.append({
                "title": item.get("title"),
                "quantity": item.get("quantity"),
                "variant_title": item.get("variant_title"),
            })

        return {
            "found": True,
            "order_number": order.get("name"),
            "order_id": str(order.get("id")),
            "status": status,
            "fulfillment_status": fulfillment_status,
            "financial_status": financial_status,
            "tracking": tracking_info,
            "items": items,
            "created_at": order.get("created_at"),
            "total_price": order.get("total_price"),
            "currency": order.get("currency"),
        }


class ReturnsEvaluator:
    """Evaluates return eligibility based on store rules."""

    # Default return window in days
    DEFAULT_RETURN_WINDOW_DAYS = 30

    # Default non-returnable categories
    DEFAULT_FINAL_SALE_CATEGORIES = [
        "swimwear",
        "intimates",
        "final sale",
        "clearance",
    ]

    def __init__(self, store_settings: dict[str, Any] | None = None):
        """
        Initialize returns evaluator.

        Args:
            store_settings: Store-specific settings
        """
        self.settings = store_settings or {}

    def evaluate(
        self,
        order_info: dict[str, Any],
        items_to_return: list[dict[str, Any]],
        reason: str,
    ) -> dict[str, Any]:
        """
        Evaluate return eligibility.

        Args:
            order_info: Order information from lookup
            items_to_return: Items customer wants to return
            reason: Return reason

        Returns:
            Eligibility result with instructions
        """
        # Get settings
        return_window = self.settings.get(
            "return_window_days", self.DEFAULT_RETURN_WINDOW_DAYS
        )
        final_sale_categories = self.settings.get(
            "final_sale_categories", self.DEFAULT_FINAL_SALE_CATEGORIES
        )

        issues = []

        # Check 1: Order age
        order_date_str = order_info.get("created_at")
        if order_date_str:
            order_date = datetime.fromisoformat(order_date_str.replace("Z", "+00:00"))
            days_since_order = (datetime.now(timezone.utc) - order_date).days

            if days_since_order > return_window:
                issues.append(
                    f"Order is {days_since_order} days old, outside the {return_window}-day return window"
                )

        # Check 2: Items eligibility
        order_items = {item["title"].lower(): item for item in order_info.get("items", [])}

        for item in items_to_return:
            item_title = item.get("title", "").lower()

            # Check if item exists in order
            if item_title not in order_items:
                issues.append(f"Item '{item.get('title')}' not found in order")
                continue

            # Check for final sale categories
            for category in final_sale_categories:
                if category in item_title:
                    issues.append(f"Item '{item.get('title')}' is marked as final sale")
                    break

        # Check 3: Fulfillment status
        if order_info.get("fulfillment_status") == "unfulfilled":
            issues.append("Order has not been shipped yet - please wait for delivery or cancel instead")

        # Determine eligibility
        if issues:
            return {
                "eligible": False,
                "reason": "; ".join(issues),
                "instructions": None,
            }

        # Generate instructions
        instructions = self._generate_instructions(order_info, items_to_return)

        return {
            "eligible": True,
            "reason": "Return approved",
            "instructions": instructions,
        }

    def _generate_instructions(
        self,
        order_info: dict[str, Any],
        items: list[dict[str, Any]],
    ) -> str:
        """Generate return instructions."""
        item_names = ", ".join(item.get("title", "item") for item in items)

        return f"""Your return for {item_names} has been approved!

Here's what to do next:

1. **Pack the item(s)** in original packaging if possible
2. **Print your return label** - we'll email it to you shortly
3. **Drop off** at any UPS or USPS location

**Important Notes:**
- Items must be unworn with tags attached
- Keep your tracking number for reference
- Refunds are processed within 5-7 business days of receiving your return

Order: {order_info.get('order_number')}

If you have any questions, just reply to this message!"""
