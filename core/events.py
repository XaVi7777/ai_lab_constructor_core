"""
Event bus implementation for asynchronous messaging between components.
Uses Redis Streams for distributed event handling.
"""
import asyncio
import json
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

from loguru import logger
from pydantic import BaseModel, Field
from redis import asyncio as aioredis


class Event(BaseModel):
    """Event model for the event bus."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    type: str = Field(..., description="Event type identifier")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Event payload data")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")
    source: Optional[str] = Field(None, description="Event source identifier")
    correlation_id: Optional[str] = Field(None, description="Correlation ID for tracking")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


EventHandler = Callable[[Event], Any]


class EventBus:
    """
    Asynchronous event bus using Redis Streams.
    Provides publish-subscribe pattern for inter-service communication.
    """

    def __init__(self, redis_url: str, consumer_group: str = "ai_lab_default") -> None:
        """
        Initialize event bus.

        Args:
            redis_url: Redis connection URL
            consumer_group: Consumer group name for this instance
        """
        self.redis_url = redis_url
        self.consumer_group = consumer_group
        self._redis: Optional[aioredis.Redis] = None
        self._handlers: Dict[str, List[EventHandler]] = {}
        self._running = False
        self._consumer_task: Optional[asyncio.Task[None]] = None

    async def connect(self) -> None:
        """Establish connection to Redis."""
        try:
            self._redis = await aioredis.from_url(
                self.redis_url, encoding="utf-8", decode_responses=True
            )
            await self._redis.ping()
            logger.info("Event bus connected to Redis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise

    async def disconnect(self) -> None:
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            logger.info("Event bus disconnected from Redis")

    async def publish(self, event: Event) -> str:
        """
        Publish event to the event bus.

        Args:
            event: Event to publish

        Returns:
            Message ID from Redis stream
        """
        if not self._redis:
            raise RuntimeError("Event bus not connected")

        stream_key = f"events:{event.type}"
        message_data = {
            "event_id": event.id,
            "payload": json.dumps(event.payload),
            "timestamp": event.timestamp.isoformat(),
            "source": event.source or "unknown",
            "correlation_id": event.correlation_id or "",
        }

        message_id = await self._redis.xadd(stream_key, message_data)
        logger.debug(f"Published event {event.type} with ID {message_id}")
        return message_id

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        """
        Subscribe to events of a specific type.

        Args:
            event_type: Type of events to handle
            handler: Async function to handle events
        """
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        logger.info(f"Subscribed handler to event type: {event_type}")

    async def start_consuming(self) -> None:
        """Start consuming events from subscribed streams."""
        if not self._redis:
            raise RuntimeError("Event bus not connected")

        if self._running:
            logger.warning("Event consumer already running")
            return

        self._running = True

        # Create consumer groups for subscribed event types
        for event_type in self._handlers.keys():
            stream_key = f"events:{event_type}"
            try:
                await self._redis.xgroup_create(
                    stream_key, self.consumer_group, id="0", mkstream=True
                )
                logger.info(f"Created consumer group for {event_type}")
            except aioredis.ResponseError as e:
                if "BUSYGROUP" not in str(e):
                    raise

        # Start consumer task
        self._consumer_task = asyncio.create_task(self._consume_events())
        logger.info("Event consumer started")

    async def stop_consuming(self) -> None:
        """Stop consuming events."""
        self._running = False
        if self._consumer_task:
            self._consumer_task.cancel()
            try:
                await self._consumer_task
            except asyncio.CancelledError:
                pass
        logger.info("Event consumer stopped")

    async def _consume_events(self) -> None:
        """Internal method to consume events from Redis streams."""
        if not self._redis:
            return

        consumer_name = f"consumer-{uuid4().hex[:8]}"
        streams = {f"events:{event_type}": ">" for event_type in self._handlers.keys()}

        while self._running:
            try:
                # Read from streams
                messages = await self._redis.xreadgroup(
                    self.consumer_group,
                    consumer_name,
                    streams,
                    count=10,
                    block=1000,
                )

                if not messages:
                    continue

                # Process messages
                for stream_key, stream_messages in messages:
                    event_type = stream_key.split(":")[-1]
                    handlers = self._handlers.get(event_type, [])

                    for message_id, message_data in stream_messages:
                        try:
                            # Reconstruct event
                            event = Event(
                                id=message_data["event_id"],
                                type=event_type,
                                payload=json.loads(message_data["payload"]),
                                timestamp=datetime.fromisoformat(message_data["timestamp"]),
                                source=message_data.get("source"),
                                correlation_id=message_data.get("correlation_id"),
                            )

                            # Call handlers
                            for handler in handlers:
                                try:
                                    if asyncio.iscoroutinefunction(handler):
                                        await handler(event)
                                    else:
                                        handler(event)
                                except Exception as e:
                                    logger.error(f"Error in event handler: {e}", exc_info=True)

                            # Acknowledge message
                            await self._redis.xack(stream_key, self.consumer_group, message_id)

                        except Exception as e:
                            logger.error(f"Error processing message: {e}", exc_info=True)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in event consumer: {e}", exc_info=True)
                await asyncio.sleep(5)  # Back off on error

    async def __aenter__(self) -> "EventBus":
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit."""
        await self.stop_consuming()
        await self.disconnect()
