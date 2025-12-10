from enum import Enum
from functools import lru_cache
from typing import Any

from pydantic import BaseModel, EmailStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    LOCAL = "local"
    DEV = "dev"
    PROD = "prod"


class ProviderRetryConfig(BaseModel):
    max_retries: int = 3
    backoff_seconds: float = 0.5


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="MAIL_", extra="ignore")

    env: Environment = Environment.LOCAL
    database_url: str = Field(..., description="Async SQLAlchemy URL, e.g. postgresql+asyncpg://...")
    default_from_email: EmailStr = Field(default="no-reply@example.com")

    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True

    sendgrid_api_key: str | None = None
    mailgun_api_key: str | None = None
    mailgun_domain: str | None = None
    yandex_api_key: str | None = None
    yandex_from_email: EmailStr | None = None

    provider_rate_per_second: int = 10
    provider_rate_per_hour: int = 1000

    scheduler_timezone: str = "UTC"
    retry: ProviderRetryConfig = ProviderRetryConfig()

    log_level: str = "INFO"

    template_cache_enabled: bool = True

    extra_provider_settings: dict[str, Any] = Field(default_factory=dict)


@lru_cache
def load_settings() -> AppSettings:
    return AppSettings()


