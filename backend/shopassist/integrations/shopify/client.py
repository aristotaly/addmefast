import httpx
from typing import Optional, List, Dict
from datetime import datetime

class ShopifyClient:
    def __init__(self, shop_domain: str, access_token: str):
        self.base_url = f"https://{shop_domain}/admin/api/2024-01"
        self.headers = {
            "X-Shopify-Access-Token": access_token,
            "Content-Type": "application/json"
        }

    async def get_shop_info(self) -> Dict:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.base_url}/shop.json", headers=self.headers)
            resp.raise_for_status()
            return resp.json()["shop"]

    async def get_products(self, limit: int = 50) -> List[Dict]:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.base_url}/products.json?limit={limit}", headers=self.headers)
            resp.raise_for_status()
            return resp.json()["products"]
            
    async def get_policies(self) -> List[Dict]:
        # Note: Policies API is often GraphQL only or separate endpoint
        # For MVP we try REST, if fails we might need GraphQL
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.base_url}/policies.json", headers=self.headers)
            if resp.status_code == 404:
                return []
            resp.raise_for_status()
            return resp.json()["policies"]

    async def find_order(self, order_name: str, email: str) -> Optional[Dict]:
        # Search by order name (e.g. #1001)
        # Note: Shopify API doesn't allow direct filtering by email AND name easily in REST 
        # without read_all_orders scope.
        # We search by name (status=any) and then filter by email client-side for safety.
        async with httpx.AsyncClient() as client:
            query = f"name:{order_name}"
            resp = await client.get(f"{self.base_url}/orders.json?status=any&name={order_name}", headers=self.headers)
            resp.raise_for_status()
            orders = resp.json()["orders"]
            
            for order in orders:
                if order.get("email", "").lower() == email.lower() or \
                   order.get("customer", {}).get("email", "").lower() == email.lower():
                    return order
            return None
