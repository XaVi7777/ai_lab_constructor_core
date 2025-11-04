"""Application configuration using Pydantic Settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Application
    APP_NAME: str = "AI Lab Constructor"
    APP_ENV: str = Field(default="development", pattern="^(development|staging|production)$")
    DEBUG: bool = Field(default=True)

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/ai_lab",
        description="PostgreSQL async connection string",
    )

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = Field(
        default="your-secret-key-here-change-in-production-min-32-chars",
        min_length=32,
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8080"]

    # AI Providers (optional)
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None

    # Onboarding Bot Settings
    ONBOARDING_BOT_NAME: str = "AI Assistant"
    ONBOARDING_BOT_AVATAR_URL: str = "https://api.dicebear.com/7.x/bottts/svg?seed=onboarding"
    ONBOARDING_BOT_WEBSOCKET_PATH: str = "/ws/onboarding"
    ONBOARDING_SESSION_TTL: int = 3600  # Session timeout in seconds (1 hour)
    ONBOARDING_GPT_MODEL: str = "gpt-4o-mini"
    ONBOARDING_GPT_TEMPERATURE: float = 0.7
    ONBOARDING_GPT_MAX_TOKENS: int = 500

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def database_url_sync(self) -> str:
        """Sync database URL for Alembic migrations."""
        return self.DATABASE_URL.replace("+asyncpg", "")


# Singleton instance
settings = Settings()
