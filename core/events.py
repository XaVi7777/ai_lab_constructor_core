"""Event bus implementation using Redis pub/sub."""

import json
from collections.abc import Callable
from typing import Any

from loguru import logger
from redis.asyncio import Redis


class EventBus:
    """Async event bus using Redis pub/sub for inter-module communication."""

    def __init__(self, redis: Redis) -> None:
        """
        Initialize event bus.

        Args:
            redis: Redis async client
        """
        self._redis = redis
        self._handlers: dict[str, list[Callable]] = {}

    def on(self, event: str, handler: Callable) -> None:
        """
        Subscribe to an event.

        Args:
            event: Event name
            handler: Async callback function
        """
        self._handlers.setdefault(event, []).append(handler)
        logger.info(f"Registered handler for event: {event}")

    async def emit(self, event: str, data: dict[str, Any]) -> None:
        """
        Publish an event to Redis and execute in-process handlers.

        Args:
            event: Event name
            data: Event data (must be JSON serializable)
        """
        # Publish to Redis for distributed systems
        await self._redis.publish(event, json.dumps(data))
        logger.debug(f"Published event: {event}")

        # Execute in-process handlers immediately
        for handler in self._handlers.get(event, []):
            try:
                await handler(data)
            except Exception as e:
                logger.error(f"Error in event handler for {event}: {e}")

    async def listen(self, *events: str) -> None:
        """
        Listen to events from Redis (for distributed systems).

        Args:
            *events: Event names to listen to
        """
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(*events)

        logger.info(f"Listening to events: {', '.join(events)}")

        async for message in pubsub.listen():
            if message["type"] == "message":
                event = message["channel"].decode() if isinstance(message["channel"], bytes) else message["channel"]
                data = json.loads(message["data"])

                for handler in self._handlers.get(event, []):
                    try:
                        await handler(data)
                    except Exception as e:
                        logger.error(f"Error in event handler for {event}: {e}")
