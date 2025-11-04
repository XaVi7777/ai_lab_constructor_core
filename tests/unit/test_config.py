"""Tests for configuration."""

import pytest

from core.config import Settings


def test_settings_defaults():
    """Test default settings values."""
    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://localhost/test",
        SECRET_KEY="test-secret-key-min-32-characters-long",
    )

    assert settings.APP_NAME == "AI Lab Constructor"
    assert settings.APP_ENV in ["development", "staging", "production"]
    assert settings.PORT == 8000


def test_settings_database_url_sync():
    """Test database URL sync property."""
    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://user:pass@localhost/db",
        SECRET_KEY="test-secret-key-min-32-characters-long",
    )

    # Should remove +asyncpg
    assert settings.database_url_sync == "postgresql://user:pass@localhost/db"


def test_settings_requires_secret_key():
    """Test that secret key is required."""
    with pytest.raises(ValueError):
        Settings(
            DATABASE_URL="postgresql+asyncpg://localhost/test",
            SECRET_KEY="short",  # Too short
        )
