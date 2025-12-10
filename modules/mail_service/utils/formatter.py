from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jinja2 import (
    Environment,
    FileSystemLoader,
    TemplateNotFound as JinjaTemplateNotFound,
    select_autoescape,
)

from ..enums import EmailTemplate, TEMPLATE_SUBJECTS
from ..providers.base import TemplateNotFound


@dataclass(slots=True)
class RenderedTemplate:
    subject: str
    html_body: str
    text_body: str


class TemplateRenderer:
    def __init__(self, templates_dir: Path, cache: bool = True):
        self.env = Environment(
            loader=FileSystemLoader(templates_dir),
            autoescape=select_autoescape(["html", "xml"]),
            enable_async=False,
            cache_size=0 if not cache else 400,
        )

        self.env.globals["now"] = lambda: datetime.now(timezone.utc)

    def render(
        self,
        template: EmailTemplate,
        *,
        variables: dict[str, Any],
        explicit_subject: str | None = None,
    ) -> RenderedTemplate:
        template_path = template.value
        try:
            html = self.env.get_template(f"{template_path}.html").render(**variables)
            text = self.env.get_template(f"{template_path}.txt").render(**variables)
        except JinjaTemplateNotFound as exc:
            raise TemplateNotFound(f"Template '{template_path}' missing") from exc

        subject = explicit_subject or TEMPLATE_SUBJECTS.get(template, "Notification")
        return RenderedTemplate(subject=subject, html_body=html, text_body=text)


