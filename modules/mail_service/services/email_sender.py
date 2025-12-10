from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from ..config import AppSettings
from ..enums import EmailStatus, ProviderName
from ..models import EmailLog
from ..providers.base import (
    BaseMailProvider,
    EmailSendError,
    ProviderUnavailable,
    RateLimitExceeded,
    TemplateNotFound,
)
from ..schemas import BulkEmailRequest, BulkEmailResponseItem, EmailSendRequest
from ..services.rate_limiter import RateLimiter
from ..utils.formatter import TemplateRenderer
from ..utils.logger import configure_logging

logger = configure_logging()


class EmailSenderService:
    def __init__(
        self,
        *,
        settings: AppSettings,
        renderer: TemplateRenderer,
        providers: list[BaseMailProvider],
        rate_limiter: RateLimiter,
    ):
        self.settings = settings
        self.renderer = renderer
        self.providers = providers
        self.rate_limiter = rate_limiter

    async def send_single(
        self,
        session: AsyncSession,
        payload: EmailSendRequest,
        *,
        job_id: str | None = None,
    ) -> EmailLog:
        rendered = self.renderer.render(
            payload.template,
            variables=payload.variables,
            explicit_subject=payload.subject,
        )

        log = EmailLog(
            email=str(payload.email),
            template=payload.template.value,
            status=EmailStatus.SCHEDULED,
            provider=None,
            payload=payload.model_dump(),
            job_id=job_id,
        )
        session.add(log)
        await session.flush()

        try:
            provider = await self._dispatch_to_providers(
                to=payload.email,
                subject=rendered.subject,
                html_body=rendered.html_body,
                text_body=rendered.text_body,
            )
            log.status = EmailStatus.SENT
            log.provider = provider.value
            log.sent_at = datetime.now(UTC)
            log.error_message = None
        except TemplateNotFound:
            log.status = EmailStatus.FAILED
            log.error_message = "Template missing"
            await session.commit()
            raise
        except EmailSendError as exc:
            log.status = EmailStatus.FAILED
            log.error_message = str(exc)
            await session.commit()
            raise
        finally:
            await session.commit()

        logger.info("Email delivered", extra={"log_id": str(log.id), "provider": log.provider})
        return log

    async def send_bulk(
        self,
        session: AsyncSession,
        payload: BulkEmailRequest,
        *,
        job_id: str | None = None,
    ) -> list[BulkEmailResponseItem]:
        results: list[BulkEmailResponseItem] = []
        for recipient in payload.recipients:
            single_request = EmailSendRequest(
                email=recipient,
                template=payload.template,
                subject=payload.subject,
                variables=payload.variables,
            )
            try:
                log = await self.send_single(session, single_request, job_id=job_id)
                results.append(
                    BulkEmailResponseItem(
                        email=recipient,
                        log_id=str(log.id),
                        status=log.status,
                        provider=log.provider,
                    )
                )
            except EmailSendError as exc:
                results.append(
                    BulkEmailResponseItem(
                        email=recipient,
                        log_id=str(log.id),
                        status=EmailStatus.FAILED,
                        provider=log.provider,
                        error_message=str(exc),
                    )
                )
        return results

    async def _dispatch_to_providers(
        self,
        *,
        to: str,
        subject: str,
        html_body: str,
        text_body: str,
    ) -> ProviderName:
        last_error: Exception | None = None
        for provider in self.providers:
            try:
                await self.rate_limiter.acquire(provider.name.value)
                await provider.deliver_with_retry(
                    to=to,
                    subject=subject,
                    html_body=html_body,
                    text_body=text_body,
                )
                return provider.name
            except RateLimitExceeded as exc:
                logger.warning("Rate limit hit", extra={"provider": provider.name.value, "error": str(exc)})
                last_error = exc
                continue
            except ProviderUnavailable as exc:
                logger.warning("Provider unavailable", extra={"provider": provider.name.value, "error": str(exc)})
                last_error = exc
                continue
        raise ProviderUnavailable(str(last_error) if last_error else "All providers failed")


