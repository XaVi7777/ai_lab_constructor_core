# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Lab Constructor Core is a production-ready Python framework for managing multiple AI SDK adapters with dynamic module loading, event-driven architecture, and RESTful API. Built using hexagonal architecture for clean separation of concerns.

## Development Commands

### Setup & Installation

```bash
# Initial setup (installs dependencies, starts services, runs migrations)
make setup

# Install dependencies only
poetry install

# Install dev dependencies and pre-commit hooks
make dev-install
```

### Running the Application

```bash
# Run locally
make run
# or: poetry run python main.py

# Run with Docker
make docker-up
make docker-logs
make docker-down
```

### Testing

```bash
# Run all tests with coverage
make test

# Run tests without coverage (faster)
make test-fast

# Run specific test file
poetry run pytest tests/unit/test_settings.py -v

# Run integration tests only
poetry run pytest tests/integration -v
```

### Code Quality

```bash
# Format code (black + ruff)
make format

# Run linters and type checkers
make lint

# Run pre-commit hooks on all files
poetry run pre-commit run --all-files
```

### Database Migrations

```bash
# Apply migrations
make migrate

# Create new migration (interactive)
make migration

# Create migration with message
poetry run alembic revision --autogenerate -m "description"

# Rollback one migration
poetry run alembic downgrade -1
```

## Architecture

### Hexagonal (Ports & Adapters) Architecture

The codebase strictly follows hexagonal architecture with four distinct layers:

**Domain Layer** (`domain/`)
- Pure business logic with NO external dependencies
- Contains entities, value objects, and service protocols
- NEVER import from infrastructure or interfaces layers
- Key files:
  - `domain/entities/conversation.py` - Conversation & Message entities
  - `domain/entities/module.py` - Module entity with lifecycle
  - `domain/value_objects/ai_request.py` - AIRequest & AIResponse
  - `domain/services/ai_service.py` - AI service protocol

**Application Layer** (`application/`)
- Orchestrates use cases and business workflows
- Can import from domain layer only
- Coordinates between domain and infrastructure through dependency injection
- Key files:
  - `chat_orchestrator.py` - Manages conversation lifecycle and message handling
  - `module_manager.py` - Handles module loading, activation, health checks
  - `ai_router.py` - Routes AI requests to appropriate SDK adapters

**Infrastructure Layer** (`infrastructure/`)
- Implements external service integrations
- Contains framework-specific code (FastAPI, SQLAlchemy, Redis)
- NEVER imported by domain layer
- Key directories:
  - `storage/` - Database (PostgreSQL) and cache (Redis) implementations
  - `sdk_adapters/` - AI SDK adapter implementations (OpenAI, Anthropic, etc.)
  - `event_bus/` - Event infrastructure for async messaging

**Interface Layer** (`interfaces/`)
- External entry points (API, CLI, bots)
- Converts external formats to domain models
- Calls application layer use cases
- Key files:
  - `rest/fastapi_app.py` - FastAPI REST API with health checks, chat endpoints, module management

### Core System Components

**Registry & Module System** (`core/`)
- `registry.py` - Singleton SDK registry managing all AI adapters
- `loader.py` - Dynamic module loader supporting Git repositories and local directories
- `events.py` - Event bus for async inter-component communication
- `settings.py` - Pydantic-based settings with environment variable support

### Dynamic Module Loading

Modules are loaded from Git repositories or local directories using configuration:

```yaml
# modules/modules.yaml
modules:
  - name: openai
    version: "1.0.0"
    entrypoint: "sdk:OpenAIAdapter"  # format: "file:ClassName"
    repository: "https://github.com/org/sdk-openai.git"
    capabilities: ["text_generation", "chat", "embeddings"]
    enabled: true
```

The `ModuleLoader` (core/loader.py):
1. Clones Git repository if repository URL provided
2. Installs Python dependencies
3. Dynamically imports adapter class using importlib
4. Registers adapter in `SDKRegistry`

### SDK Adapter Pattern

All SDK adapters must implement the `SDKAdapter` protocol (core/registry.py):

```python
class SDKAdapter(Protocol):
    name: str
    version: str
    capabilities: List[str]

    async def initialize(self) -> None
    async def shutdown(self) -> None
    async def health_check(self) -> bool
```

See `infrastructure/sdk_adapters/openai_adapter.py` for reference implementation.

### Event-Driven Communication

Components communicate through the EventBus using Redis Streams:
- Events are published asynchronously
- Supports pub/sub pattern for loose coupling
- Used for module lifecycle events, health status changes

## Configuration

### Environment Variables

Configuration uses Pydantic Settings with `.env` file support. Key settings in `core/settings.py`:

- **Application**: `APP_ENV`, `APP_DEBUG`, `APP_LOG_LEVEL`, `APP_PORT`
- **Database**: `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`
- **Redis**: `REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD`, `REDIS_DB`
- **AI SDKs**: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`
- **Modules**: `MODULE_STORAGE_PATH`, `MODULE_AUTO_LOAD`

Access settings via singleton:
```python
from core.settings import get_settings
settings = get_settings()
db_url = settings.database_url
```

### Environment Files

- `config/dev.env` - Development environment
- `config/staging.env` - Staging environment
- `config/prod.env` - Production environment

Copy to `.env` and customize for your environment.

## Key Design Patterns

1. **Singleton Pattern** - SDK Registry (`core/registry.py`)
2. **Factory Pattern** - Module Loader creates SDK adapters dynamically
3. **Adapter Pattern** - SDK adapters implement common protocol
4. **Repository Pattern** - Database access through repositories
5. **Dependency Injection** - Dependencies injected via constructors
6. **Observer Pattern** - Event bus for component communication

## Async/Await Conventions

- All I/O operations are async (database, cache, external APIs)
- Use `await` for all async functions
- SQLAlchemy uses async sessions (`AsyncSession`)
- Database engine: `postgresql+asyncpg://` (async driver)
- Redis uses async client (`aioredis`)

## Testing Conventions

- `tests/unit/` - Unit tests for isolated components
- `tests/integration/` - Integration tests for API endpoints
- `tests/conftest.py` - Shared fixtures (async_client, etc.)
- Use `@pytest.mark.asyncio` for async tests
- Test configuration in `pyproject.toml` with `asyncio_mode = "auto"`

## Database & Migrations

- SQLAlchemy 2.0+ with async support
- Alembic for migrations
- Models in `infrastructure/storage/models.py`
- Async operations: Use `postgresql+asyncpg://` connection string
- Sync operations (Alembic): Use `postgresql://` connection string (property: `settings.database_url_sync`)

## Logging

Uses `loguru` for structured logging:
- Log files: `logs/ai_lab_YYYY-MM-DD.log` (daily rotation)
- Import: `from loguru import logger`
- Levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
- Set level via `APP_LOG_LEVEL` environment variable

## Adding New Features

### New SDK Adapter

1. Create adapter in `infrastructure/sdk_adapters/your_sdk_adapter.py`
2. Implement `SDKAdapter` protocol (initialize, shutdown, health_check, generate)
3. Add configuration to `modules/modules.yaml`
4. Register in `core/registry.py` or use dynamic loading

### New API Endpoint

1. Add Pydantic request/response models in `interfaces/rest/fastapi_app.py`
2. Create endpoint handler using FastAPI decorators
3. Access services via `app_state` (chat_orchestrator, module_manager, ai_router)
4. Handle errors with HTTPException
5. Add endpoint to appropriate tag for OpenAPI docs

### New Domain Entity

1. Create entity in `domain/entities/`
2. Pure Python class with business logic methods
3. NO external dependencies (no SQLAlchemy, no Redis)
4. Add corresponding repository interface if persistence needed
5. Implement repository in `infrastructure/storage/`

## Common Pitfalls

1. **Never import infrastructure in domain layer** - Breaks hexagonal architecture
2. **Always use async/await** - All I/O is async in this project
3. **Use dependency injection** - Avoid global state except singleton registry
4. **Don't forget type hints** - mypy strict mode is enabled
5. **Module entrypoint format** - Must be `"filename:ClassName"` (e.g., `"sdk:OpenAIAdapter"`)
6. **Database URL context** - Use `database_url` for async, `database_url_sync` for Alembic

## Production Deployment

Key considerations from README.md:
- Set `APP_ENV=production`
- Use strong `SECRET_KEY`
- Enable `API_KEY_ENABLED=true`
- Configure CORS origins appropriately
- Enable rate limiting
- Review all API keys and secrets
- Set up monitoring and health checks
- Configure PostgreSQL backups

## API Documentation

Once running, access interactive API docs:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
