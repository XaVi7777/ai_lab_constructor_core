"""
Pytest configuration and fixtures for tests.
"""
import asyncio
from typing import AsyncIterator, Iterator

import pytest
from httpx import AsyncClient

from core.settings import Settings
from infrastructure.storage.database import Database
from infrastructure.storage.redis_cache import RedisCache
from main import app


@pytest.fixture(scope="session")
def event_loop() -> Iterator[asyncio.AbstractEventLoop]:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def test_settings() -> Settings:
    """Get test settings."""
    return Settings(
        app_env="testing",
        app_debug=True,
        postgres_host="localhost",
        postgres_db="ailab_test",
        redis_db=15,  # Use different DB for tests
    )


@pytest.fixture
async def test_db(test_settings: Settings) -> AsyncIterator[Database]:
    """Create test database."""
    db = Database(test_settings.database_url, echo=False)
    await db.create_tables()
    yield db
    await db.drop_tables()
    await db.close()


@pytest.fixture
async def test_cache(test_settings: Settings) -> AsyncIterator[RedisCache]:
    """Create test Redis cache."""
    cache = RedisCache(test_settings.redis_url)
    await cache.connect()
    yield cache
    # Clear all test data
    await cache.clear_pattern("*")
    await cache.disconnect()


@pytest.fixture
async def async_client() -> AsyncIterator[AsyncClient]:
    """Create async HTTP client for API testing."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
