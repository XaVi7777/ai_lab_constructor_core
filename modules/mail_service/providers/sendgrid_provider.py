from __future__ import annotations

import httpx

from .base import BaseMailProvider, ProviderTransientError
from ..enums import ProviderName


class SendGridProvider(BaseMailProvider):
    name = ProviderName.SENDGRID
    endpoint = "https://api.sendgrid.com/v3/mail/send"

    def __init__(self, settings):
        super().__init__(settings)
        self.api_key = settings.sendgrid_api_key
        self.from_email = settings.default_from_email

    async def send_email(self, *, to: str, subject: str, html_body: str, text_body: str) -> None:
        if not self.api_key:
            raise ProviderTransientError("SendGrid API key not configured")
        payload = {
            "personalizations": [{"to": [{"email": to}]}],
            "from": {"email": self.from_email},
            "subject": subject,
            "content": [
                {"type": "text/plain", "value": text_body},
                {"type": "text/html", "value": html_body},
            ],
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(self.endpoint, headers=headers, json=payload)
            if response.status_code >= 500:
                raise ProviderTransientError(response.text)
            if response.status_code >= 400:
                raise ProviderTransientError(f"SendGrid rejected request: {response.text}")


