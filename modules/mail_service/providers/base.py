from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Protocol

from ..config import AppSettings
from ..enums import ProviderName


class EmailSendError(Exception):
    """Generic email sending failure."""


class ProviderUnavailable(EmailSendError):
    """Provider permanently unavailable."""


class TemplateNotFound(EmailSendError):
    """Requested template file missing."""


class RateLimitExceeded(EmailSendError):
    """Rate limiter denied the request."""


class ProviderTransientError(EmailSendError):
    """Retryable provider error."""


@dataclass(slots=True)
class ProviderContext:
    settings: AppSettings


class ProviderCredentials(Protocol):
    ...


class BaseMailProvider(ABC):
    name: ProviderName

    def __init__(self, settings: AppSettings):
        self.settings = settings
        self.max_retries = settings.retry.max_retries
        self.backoff = settings.retry.backoff_seconds

    @abstractmethod
    async def send_email(
        self,
        *,
        to: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> None:
        ...

    async def deliver_with_retry(self, **kwargs) -> None:
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                await self.send_email(**kwargs)
                return
            except ProviderTransientError as exc:
                last_error = exc
                await asyncio.sleep(self.backoff * attempt)
            except Exception as exc:  # noqa: BLE001
                raise ProviderUnavailable(str(exc)) from exc
        raise ProviderUnavailable(str(last_error) if last_error else "Unknown provider error")


