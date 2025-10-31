"""
Application settings management using Pydantic Settings.
Loads configuration from environment variables and .env files.
"""
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application settings
    app_env: str = Field(default="development", description="Application environment")
    app_debug: bool = Field(default=False, description="Debug mode")
    app_log_level: str = Field(default="INFO", description="Log level")
    app_port: int = Field(default=8000, description="Application port")

    # Database settings
    postgres_host: str = Field(default="localhost", description="PostgreSQL host")
    postgres_port: int = Field(default=5432, description="PostgreSQL port")
    postgres_user: str = Field(default="ailab", description="PostgreSQL user")
    postgres_password: str = Field(default="ailab_password", description="PostgreSQL password")
    postgres_db: str = Field(default="ailab_db", description="PostgreSQL database name")

    # Redis settings
    redis_host: str = Field(default="localhost", description="Redis host")
    redis_port: int = Field(default=6379, description="Redis port")
    redis_password: str = Field(default="redis_password", description="Redis password")
    redis_db: int = Field(default=0, description="Redis database number")

    # AI SDK API Keys
    openai_api_key: str = Field(default="", description="OpenAI API key")

    # Module configuration
    module_storage_path: str = Field(default="./modules", description="Path to modules directory")
    module_auto_load: bool = Field(default=True, description="Auto-load modules on startup")

    # Event Bus settings
    event_bus_enabled: bool = Field(default=True, description="Enable event bus")
    event_bus_consumer_group: str = Field(
        default="ai_lab_default", description="Event bus consumer group"
    )

    # Security
    secret_key: str = Field(
        default="change-me-in-production", description="Secret key for encryption"
    )
    api_key_enabled: bool = Field(default=False, description="Enable API key authentication")

    # CORS settings
    cors_origins: List[str] = Field(
        default=["http://localhost:3000"], description="CORS allowed origins"
    )
    cors_credentials: bool = Field(default=True, description="CORS allow credentials")
    cors_methods: List[str] = Field(default=["*"], description="CORS allowed methods")
    cors_headers: List[str] = Field(default=["*"], description="CORS allowed headers")

    # Rate limiting
    rate_limit_enabled: bool = Field(default=False, description="Enable rate limiting")
    rate_limit_requests: int = Field(default=100, description="Rate limit requests")
    rate_limit_window: int = Field(default=60, description="Rate limit window in seconds")

    @field_validator("app_log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v_upper

    @property
    def database_url(self) -> str:
        """Get PostgreSQL database URL."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def database_url_sync(self) -> str:
        """Get PostgreSQL database URL for synchronous operations (Alembic)."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def redis_url(self) -> str:
        """Get Redis URL."""
        return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.app_env == "development"

    @property
    def module_storage_dir(self) -> Path:
        """Get module storage directory as Path object."""
        return Path(self.module_storage_path).resolve()


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings singleton.
    Uses LRU cache to ensure single instance.
    """
    return Settings()


# Convenience function for accessing settings
settings = get_settings()
