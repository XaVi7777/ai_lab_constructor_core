"""Redis client configuration."""

from collections.abc import AsyncGenerator

from redis.asyncio import Redis

from core.config import settings


async def get_redis() -> AsyncGenerator[Redis, None]:
    """
    Redis client dependency for FastAPI.

    Yields:
        Redis: Redis async client
    """
    redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        yield redis
    finally:
        await redis.close()
