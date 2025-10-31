"""
Integration tests for REST API endpoints.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.integration
class TestHealthEndpoint:
    """Test health check endpoint."""

    async def test_health_check(self, async_client: AsyncClient) -> None:
        """Test health check returns 200."""
        response = await async_client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "services" in data


@pytest.mark.integration
class TestModuleEndpoints:
    """Test module management endpoints."""

    async def test_list_modules(self, async_client: AsyncClient) -> None:
        """Test listing modules."""
        response = await async_client.get("/modules")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
