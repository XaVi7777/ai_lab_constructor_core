"""Integration tests for API."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(async_client: AsyncClient):
    """Test health check endpoint."""
    response = await async_client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "app" in data
    assert "environment" in data
    assert "modules" in data


@pytest.mark.asyncio
async def test_docs_available_in_debug(async_client: AsyncClient):
    """Test that API docs are available."""
    # Note: This test assumes DEBUG=true
    response = await async_client.get("/docs")

    # Should return HTML page or redirect
    assert response.status_code in [200, 307]
