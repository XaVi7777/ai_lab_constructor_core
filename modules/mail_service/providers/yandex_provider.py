from __future__ import annotations

import httpx

from .base import BaseMailProvider, ProviderTransientError
from ..enums import ProviderName


class Yandex360Provider(BaseMailProvider):
    name = ProviderName.YANDEX
    endpoint = "https://api360.yandex.net/smtpc/mail/send"

    def __init__(self, settings):
        super().__init__(settings)
        self.api_key = settings.yandex_api_key
        self.from_email = settings.yandex_from_email or settings.default_from_email

    async def send_email(self, *, to: str, subject: str, html_body: str, text_body: str) -> None:
        if not self.api_key:
            raise ProviderTransientError("Yandex 360 API key not configured")
        payload = {
            "from": self.from_email,
            "to": [to],
            "subject": subject,
            "text": text_body,
            "html": html_body,
        }
        headers = {"Authorization": f"OAuth {self.api_key}"}
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(self.endpoint, headers=headers, json=payload)
            if response.status_code >= 500:
                raise ProviderTransientError(response.text)
            if response.status_code >= 400:
                raise ProviderTransientError(f"Yandex 360 returned {response.status_code}: {response.text}")


