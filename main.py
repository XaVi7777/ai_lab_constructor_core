"""Application entry point."""

import sys
from pathlib import Path

import uvicorn
from loguru import logger

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.app import create_app
from core.config import settings

# Create FastAPI application
app = create_app()

if __name__ == "__main__":
    logger.info(f"Starting {settings.APP_NAME} on {settings.HOST}:{settings.PORT}")

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info",
    )
