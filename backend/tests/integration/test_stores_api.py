"""Integration tests for stores API."""

import pytest
from httpx import AsyncClient

from shopassist.db.models import User


@pytest.mark.asyncio
class TestStoresAPI:
    """Tests for store management API endpoints."""

    async def test_create_store(self, client: AsyncClient, test_user: User, auth_headers: dict):
        """Test creating a store."""
        response = await client.post(
            "/api/v1/stores",
            json={"name": "Test Store", "domain": "test.myshopify.com"},
            headers=auth_headers,
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Store"
        assert data["domain"] == "test.myshopify.com"
        assert "store_key" in data
        assert len(data["store_key"]) > 20

    async def test_list_stores(self, client: AsyncClient, test_store, auth_headers: dict):
        """Test listing stores."""
        response = await client.get(
            "/api/v1/stores",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert data[0]["name"] == test_store.name

    async def test_get_store(self, client: AsyncClient, test_store, auth_headers: dict):
        """Test getting a specific store."""
        response = await client.get(
            f"/api/v1/stores/{test_store.id}",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_store.id)
        assert data["name"] == test_store.name

    async def test_update_store(self, client: AsyncClient, test_store, auth_headers: dict):
        """Test updating a store."""
        response = await client.patch(
            f"/api/v1/stores/{test_store.id}",
            json={"name": "Updated Store Name"},
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Store Name"

    async def test_get_store_settings(self, client: AsyncClient, test_store, auth_headers: dict):
        """Test getting store settings."""
        response = await client.get(
            f"/api/v1/stores/{test_store.id}/settings",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "auto_send_enabled" in data
        assert "min_confidence_autosend" in data

    async def test_update_store_settings(self, client: AsyncClient, test_store, auth_headers: dict):
        """Test updating store settings."""
        response = await client.patch(
            f"/api/v1/stores/{test_store.id}/settings",
            json={
                "auto_send_enabled": True,
                "min_confidence_autosend": 0.90,
            },
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["auto_send_enabled"] is True
        assert data["min_confidence_autosend"] == 0.90

    async def test_store_not_found(self, client: AsyncClient, auth_headers: dict):
        """Test accessing non-existent store."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = await client.get(
            f"/api/v1/stores/{fake_id}",
            headers=auth_headers,
        )
        
        assert response.status_code == 404

    async def test_store_unauthorized(self, client: AsyncClient, test_store):
        """Test accessing store without authentication."""
        response = await client.get(
            f"/api/v1/stores/{test_store.id}",
        )
        
        assert response.status_code == 403  # No auth header
