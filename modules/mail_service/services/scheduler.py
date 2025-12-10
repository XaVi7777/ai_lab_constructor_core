from __future__ import annotations

import uuid
from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from ..enums import EmailStatus
from ..models import EmailLog, ScheduledJob
from ..providers.base import EmailSendError
from ..schemas import (
    BulkEmailRequest,
    BulkEmailResponse,
    ScheduleEmailRequest,
    ScheduleEmailResponse,
    StatusResponse,
)
from ..services.email_sender import EmailSenderService
from ..utils.logger import configure_logging

logger = configure_logging()


class SchedulerService:
    def __init__(
        self,
        *,
        session_factory: async_sessionmaker,
        email_service: EmailSenderService,
        timezone: str,
    ):
        self.session_factory = session_factory
        self.email_service = email_service
        self.scheduler = AsyncIOScheduler(timezone=timezone)

    async def start(self) -> None:
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler started")

    async def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("Scheduler stopped")

    async def schedule(self, request: ScheduleEmailRequest) -> ScheduleEmailResponse:
        job_id = uuid.uuid4()
        trigger = self._build_trigger(request)
        async with self.session_factory() as session:
            scheduled = ScheduledJob(
                id=job_id,
                template=request.template.value,
                payload=request.variables,
                recipients=[str(email) for email in request.recipients],
                status=EmailStatus.SCHEDULED,
                scheduled_for=request.send_at,
                cron_expression=request.cron,
            )
            session.add(scheduled)
            await session.commit()

        self.scheduler.add_job(
            self._execute_job,
            trigger=trigger,
            id=str(job_id),
            args=[str(job_id)],
            replace_existing=True,
        )
        return ScheduleEmailResponse(
            job_id=str(job_id),
            status=EmailStatus.SCHEDULED,
            scheduled_for=request.send_at,
            cron=request.cron,
        )

    def _build_trigger(self, request: ScheduleEmailRequest):
        if request.cron:
            return CronTrigger.from_crontab(request.cron, timezone=self.scheduler.timezone)
        run_date = request.send_at or datetime.now(UTC)
        return DateTrigger(run_date=run_date)

    async def _execute_job(self, job_id: str) -> None:
        async with self.session_factory() as session:
            scheduled = await session.get(ScheduledJob, uuid.UUID(job_id))
            if not scheduled:
                logger.error("Scheduled job not found", extra={"job_id": job_id})
                return
            try:
                bulk_request = BulkEmailRequest(
                    recipients=scheduled.recipients,
                    template=scheduled.template,  # type: ignore[arg-type]
                    subject=None,
                    variables=scheduled.payload,
                )
                results = await self.email_service.send_bulk(
                    session,
                    bulk_request,
                    job_id=job_id,
                )
                scheduled.status = (
                    EmailStatus.SENT if all(item.status == EmailStatus.SENT for item in results) else EmailStatus.FAILED
                )
                scheduled.last_error = None
            except EmailSendError as exc:
                scheduled.status = EmailStatus.FAILED
                scheduled.last_error = str(exc)
                logger.error("Scheduled job failed", extra={"job_id": job_id, "error": str(exc)})
            finally:
                scheduled.updated_at = datetime.now(UTC)
                await session.commit()

    async def get_status(self, task_id: str) -> StatusResponse:
        async with self.session_factory() as session:
            job = await session.get(ScheduledJob, uuid.UUID(task_id))
            if job:
                return StatusResponse(
                    task_id=task_id,
                    status=job.status,
                    template=None,
                    provider=None,
                    scheduled_for=job.scheduled_for,
                    sent_at=job.updated_at,
                    error_message=job.last_error,
                    emails=job.recipients,
                )
            stmt = select(EmailLog).where(EmailLog.id == uuid.UUID(task_id))
            result = await session.execute(stmt)
            log = result.scalar_one_or_none()
            if not log:
                raise ValueError("Task not found")
            return StatusResponse(
                task_id=str(log.id),
                status=log.status,
                provider=log.provider,
                template=log.template,  # type: ignore[arg-type]
                scheduled_for=None,
                sent_at=log.sent_at,
                error_message=log.error_message,
                emails=[log.email],
            )


