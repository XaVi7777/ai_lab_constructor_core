"""
Main entry point for AI Lab Constructor application.
Sets up logging and starts the FastAPI application.
"""
import sys
from pathlib import Path

from loguru import logger

from core.settings import get_settings
from interfaces.rest.fastapi_app import create_app


def setup_logging() -> None:
    """Configure application logging using loguru."""
    settings = get_settings()

    # Remove default logger
    logger.remove()

    # Add console logger
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.app_log_level,
        colorize=True,
    )

    # Add file logger
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    logger.add(
        log_dir / "ai_lab_{time:YYYY-MM-DD}.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=settings.app_log_level,
        rotation="00:00",
        retention="30 days",
        compression="zip",
    )

    logger.info(f"Logging configured with level: {settings.app_log_level}")


def main() -> None:
    """Main entry point."""
    # Setup logging
    setup_logging()

    settings = get_settings()
    logger.info(f"Starting AI Lab Constructor in {settings.app_env} environment")
    logger.info(f"Debug mode: {settings.app_debug}")

    # Log configuration
    logger.debug(f"Database URL: {settings.database_url}")
    logger.debug(f"Redis URL: {settings.redis_url}")
    logger.debug(f"Module storage: {settings.module_storage_path}")
    logger.debug(f"Event bus enabled: {settings.event_bus_enabled}")


# Create FastAPI app
app = create_app()


def cli() -> None:
    """CLI entry point for running the application."""
    import uvicorn

    main()

    settings = get_settings()

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.app_port,
        reload=settings.app_debug,
        log_level=settings.app_log_level.lower(),
    )


if __name__ == "__main__":
    cli()
