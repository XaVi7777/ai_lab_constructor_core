# Development Guide

This guide covers development workflows, best practices, and common tasks for contributing to the AI Lab Constructor Core.

## Development Environment Setup

### 1. Initial Setup

```bash
# Clone repository
git clone <repository-url>
cd ai_lab_constructor_core

# Install Poetry (if not installed)
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies
make dev-install
# or: poetry install

# Copy environment file
cp .env.example .env

# Edit .env with your API keys and settings
```

### 2. Start Infrastructure

```bash
# Start PostgreSQL and Redis
docker-compose up -d postgres redis

# Wait for services to be ready
sleep 5

# Run migrations
make migrate
```

### 3. Run Application

```bash
# Run application
make run
# or: poetry run python main.py

# Access at http://localhost:8000
```

## Project Structure Explanation

### Domain Layer (`/domain`)

**Purpose**: Business logic and entities, no external dependencies

- `entities/`: Core business objects (Conversation, Message, Module)
- `value_objects/`: Immutable objects (AIRequest, AIResponse)
- `services/`: Domain service protocols

**Rules**:
- No imports from infrastructure or interfaces
- Pure Python, no framework dependencies
- Business logic only

### Application Layer (`/application`)

**Purpose**: Use cases and orchestration

- `chat_orchestrator.py`: Manages chat conversations
- `module_manager.py`: Handles module lifecycle
- `ai_router.py`: Routes requests to appropriate SDK

**Rules**:
- Can import from domain
- Coordinates between domain and infrastructure
- No web framework code

### Infrastructure Layer (`/infrastructure`)

**Purpose**: External service implementations

- `storage/`: Database and Redis implementations
- `sdk_adapters/`: AI SDK integrations
- `event_bus/`: Event infrastructure

**Rules**:
- Implements domain interfaces
- Contains framework-specific code
- Never imported by domain

### Interface Layer (`/interfaces`)

**Purpose**: External interfaces (API, CLI, bots)

- `rest/`: FastAPI application
- `cli/`: Command-line interface
- `bots/`: Bot adapters

**Rules**:
- Entry points for external systems
- Converts external formats to domain models
- Calls application layer use cases

## Development Workflow

### 1. Create a New Feature

```bash
# Create feature branch
git checkout -b feature/your-feature-name

# Make changes...

# Run tests
make test

# Check code quality
make lint

# Format code
make format

# Commit changes
git add .
git commit -m "feat: add your feature"
```

### 2. Adding a New SDK Adapter

Create a new file in `/infrastructure/sdk_adapters/`:

```python
# infrastructure/sdk_adapters/your_sdk_adapter.py
from typing import List, AsyncIterator
from domain.value_objects.ai_request import AIRequest, AIResponse

class YourSDKAdapter:
    def __init__(
        self,
        name: str = "your_sdk",
        version: str = "1.0.0",
        capabilities: List[str] = None,
        api_key: str = "",
    ):
        self.name = name
        self.version = version
        self.capabilities = capabilities or ["text_generation"]
        self.api_key = api_key

    async def initialize(self) -> None:
        """Initialize SDK client"""
        pass

    async def shutdown(self) -> None:
        """Cleanup resources"""
        pass

    async def health_check(self) -> bool:
        """Check if SDK is accessible"""
        return True

    async def generate(self, request: AIRequest) -> AIResponse:
        """Generate AI response"""
        # Implementation here
        pass

    async def generate_stream(self, request: AIRequest) -> AsyncIterator[str]:
        """Stream AI response"""
        # Implementation here
        yield "chunk"

    async def validate_request(self, request: AIRequest) -> bool:
        """Validate request"""
        return True
```

### 3. Adding a New API Endpoint

In `/interfaces/rest/fastapi_app.py`:

```python
@app.post("/your-endpoint", tags=["YourTag"])
async def your_endpoint(request: YourRequestModel) -> YourResponseModel:
    """Your endpoint description."""
    if not app_state.your_service:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service not initialized",
        )

    try:
        result = await app_state.your_service.do_something(request)
        return YourResponseModel(**result)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
```

### 4. Adding Database Models

Create model in `/infrastructure/storage/models.py`:

```python
from sqlalchemy import Column, Integer, String, DateTime
from infrastructure.storage.database import Base

class YourModel(Base):
    __tablename__ = "your_table"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
```

Create migration:

```bash
make migration
# Enter description: "add your table"
```

Apply migration:

```bash
make migrate
```

## Testing

### Running Tests

```bash
# All tests
make test

# Only unit tests
poetry run pytest tests/unit -v

# Only integration tests
poetry run pytest tests/integration -v

# Specific test file
poetry run pytest tests/unit/test_settings.py -v

# With coverage
poetry run pytest --cov --cov-report=html
```

### Writing Tests

#### Unit Test Example

```python
# tests/unit/test_your_module.py
import pytest
from your_module import YourClass

class TestYourClass:
    """Test YourClass."""

    def test_something(self):
        """Test something."""
        obj = YourClass()
        result = obj.do_something()
        assert result == expected_value

    @pytest.mark.asyncio
    async def test_async_method(self):
        """Test async method."""
        obj = YourClass()
        result = await obj.async_method()
        assert result is not None
```

#### Integration Test Example

```python
# tests/integration/test_your_api.py
import pytest
from httpx import AsyncClient

@pytest.mark.integration
class TestYourAPI:
    """Test Your API endpoints."""

    async def test_endpoint(self, async_client: AsyncClient):
        """Test endpoint returns 200."""
        response = await async_client.post(
            "/your-endpoint",
            json={"key": "value"}
        )
        assert response.status_code == 200
        assert "expected_key" in response.json()
```

## Code Quality

### Pre-commit Hooks

```bash
# Install hooks
poetry run pre-commit install

# Run on all files
poetry run pre-commit run --all-files

# Run specific hook
poetry run pre-commit run black --all-files
```

### Manual Code Quality Checks

```bash
# Format code
make format
# or:
poetry run black .
poetry run ruff check . --fix

# Lint
make lint
# or:
poetry run ruff check .
poetry run mypy .

# Type checking
poetry run mypy domain/ application/ infrastructure/
```

## Database Management

### Migrations

```bash
# Create migration
make migration
# or:
poetry run alembic revision --autogenerate -m "your message"

# Apply migrations
make migrate
# or:
poetry run alembic upgrade head

# Rollback one migration
poetry run alembic downgrade -1

# Show current version
poetry run alembic current

# Show history
poetry run alembic history
```

## Docker Development

### Build and Run

```bash
# Build image
docker build -t ai-lab-core:dev .

# Run with docker-compose
docker-compose up -d

# View logs
docker-compose logs -f app

# Restart service
docker-compose restart app

# Rebuild and restart
docker-compose up -d --build
```

### Debugging in Docker

```bash
# Execute shell in container
docker-compose exec app bash

# View Python version
docker-compose exec app python --version

# Check environment
docker-compose exec app env

# Run Python REPL
docker-compose exec app python
```

## Logging

### Using Logger

```python
from loguru import logger

# Debug
logger.debug("Debug message")

# Info
logger.info("Info message")

# Warning
logger.warning("Warning message")

# Error
logger.error("Error message", exc_info=True)

# With context
logger.info(f"Processing user {user_id}")
```

### Log Files

- Location: `logs/ai_lab_YYYY-MM-DD.log`
- Rotation: Daily at midnight
- Retention: 30 days
- Compression: ZIP after rotation

## Environment Management

### Multiple Environments

```bash
# Development
cp config/dev.env .env

# Staging
cp config/staging.env .env

# Production
cp config/prod.env .env
```

### Environment Variables

```python
from core.settings import get_settings

settings = get_settings()

# Access settings
db_url = settings.database_url
redis_url = settings.redis_url
is_prod = settings.is_production
```

## Debugging

### Local Debugging

```python
# Add breakpoint
import pdb; pdb.set_trace()

# Or use built-in breakpoint()
breakpoint()
```

### VS Code Configuration

Create `.vscode/launch.json`:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: FastAPI",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": [
        "main:app",
        "--reload"
      ],
      "jinja": true,
      "justMyCode": true
    }
  ]
}
```

## Performance Optimization

### Database Queries

```python
# Use select for better performance
from sqlalchemy import select

async with db.session() as session:
    stmt = select(YourModel).where(YourModel.id == id)
    result = await session.execute(stmt)
    obj = result.scalar_one_or_none()
```

### Caching

```python
# Use Redis cache
cache = app_state.cache

# Set with TTL
await cache.set("key", value, ttl=300)

# Get
value = await cache.get("key")

# Delete
await cache.delete("key")
```

## Common Issues

### Poetry Installation Issues

```bash
# Clear cache
poetry cache clear pypi --all

# Reinstall
poetry install --no-cache
```

### Database Connection Issues

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Restart PostgreSQL
docker-compose restart postgres

# Check logs
docker-compose logs postgres
```

### Import Errors

```bash
# Ensure in Poetry shell
poetry shell

# Or use poetry run
poetry run python main.py
```

## Best Practices

### 1. Code Style

- Follow PEP 8
- Use type hints everywhere
- Write docstrings for public APIs
- Keep functions small and focused
- Use meaningful variable names

### 2. Error Handling

```python
# Good
try:
    result = await risky_operation()
except SpecificError as e:
    logger.error(f"Operation failed: {e}", exc_info=True)
    raise

# Avoid
try:
    result = await risky_operation()
except:  # Don't catch all exceptions
    pass  # Don't silently fail
```

### 3. Async/Await

```python
# Good - await all async calls
result = await async_function()

# Bad - forgetting await
result = async_function()  # Returns coroutine, not result
```

### 4. Dependency Injection

```python
# Good - inject dependencies
class Service:
    def __init__(self, repository: Repository):
        self.repository = repository

# Avoid - global state
class Service:
    def __init__(self):
        self.repository = global_repository
```

## Contributing Checklist

- [ ] Code follows project style guide
- [ ] All tests pass
- [ ] New tests added for new features
- [ ] Type hints added
- [ ] Docstrings added for public APIs
- [ ] No security vulnerabilities introduced
- [ ] Code formatted with black
- [ ] Linting passes (ruff)
- [ ] Type checking passes (mypy)
- [ ] Updated documentation if needed
- [ ] Commit messages follow convention

## Getting Help

- Read the documentation in `/docs`
- Check `README.md` for overview
- See `STACK_AND_ARCITECTURE.md` for architecture
- Open an issue on GitHub
- Check existing issues and PRs

---

Happy coding! 🚀
