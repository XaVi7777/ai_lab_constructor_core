from __future__ import annotations

import asyncio
from collections import defaultdict, deque
from datetime import UTC, datetime

from ..providers.base import RateLimitExceeded


class RateLimiter:
    def __init__(self, per_second: int, per_hour: int):
        self.per_second = per_second
        self.per_hour = per_hour
        self._per_second_windows: dict[str, deque[float]] = defaultdict(deque)
        self._per_hour_windows: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def acquire(self, provider_name: str) -> None:
        async with self._lock:
            now = datetime.now(UTC).timestamp()
            second_window = self._per_second_windows[provider_name]
            hour_window = self._per_hour_windows[provider_name]

            while second_window and now - second_window[0] >= 1:
                second_window.popleft()
            while hour_window and now - hour_window[0] >= 3600:
                hour_window.popleft()

            if len(second_window) >= self.per_second or len(hour_window) >= self.per_hour:
                raise RateLimitExceeded(
                    f"Provider {provider_name} rate limit exceeded "
                    f"({len(second_window)} / {self.per_second} per second, "
                    f"{len(hour_window)} / {self.per_hour} per hour)"
                )

            second_window.append(now)
            hour_window.append(now)


