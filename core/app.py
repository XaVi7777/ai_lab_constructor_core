"""FastAPI application factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from core.config import settings
from core.database import engine
from core.exceptions import AppException
from core.loader import loader
from core.middleware import LoggingMiddleware
from core.module_config import load_modules_config
from core.registry import registry


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context manager.

    Handles startup and shutdown events.
    """
    # Startup
    logger.info(f"Starting {settings.APP_NAME} in {settings.APP_ENV} mode")

    # Load modules
    load_modules()

    # Register module routers dynamically (AFTER loading modules)
    register_routers(app)

    yield

    # Shutdown
    logger.info("Shutting down application")
    await engine.dispose()


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.

    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        debug=settings.DEBUG,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Logging middleware
    app.add_middleware(LoggingMiddleware)

    # Exception handlers
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        """Handle custom application exceptions."""
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "app": settings.APP_NAME,
            "environment": settings.APP_ENV,
            "modules": [
                {"name": m.name, "version": m.version, "enabled": m.enabled}
                for m in registry.get_all()
            ],
        }

    return app


def load_modules() -> None:
    """Load modules from configuration."""
    try:
        modules_config = load_modules_config()
        loaded_modules = loader.load_from_config(modules_config)
        logger.info(f"Loaded {len(loaded_modules)} modules")
    except Exception as e:
        logger.error(f"Failed to load modules: {e}")
        logger.warning("Continuing without modules...")


def register_routers(app: FastAPI) -> None:
    """
    Register all module routers and Socket.IO apps dynamically.

    Args:
        app: FastAPI application instance
    """
    enabled_modules = registry.get_enabled()

    if not enabled_modules:
        logger.warning("No enabled modules found")
        return

    router_count = 0
    socket_count = 0

    for module in enabled_modules:
        # Register FastAPI router
        if module.router:
            app.include_router(
                module.router,
                prefix=f"/api/v1/{module.name}",
                tags=[module.name.replace("_", " ").title()],
            )
            logger.info(f"Registered router for module: {module.name}")
            router_count += 1

        # Mount Socket.IO app if present
        if module.socket_app:
            websocket_path = f"/ws/{module.name}"
            app.mount(websocket_path, module.socket_app)
            logger.info(f"Mounted Socket.IO app for module: {module.name} at {websocket_path}")
            socket_count += 1

        if not module.router and not module.socket_app:
            logger.warning(f"Module {module.name} has no router or socket app")

    logger.success(
        f"Registered {router_count} module routers and {socket_count} Socket.IO apps"
    )
