from __future__ import annotations

import asyncio
import ssl
from email.message import EmailMessage
from smtplib import SMTP, SMTPException

from .base import BaseMailProvider, ProviderTransientError
from ..enums import ProviderName


class SMTPMailProvider(BaseMailProvider):
    name = ProviderName.SMTP

    def __init__(self, settings):
        super().__init__(settings)
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.username = settings.smtp_username
        self.password = settings.smtp_password
        self.use_tls = settings.smtp_use_tls
        self.from_email = settings.default_from_email

    async def send_email(self, *, to: str, subject: str, html_body: str, text_body: str) -> None:
        message = EmailMessage()
        message["From"] = self.from_email
        message["To"] = to
        message["Subject"] = subject
        message.set_content(text_body)
        message.add_alternative(html_body, subtype="html")

        def _send() -> None:
            try:
                with SMTP(self.host, self.port, timeout=30) as client:
                    if self.use_tls:
                        context = ssl.create_default_context()
                        client.starttls(context=context)
                    if self.username:
                        client.login(self.username, self.password)
                    client.send_message(message)
            except SMTPException as exc:  # noqa: PERF203
                raise ProviderTransientError(str(exc)) from exc

        await asyncio.to_thread(_send)


