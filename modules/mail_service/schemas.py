from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field

from .enums import EmailCategory, EmailStatus, EmailTemplate, TEMPLATE_CATEGORY_MAP


class EmailSendRequest(BaseModel):
    email: EmailStr
    template: EmailTemplate
    subject: str | None = None
    variables: dict[str, Any] = Field(default_factory=dict)

    @property
    def category(self) -> EmailCategory:
        return TEMPLATE_CATEGORY_MAP[self.template]


class EmailSendResponse(BaseModel):
    log_id: str
    email: EmailStr
    status: EmailStatus
    provider: str
    template: EmailTemplate
    sent_at: datetime | None = None
    error_message: str | None = None


class BulkEmailRequest(BaseModel):
    recipients: list[EmailStr]
    template: EmailTemplate
    subject: str | None = None
    variables: dict[str, Any] = Field(default_factory=dict)


class BulkEmailResponseItem(BaseModel):
    email: EmailStr
    log_id: str
    status: EmailStatus
    provider: str | None = None
    error_message: str | None = None


class BulkEmailResponse(BaseModel):
    results: list[BulkEmailResponseItem]


class ScheduleEmailRequest(BaseModel):
    recipients: list[EmailStr]
    template: EmailTemplate
    subject: str | None = None
    variables: dict[str, Any] = Field(default_factory=dict)
    send_at: datetime | None = None
    cron: str | None = None


class ScheduleEmailResponse(BaseModel):
    job_id: str
    status: EmailStatus
    scheduled_for: datetime | None = None
    cron: str | None = None


class StatusResponse(BaseModel):
    task_id: str
    status: EmailStatus
    provider: str | None = None
    template: EmailTemplate | None = None
    scheduled_for: datetime | None = None
    sent_at: datetime | None = None
    error_message: str | None = None
    emails: list[EmailStr] | None = None


