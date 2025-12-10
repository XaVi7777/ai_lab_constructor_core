from __future__ import annotations

import httpx

from .base import BaseMailProvider, ProviderTransientError
from ..enums import ProviderName


class MailgunProvider(BaseMailProvider):
    name = ProviderName.MAILGUN

    def __init__(self, settings):
        super().__init__(settings)
        self.api_key = settings.mailgun_api_key
        self.domain = settings.mailgun_domain
        self.from_email = settings.default_from_email

    async def send_email(self, *, to: str, subject: str, html_body: str, text_body: str) -> None:
        if not self.api_key or not self.domain:
            raise ProviderTransientError("Mailgun credentials missing")
        data = {
            "from": self.from_email,
            "to": [to],
            "subject": subject,
            "text": text_body,
            "html": html_body,
        }
        auth = ("api", self.api_key)
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                f"https://api.mailgun.net/v3/{self.domain}/messages",
                auth=auth,
                data=data,
            )
            if response.status_code >= 500:
                raise ProviderTransientError(response.text)
            if response.status_code >= 400:
                raise ProviderTransientError(f"Mailgun rejected request: {response.text}")


