# AI Lab Constructor Core — Stack & Architecture

**Purpose:**
This document describes a modern, production-ready Python backend architecture using a **modular monolith** approach. The system provides a scalable foundation with a clear path to microservices when needed.

---

## Concept Summary

- **Core**: Application factory, database connection, event bus, service registry, and common infrastructure
- **Modules**: Self-contained feature packages (auth, ai_chat, users) with models, routers, services, and schemas
- **Communication**: Redis pub/sub event bus for loose coupling between modules
- **Database**: Shared PostgreSQL with unified Alembic migrations
- **Scalability**: Starts as monolith, can evolve to microservices by extracting modules

**Philosophy**: Start simple, scale when needed. No premature optimization.

---

## Technology Stack

### Core Technologies
- **Web Framework**: FastAPI 0.104+ (modern, async-first, excellent auto-docs)
- **ASGI Server**: Uvicorn (dev) / Gunicorn + Uvicorn workers (production)
- **Database**: PostgreSQL 15+ (JSONB support for flexibility)
- **ORM**: SQLAlchemy 2.x (async, declarative, type-safe)
- **DB Driver**: asyncpg (fastest PostgreSQL driver for Python)
- **Cache & Queue**: Redis 7+ (caching, pub/sub, session storage)
- **Config**: Pydantic Settings v2 (type-safe environment configuration)
- **Package Manager**: Poetry (modern dependency management)

### Development & Quality
- **Validation**: Pydantic v2 (data validation & serialization)
- **Auth**: PyJWT + passlib (JWT tokens, password hashing)
- **Logging**: loguru (simple, powerful structured logging)
- **Testing**: pytest + httpx + pytest-asyncio
- **Linting**: ruff (blazing fast) + mypy (static typing)
- **Formatting**: ruff format (replaces black)
- **Pre-commit**: automated quality checks

### Optional (when needed)
- **Background Tasks**: Celery or ARQ (heavy async jobs)
- **Monitoring**: Prometheus + Grafana
- **Tracing**: OpenTelemetry
- **API Gateway**: Kong or Traefik (for microservices migration)

---

## Architecture Overview

### Pattern: Modular Monolith with Event-Driven Communication

```
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI Application                      │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Module:   │  │   Module:   │  │   Module:   │         │
│  │    Auth     │  │   AI Chat   │  │    Users    │         │
│  │             │  │             │  │             │         │
│  │ • Router    │  │ • Router    │  │ • Router    │         │
│  │ • Service   │  │ • Service   │  │ • Service   │         │
│  │ • Models    │  │ • Models    │  │ • Models    │         │
│  │ • Schemas   │  │ • Schemas   │  │ • Schemas   │         │
│  │             │  │ • WebSocket │  │             │         │
│  │             │  │ • Adapters  │  │             │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
│         │                 │                 │                │
│         └─────────────────┴─────────────────┘                │
│                           │                                   │
│  ┌────────────────────────┴─────────────────────────────┐   │
│  │                 Core Infrastructure                   │   │
│  │                                                        │   │
│  │  • Database (SQLAlchemy async)                        │   │
│  │  • Event Bus (Redis pub/sub)                          │   │
│  │  • Config (Pydantic Settings)                         │   │
│  │  • Security (JWT, permissions)                        │   │
│  │  • Dependencies (FastAPI DI)                          │   │
│  │  • Middleware (CORS, logging, errors)                 │   │
│  └────────────────────────────────────────────────────────┘   │
│                           │                                   │
└───────────────────────────┼───────────────────────────────────┘
                            │
              ┌─────────────┴─────────────┐
              │                           │
         PostgreSQL                    Redis
       (Primary DB)              (Cache & Events)
```

---

## Project Structure

```
ai_lab_constructor_core/
├── core/                          # Core infrastructure
│   ├── __init__.py
│   ├── app.py                    # FastAPI app factory
│   ├── config.py                 # Pydantic Settings
│   ├── database.py               # SQLAlchemy setup (async)
│   ├── redis.py                  # Redis client setup
│   ├── events.py                 # Event bus implementation
│   ├── dependencies.py           # Common FastAPI dependencies
│   ├── security.py               # Auth helpers (JWT, hashing)
│   ├── exceptions.py             # Custom exceptions
│   └── middleware.py             # Request/Response middleware
│
├── modules/                       # Business modules
│   ├── __init__.py
│   │
│   ├── auth/                     # Authentication module
│   │   ├── __init__.py
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── schemas.py           # Pydantic schemas (request/response)
│   │   ├── router.py            # API endpoints
│   │   ├── service.py           # Business logic
│   │   ├── dependencies.py      # Module-specific dependencies
│   │   └── exceptions.py        # Module-specific exceptions
│   │
│   ├── ai_chat/                  # AI chat module
│   │   ├── __init__.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── router.py
│   │   ├── websocket.py         # WebSocket handler
│   │   ├── service.py
│   │   ├── dependencies.py
│   │   └── adapters/            # AI provider adapters
│   │       ├── __init__.py
│   │       ├── base.py          # Protocol/Interface
│   │       ├── openai.py        # OpenAI implementation
│   │       └── anthropic.py     # Anthropic implementation
│   │
│   └── users/                    # User management module
│       ├── __init__.py
│       ├── models.py
│       ├── schemas.py
│       ├── router.py
│       ├── service.py
│       └── dependencies.py
│
├── shared/                        # Shared utilities
│   ├── __init__.py
│   ├── pagination.py             # Pagination helpers
│   ├── filters.py                # Query filters
│   └── utils.py                  # Common utilities
│
├── alembic/                       # Database migrations
│   ├── versions/
│   ├── env.py                    # Alembic environment
│   └── script.py.mako
│
├── tests/                         # Test suite
│   ├── __init__.py
│   ├── conftest.py               # Pytest fixtures
│   ├── unit/                     # Unit tests
│   │   ├── test_auth.py
│   │   └── test_ai_chat.py
│   └── integration/              # Integration tests
│       ├── test_auth_api.py
│       └── test_ai_chat_api.py
│
├── .env.example                   # Environment variables template
├── .gitignore
├── .pre-commit-config.yaml        # Pre-commit hooks
├── alembic.ini                    # Alembic configuration
├── docker-compose.yml             # Docker services (dev)
├── Dockerfile                     # Application container
├── Makefile                       # Common commands
├── pyproject.toml                 # Poetry dependencies & tools config
├── pytest.ini                     # Pytest configuration
├── main.py                        # Application entry point
└── README.md
```

---

## Core Components

### 1. Application Factory (`core/app.py`)

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.config import settings
from core.database import engine
from core.middleware import LoggingMiddleware

def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        debug=settings.DEBUG,
        docs_url="/docs" if settings.DEBUG else None,
    )

    # Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(LoggingMiddleware)

    # Startup/Shutdown events
    @app.on_event("startup")
    async def startup():
        await initialize_services()

    @app.on_event("shutdown")
    async def shutdown():
        await engine.dispose()

    # Register module routers
    register_routers(app)

    return app

def register_routers(app: FastAPI):
    """Register all module routers."""
    from modules.auth.router import router as auth_router
    from modules.ai_chat.router import router as ai_router
    from modules.users.router import router as users_router

    app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
    app.include_router(ai_router, prefix="/api/v1/ai", tags=["ai"])
    app.include_router(users_router, prefix="/api/v1/users", tags=["users"])
```

### 2. Database Setup (`core/database.py`)

```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from core.config import settings

# Modern SQLAlchemy 2.x declarative base
class Base(DeclarativeBase):
    pass

# Async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# FastAPI dependency
async def get_db() -> AsyncSession:
    """Database session dependency."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

### 3. Configuration (`core/config.py`)

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Application
    APP_NAME: str = "AI Lab Constructor"
    APP_ENV: str = Field(default="development", pattern="^(development|staging|production)$")
    DEBUG: bool = Field(default=False)

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = Field(..., description="PostgreSQL async connection string")

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    SECRET_KEY: str = Field(..., min_length=32)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # AI Providers
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"
    )

    @property
    def database_url_sync(self) -> str:
        """Sync database URL for Alembic migrations."""
        return self.DATABASE_URL.replace("+asyncpg", "")

# Singleton instance
settings = Settings()
```

### 4. Event Bus (`core/events.py`)

```python
import json
from typing import Callable, Any
from redis.asyncio import Redis
from loguru import logger

class EventBus:
    """Async event bus using Redis pub/sub."""

    def __init__(self, redis: Redis):
        self._redis = redis
        self._handlers: dict[str, list[Callable]] = {}

    def on(self, event: str, handler: Callable):
        """Subscribe to an event."""
        self._handlers.setdefault(event, []).append(handler)
        logger.info(f"Registered handler for event: {event}")

    async def emit(self, event: str, data: dict[str, Any]):
        """Publish an event."""
        # Publish to Redis
        await self._redis.publish(event, json.dumps(data))

        # Execute in-process handlers
        for handler in self._handlers.get(event, []):
            try:
                await handler(data)
            except Exception as e:
                logger.error(f"Error in event handler for {event}: {e}")

    async def listen(self, *events: str):
        """Listen to events from Redis."""
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(*events)

        async for message in pubsub.listen():
            if message["type"] == "message":
                event = message["channel"].decode()
                data = json.loads(message["data"])

                for handler in self._handlers.get(event, []):
                    try:
                        await handler(data)
                    except Exception as e:
                        logger.error(f"Error in event handler for {event}: {e}")
```

### 5. Security (`core/security.py`)

```python
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash."""
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")

def decode_token(token: str) -> dict:
    """Decode and verify a JWT token."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
```

---

## Module Structure Pattern

Each module follows a consistent structure:

### Example: Auth Module (`modules/auth/`)

**models.py** - Database models
```python
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from core.database import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
```

**schemas.py** - Request/Response schemas
```python
from pydantic import BaseModel, EmailStr, Field

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    is_active: bool

    model_config = {"from_attributes": True}

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
```

**service.py** - Business logic
```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from core.security import hash_password, verify_password, create_access_token
from .models import User
from .schemas import UserCreate, UserLogin
from .exceptions import UserAlreadyExistsError, InvalidCredentialsError

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, data: UserCreate) -> User:
        # Check if user exists
        result = await self.db.execute(select(User).where(User.email == data.email))
        if result.scalar_one_or_none():
            raise UserAlreadyExistsError()

        # Create user
        user = User(
            email=data.email,
            hashed_password=hash_password(data.password)
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def login(self, data: UserLogin) -> str:
        # Get user
        result = await self.db.execute(select(User).where(User.email == data.email))
        user = result.scalar_one_or_none()

        if not user or not verify_password(data.password, user.hashed_password):
            raise InvalidCredentialsError()

        # Create token
        return create_access_token({"sub": str(user.id)})
```

**router.py** - API endpoints
```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from core.database import get_db
from .schemas import UserCreate, UserLogin, UserResponse, TokenResponse
from .service import AuthService

router = APIRouter()

def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(db)

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: UserCreate,
    service: AuthService = Depends(get_auth_service)
):
    """Register a new user."""
    user = await service.register(data)
    return user

@router.post("/login", response_model=TokenResponse)
async def login(
    data: UserLogin,
    service: AuthService = Depends(get_auth_service)
):
    """Login and get access token."""
    token = await service.login(data)
    return TokenResponse(access_token=token)
```

---

## Database Migrations with Alembic

### Setup (`alembic/env.py`)

```python
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from alembic import context
from core.config import settings
from core.database import Base

# Import all models for auto-detection
from modules.auth.models import User
from modules.ai_chat.models import Chat, Message
from modules.users.models import UserProfile

# Alembic Config object
config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url_sync)

# Setup logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Target metadata for autogenerate
target_metadata = Base.metadata

def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()
```

### Common Commands

```bash
# Create a new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Show current version
alembic current

# Show migration history
alembic history
```

---

## Testing Strategy

### Unit Tests (`tests/unit/`)

```python
import pytest
from modules.auth.service import AuthService
from modules.auth.schemas import UserCreate

@pytest.mark.asyncio
async def test_register_user(db_session):
    service = AuthService(db_session)
    data = UserCreate(email="test@example.com", password="password123")

    user = await service.register(data)

    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.hashed_password != "password123"
```

### Integration Tests (`tests/integration/`)

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_register_endpoint(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/auth/register",
        json={"email": "test@example.com", "password": "password123"}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert "id" in data
```

### Fixtures (`tests/conftest.py`)

```python
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from core.app import create_app
from core.database import Base, get_db

@pytest.fixture
async def db_session():
    """Create a test database session."""
    engine = create_async_engine("postgresql+asyncpg://test:test@localhost/test_db")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with async_session() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
async def async_client(db_session):
    """Create an async test client."""
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
```

---

## WebSocket Support for AI Streaming

### Example (`modules/ai_chat/websocket.py`)

```python
from fastapi import WebSocket, WebSocketDisconnect, Depends
from loguru import logger
from .service import AIChatService
from .dependencies import get_ai_service

async def websocket_endpoint(
    websocket: WebSocket,
    chat_id: int,
    service: AIChatService = Depends(get_ai_service)
):
    """WebSocket endpoint for real-time AI chat."""
    await websocket.accept()

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            message = data.get("message")

            # Stream AI response
            async for chunk in service.stream_response(chat_id, message):
                await websocket.send_json({
                    "type": "chunk",
                    "data": chunk
                })

            # Send completion signal
            await websocket.send_json({"type": "done"})

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for chat {chat_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close(code=1011, reason=str(e))

# Register in router
from fastapi import APIRouter
router = APIRouter()
router.add_api_websocket_route("/ws/chat/{chat_id}", websocket_endpoint)
```

---

## Deployment

### Docker Compose (Development)

```yaml
version: '3.9'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: ai_lab
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  app:
    build: .
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://postgres:postgres@postgres:5432/ai_lab
      REDIS_URL: redis://redis:6379/0
    volumes:
      - .:/app
    depends_on:
      - postgres
      - redis

volumes:
  postgres_data:
```

### Production Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install Poetry
RUN pip install poetry

# Copy dependency files
COPY pyproject.toml poetry.lock ./

# Install dependencies
RUN poetry config virtualenvs.create false \
    && poetry install --no-dev --no-interaction --no-ansi

# Copy application
COPY . .

# Run with Gunicorn
CMD ["gunicorn", "main:app", "-k", "uvicorn.workers.UvicornWorker", "-w", "4", "-b", "0.0.0.0:8000"]
```

---

## Scaling Strategy

### Phase 1: Modular Monolith (Months 1-6)
- Single codebase, single deployment
- Shared PostgreSQL database
- Redis for caching and events
- Horizontal scaling with load balancer

### Phase 2: Vertical Scaling (Months 6-12)
- Add read replicas for PostgreSQL
- Redis cluster for high availability
- CDN for static assets
- Background workers for heavy tasks (Celery/ARQ)

### Phase 3: Microservices (If Needed)
- Extract modules into separate services
- API Gateway (Kong/Traefik)
- Service mesh for communication
- Separate databases per service
- Message broker (RabbitMQ/Kafka)

---

## Best Practices

1. **Always use async/await** for I/O operations
2. **Type hints everywhere** - enables mypy static checking
3. **Pydantic for validation** - both settings and API schemas
4. **Services for business logic** - keep routers thin
5. **Dependency injection** - use FastAPI's `Depends()`
6. **Events for loose coupling** - modules communicate via events
7. **Migration per change** - small, incremental database migrations
8. **Tests for everything** - aim for >80% coverage
9. **Logging, not printing** - use structured logging (loguru)
10. **Environment-based config** - never hardcode secrets

---

## Common Commands

```bash
# Setup project
make setup

# Run development server
make dev

# Run tests
make test

# Format code
make format

# Lint code
make lint

# Create migration
make migration msg="description"

# Apply migrations
make migrate

# Build Docker image
make docker-build

# Run with Docker Compose
make docker-up
```

---

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Pydantic V2 Documentation](https://docs.pydantic.dev/latest/)
- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- [The Twelve-Factor App](https://12factor.net/)

---

**End of Stack & Architecture Documentation**
