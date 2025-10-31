"""
FastAPI application setup and configuration.
Main REST API interface for the AI Lab Constructor.
"""
from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict, List

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from pydantic import BaseModel, Field

from application.ai_router import AIRouter
from application.chat_orchestrator import ChatOrchestrator
from application.module_manager import ModuleManager
from core.events import EventBus
from core.settings import get_settings
from domain.value_objects.ai_request import AIRequest
from infrastructure.storage.database import Database
from infrastructure.storage.redis_cache import RedisCache


# Pydantic models for API requests/responses
class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    services: Dict[str, bool]


class ChatRequest(BaseModel):
    """Chat request model."""

    message: str = Field(..., description="User message")
    sdk_name: str = Field(default="openai", description="SDK to use")
    conversation_id: str | None = Field(None, description="Conversation ID for context")
    system_prompt: str | None = Field(None, description="System prompt")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(None, gt=0)


class ChatResponse(BaseModel):
    """Chat response model."""

    conversation_id: str
    message_id: str
    content: str
    model: str
    tokens_used: int


class ModuleInfo(BaseModel):
    """Module information model."""

    id: str
    name: str
    version: str
    status: str
    capabilities: List[str]
    health_status: bool


class ErrorResponse(BaseModel):
    """Error response model."""

    detail: str
    error_type: str | None = None


# Application state
class AppState:
    """Application state container."""

    db: Database | None = None
    cache: RedisCache | None = None
    event_bus: EventBus | None = None
    chat_orchestrator: ChatOrchestrator | None = None
    module_manager: ModuleManager | None = None
    ai_router: AIRouter | None = None


app_state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    settings = get_settings()

    # Startup
    logger.info("Starting AI Lab Constructor application...")

    try:
        # Initialize database
        app_state.db = Database(settings.database_url, echo=settings.app_debug)
        await app_state.db.create_tables()
        logger.info("Database initialized")

        # Initialize Redis cache
        app_state.cache = RedisCache(settings.redis_url)
        await app_state.cache.connect()
        logger.info("Redis cache initialized")

        # Initialize event bus
        if settings.event_bus_enabled:
            app_state.event_bus = EventBus(
                settings.redis_url, settings.event_bus_consumer_group
            )
            await app_state.event_bus.connect()
            logger.info("Event bus initialized")

        # Initialize application services
        app_state.chat_orchestrator = ChatOrchestrator(app_state.event_bus)
        app_state.module_manager = ModuleManager(
            settings.module_storage_dir, app_state.event_bus
        )
        app_state.ai_router = AIRouter(default_sdk="openai")

        # Load modules if auto-load enabled
        if settings.module_auto_load:
            modules_config = settings.module_storage_dir / "modules.yaml"
            if modules_config.exists():
                await app_state.module_manager.load_modules_from_config(modules_config)
                logger.info("Modules loaded from config")

        logger.info("Application started successfully")

        yield

    finally:
        # Shutdown
        logger.info("Shutting down application...")

        if app_state.event_bus:
            await app_state.event_bus.disconnect()

        if app_state.cache:
            await app_state.cache.disconnect()

        if app_state.db:
            await app_state.db.close()

        logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.

    Returns:
        Configured FastAPI instance
    """
    settings = get_settings()

    app = FastAPI(
        title="AI Lab Constructor Core",
        description="Python Core Framework for AI SDK with modular architecture",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_credentials,
        allow_methods=settings.cors_methods,
        allow_headers=settings.cors_headers,
    )

    # Health check endpoint
    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check() -> HealthResponse:
        """Health check endpoint."""
        services = {
            "database": app_state.db is not None,
            "cache": app_state.cache is not None,
            "event_bus": app_state.event_bus is not None,
        }

        return HealthResponse(
            status="healthy" if all(services.values()) else "degraded",
            version="0.1.0",
            services=services,
        )

    # Chat endpoints
    @app.post("/chat", response_model=ChatResponse, tags=["Chat"])
    async def chat(request: ChatRequest) -> ChatResponse:
        """
        Send a chat message and get AI response.
        """
        if not app_state.chat_orchestrator:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Chat orchestrator not initialized",
            )

        try:
            # Create or get conversation
            if request.conversation_id:
                # TODO: Load conversation from database
                conversation = await app_state.chat_orchestrator.create_conversation(
                    request.sdk_name
                )
            else:
                conversation = await app_state.chat_orchestrator.create_conversation(
                    request.sdk_name
                )

            # Send message
            response_message = await app_state.chat_orchestrator.send_message(
                conversation=conversation,
                content=request.message,
                system_prompt=request.system_prompt,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            )

            return ChatResponse(
                conversation_id=str(conversation.id),
                message_id=str(response_message.id),
                content=response_message.content,
                model=response_message.model or "unknown",
                tokens_used=response_message.tokens_used or 0,
            )

        except KeyError as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e),
            )
        except Exception as e:
            logger.error(f"Chat error: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=str(e),
            )

    # Module management endpoints
    @app.get("/modules", response_model=List[ModuleInfo], tags=["Modules"])
    async def list_modules() -> List[ModuleInfo]:
        """List all available modules."""
        if not app_state.module_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Module manager not initialized",
            )

        modules = app_state.module_manager.list_modules()
        return [
            ModuleInfo(
                id=str(m.id),
                name=m.name,
                version=m.version,
                status=m.status.value,
                capabilities=m.capabilities,
                health_status=m.health_status,
            )
            for m in modules
        ]

    @app.get("/modules/{module_name}", response_model=ModuleInfo, tags=["Modules"])
    async def get_module(module_name: str) -> ModuleInfo:
        """Get information about a specific module."""
        if not app_state.module_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Module manager not initialized",
            )

        try:
            module = app_state.module_manager.get_module(module_name)
            return ModuleInfo(
                id=str(module.id),
                name=module.name,
                version=module.version,
                status=module.status.value,
                capabilities=module.capabilities,
                health_status=module.health_status,
            )
        except KeyError:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Module '{module_name}' not found",
            )

    @app.post("/modules/{module_name}/health", tags=["Modules"])
    async def check_module_health(module_name: str) -> Dict[str, bool]:
        """Check health of a specific module."""
        if not app_state.module_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Module manager not initialized",
            )

        try:
            is_healthy = await app_state.module_manager.check_module_health(module_name)
            return {"healthy": is_healthy}
        except KeyError:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Module '{module_name}' not found",
            )

    # Error handlers
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request, exc):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request, exc):
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )

    return app
