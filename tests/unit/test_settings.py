"""
Unit tests for settings module.
"""
import pytest

from core.settings import Settings, get_settings


class TestSettings:
    """Test Settings class."""

    def test_settings_defaults(self) -> None:
        """Test default settings values."""
        settings = Settings()
        assert settings.app_env == "development"
        assert settings.app_port == 8000
        assert settings.postgres_port == 5432
        assert settings.redis_port == 6379

    def test_database_url_generation(self) -> None:
        """Test database URL generation."""
        settings = Settings(
            postgres_user="test",
            postgres_password="pass",
            postgres_host="localhost",
            postgres_port=5432,
            postgres_db="testdb",
        )
        expected = "postgresql+asyncpg://test:pass@localhost:5432/testdb"
        assert settings.database_url == expected

    def test_redis_url_generation(self) -> None:
        """Test Redis URL generation."""
        settings = Settings(
            redis_host="localhost", redis_port=6379, redis_password="pass", redis_db=0
        )
        expected = "redis://:pass@localhost:6379/0"
        assert settings.redis_url == expected

    def test_is_production(self) -> None:
        """Test production environment detection."""
        settings = Settings(app_env="production")
        assert settings.is_production is True
        assert settings.is_development is False

    def test_is_development(self) -> None:
        """Test development environment detection."""
        settings = Settings(app_env="development")
        assert settings.is_development is True
        assert settings.is_production is False

    def test_log_level_validation(self) -> None:
        """Test log level validation."""
        settings = Settings(app_log_level="DEBUG")
        assert settings.app_log_level == "DEBUG"

        with pytest.raises(ValueError):
            Settings(app_log_level="INVALID")

    def test_get_settings_singleton(self) -> None:
        """Test that get_settings returns singleton."""
        settings1 = get_settings()
        settings2 = get_settings()
        assert settings1 is settings2
