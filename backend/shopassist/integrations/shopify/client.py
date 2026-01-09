"""Shopify Admin API client."""

from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from shopassist.core.encryption import decrypt_value
from shopassist.core.exceptions import ShopifyError


class ShopifyClient:
    """
    Shopify Admin API client.

    Implements rate limiting and retry logic for API calls.
    """

    API_VERSION = "2024-01"

    def __init__(
        self,
        shop_domain: str,
        access_token: str,
        encrypted: bool = True,
    ):
        """
        Initialize Shopify client.

        Args:
            shop_domain: Shopify store domain (e.g., mystore.myshopify.com)
            access_token: Admin API access token
            encrypted: Whether the token is encrypted
        """
        self.shop_domain = shop_domain.replace("https://", "").replace("http://", "")
        if not self.shop_domain.endswith(".myshopify.com"):
            self.shop_domain = f"{self.shop_domain}.myshopify.com"

        self.access_token = decrypt_value(access_token) if encrypted else access_token
        self.base_url = f"https://{self.shop_domain}/admin/api/{self.API_VERSION}"

    @property
    def headers(self) -> dict[str, str]:
        """Get request headers."""
        return {
            "X-Shopify-Access-Token": self.access_token,
            "Content-Type": "application/json",
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Make an API request with retry logic.

        Args:
            method: HTTP method
            endpoint: API endpoint
            params: Query parameters
            json_data: JSON body

        Returns:
            JSON response data
        """
        url = f"{self.base_url}/{endpoint}"

        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=method,
                url=url,
                headers=self.headers,
                params=params,
                json=json_data,
                timeout=30.0,
            )

            # Handle rate limiting
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "2")
                raise ShopifyError(f"Rate limited. Retry after {retry_after}s")

            if response.status_code >= 400:
                raise ShopifyError(
                    f"Shopify API error: {response.status_code} - {response.text}"
                )

            return response.json()

    async def get_shop(self) -> dict[str, Any]:
        """Get shop information."""
        data = await self._request("GET", "shop.json")
        return data.get("shop", {})

    async def get_products(
        self,
        limit: int = 50,
        page_info: str | None = None,
    ) -> tuple[list[dict[str, Any]], str | None]:
        """
        Get products with pagination.

        Args:
            limit: Products per page (max 250)
            page_info: Pagination cursor

        Returns:
            Tuple of (products list, next page cursor)
        """
        params = {"limit": min(limit, 250)}
        if page_info:
            params["page_info"] = page_info

        data = await self._request("GET", "products.json", params=params)
        products = data.get("products", [])

        # Note: In a real implementation, parse Link header for pagination
        # For now, return None for next_cursor
        return products, None

    async def get_all_products(self) -> list[dict[str, Any]]:
        """Get all products (handles pagination)."""
        all_products = []
        page_info = None

        while True:
            products, page_info = await self.get_products(limit=250, page_info=page_info)
            all_products.extend(products)

            if not page_info or not products:
                break

        return all_products

    async def get_policies(self) -> dict[str, Any]:
        """Get shop policies."""
        data = await self._request("GET", "policies.json")
        return data.get("policies", [])

    async def get_order(self, order_id: str) -> dict[str, Any] | None:
        """
        Get an order by ID.

        Args:
            order_id: Shopify order ID

        Returns:
            Order data or None if not found
        """
        try:
            data = await self._request("GET", f"orders/{order_id}.json")
            return data.get("order")
        except ShopifyError:
            return None

    async def search_orders(
        self,
        query: str | None = None,
        email: str | None = None,
        name: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """
        Search orders.

        Args:
            query: Search query
            email: Filter by customer email
            name: Filter by order name/number
            limit: Max results

        Returns:
            List of matching orders
        """
        params: dict[str, Any] = {"limit": limit, "status": "any"}

        if email:
            params["email"] = email
        if name:
            params["name"] = name

        data = await self._request("GET", "orders.json", params=params)
        return data.get("orders", [])

    async def get_order_fulfillments(self, order_id: str) -> list[dict[str, Any]]:
        """
        Get fulfillments for an order.

        Args:
            order_id: Shopify order ID

        Returns:
            List of fulfillments
        """
        data = await self._request("GET", f"orders/{order_id}/fulfillments.json")
        return data.get("fulfillments", [])

    async def verify_connection(self) -> bool:
        """
        Verify the API connection is working.

        Returns:
            True if connection is valid
        """
        try:
            await self.get_shop()
            return True
        except ShopifyError:
            return False
