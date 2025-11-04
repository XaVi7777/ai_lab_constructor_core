# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**AI Lab Constructor Core** - Modern Python FastAPI backend with **dynamic module loading** from Git repositories.

### Key Features
- 🔌 **Dynamic Module Loading** - Load modules from Git repositories or local paths
- 🚀 **FastAPI** - Async web framework with auto-generated API docs
- 🗄️ **PostgreSQL + SQLAlchemy 2.x** - Async ORM with type safety
- ⚡ **Redis** - Caching and pub/sub event bus
- 🔐 **JWT Authentication** - Secure token-based auth
- 📝 **Auto Migrations** - Alembic discovers models from all modules
- ✅ **Type-safe** - Full type hints with mypy
- 🧪 **Testing** - pytest with async support

## Core Architecture

### Dynamic Module Loading System

This is the most critical architectural pattern:

```
┌─────────────────────────────────────────┐
│        AI Lab Constructor Core          │
│                                         │
│  Dynamically loads modules from:        │
│  • Git repositories                     │
│  • Local paths                          │
│                                         │
│  ┌───────────┐  ┌───────────┐          │
│  │  Module:  │  │  Module:  │          │
│  │   Auth    │  │  AI Chat  │ ...      │
│  └───────────┘  └───────────┘          │
└─────────────────────────────────────────┘
         │                │
    PostgreSQL         Redis
```

#### How It Works

1. **Configuration** (`modules/modules.yaml`):
```yaml
modules:
  # Production - from Git
  - name: auth
    repository: "https://github.com/user/ai_lab_auth.git"
    branch: "main"
    version: "1.0.0"
    enabled: true

  # Development - local path
  - name: auth
    local_path: "../ai_lab_auth"
    version: "1.0.0"
    enabled: true
```

2. **Loading Flow**:
   - `core/loader.py` - `ModuleLoader` reads `modules.yaml`
   - For Git modules: clones to `modules/.loaded/` (git-ignored)
   - For local modules: uses path directly
   - Imports `router.py` from each module dynamically
   - Each module MUST export `router = APIRouter()`

3. **Registry** (`core/registry.py`):
   - `ModuleInfo` tracks name, version, router, enabled status
   - Access via `registry.get_all()`, `registry.get_enabled()`

4. **Router Registration** (`core/app.py`):
   - During startup lifespan, `load_modules()` loads all modules
   - `register_routers()` mounts each at `/api/v1/{module_name}/`
   - Routes automatically appear in OpenAPI docs

**Key Files:**
- `core/app.py` - FastAPI factory, lifespan management, router registration
- `core/loader.py` - Module loading logic (Git clone, import)
- `core/registry.py` - Module tracking and lookup
- `core/module_config.py` - YAML config parsing
- `modules/modules.yaml` - Module configuration (EDIT THIS to add modules)

### Module Structure

**Required:**
- `router.py` with `router = APIRouter()` export

**Optional:**
- `models.py` - SQLAlchemy models (auto-discovered by Alembic)
- `schemas.py` - Pydantic request/response schemas
- `service.py` - Business logic layer
- `dependencies.py` - FastAPI dependencies
- `requirements.txt` - Additional dependencies

**Example minimal module:**
```python
# router.py
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def root():
    return {"module": "example", "status": "working"}
```

**Example with database:**
```python
# router.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from core.database import get_db
except ImportError:
    async def get_db():
        yield None

router = APIRouter()

@router.get("/items")
async def get_items(db: AsyncSession = Depends(get_db)):
    return {"items": []}
```

**Example model:**
```python
# models.py
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

try:
    from core.database import Base
except ImportError:
    from sqlalchemy.orm import declarative_base
    Base = declarative_base()

class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
```

### Database Architecture

- **Shared PostgreSQL** - All modules use same database
- **Unified Migrations** - Alembic in core auto-discovers models from all modules
- **Async SQLAlchemy 2.x** - Use `AsyncSession` with `async/await`
- **Connection String**: Must use `postgresql+asyncpg://` driver

### Event Bus Pattern

Modules communicate via Redis pub/sub (`core/events.py`):

```python
from core.events import EventBus

# Create bus instance
bus = EventBus(redis)

# Subscribe to event
async def handle_user_created(data):
    print(f"User created: {data['user_id']}")

bus.on("user.created", handle_user_created)

# Emit event
await bus.emit("user.created", {"user_id": 123})
```

## Development Commands

### Initial Setup
```bash
# Option 1: Quick setup (recommended)
make setup              # Installs dependencies + copies .env

# Option 2: Manual setup
poetry install
cp config/dev.env .env  # Development config
# OR
cp .env.example .env    # Minimal template
```

### Running Services

```bash
# Start PostgreSQL + Redis (Docker)
make docker-up          # Start in background
make docker-logs        # View logs (Ctrl+C to exit)
make docker-down        # Stop all services
make docker-build       # Rebuild Docker images
make docker-restart     # Restart app container

# Development server
make dev                # Run with auto-reload
# Equivalent: poetry run uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Direct uvicorn (alternative)
poetry run uvicorn main:app --reload
```

**Access Points:**
- API Docs (Swagger): http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health Check: http://localhost:8000/health

### Database Migrations

```bash
# Create migration (interactive - prompts for message)
make migration

# Apply migrations
make migrate

# Manual commands
poetry run alembic revision --autogenerate -m "Add users table"
poetry run alembic upgrade head
poetry run alembic downgrade -1     # Rollback one
poetry run alembic history          # View history
poetry run alembic current          # Show current version
```

**Important:** Alembic automatically discovers models from all loaded modules. Just create models in your module's `models.py`, then run `make migration` in core.

### Testing

```bash
# Run all tests with coverage
make test               # Full coverage report

# Run tests without coverage (faster)
make test-fast

# Run specific test file
poetry run pytest tests/unit/test_config.py -v

# Run specific test function
poetry run pytest tests/unit/test_config.py::test_function_name -v

# Run with markers
poetry run pytest -m "not integration" -v

# Generate HTML coverage report
poetry run pytest --cov=core --cov=shared --cov-report=html
# Open htmlcov/index.html
```

### Code Quality

```bash
# Linting (ruff + mypy)
make lint

# Format code (auto-fix)
make format

# Pre-commit hooks (runs on git commit)
poetry run pre-commit install      # Setup once
poetry run pre-commit run --all-files   # Run manually
```

### Cleanup

```bash
make clean              # Remove __pycache__, .pyc, coverage files
```

## Working with Modules

### Creating a New Module (Local Development)

**Step 1: Create module directory**
```bash
mkdir ../my-module
cd ../my-module
```

**Step 2: Create router.py**
```bash
cat > router.py << 'EOF'
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def root():
    return {"module": "my-module", "status": "working"}

@router.get("/info")
async def info():
    return {
        "module": "my-module",
        "version": "1.0.0",
        "description": "My first module"
    }
EOF
```

**Step 3: Add to core's modules.yaml**
```bash
cd ../ai_lab_constructor_core
```

Edit `modules/modules.yaml`:
```yaml
modules:
  - name: my_module
    local_path: "../my-module"
    version: "1.0.0"
    enabled: true
```

**Step 4: Restart core**
```bash
make dev
```

**Step 5: Test**
- Swagger: http://localhost:8000/docs
- Endpoint: http://localhost:8000/api/v1/my_module/
- Info: http://localhost:8000/api/v1/my_module/info

### Publishing Module to Git

**Step 1: Initialize Git**
```bash
cd ../my-module
git init
git add .
git commit -m "Initial commit"
```

**Step 2: Push to GitHub**
```bash
git remote add origin https://github.com/YOUR-USERNAME/my-module.git
git push -u origin main
```

**Step 3: Update modules.yaml**
```yaml
modules:
  # Comment out or remove local version
  # - name: my_module
  #   local_path: "../my-module"
  #   version: "1.0.0"
  #   enabled: false

  # Add Git version
  - name: my_module
    repository: "https://github.com/YOUR-USERNAME/my-module.git"
    branch: "main"
    version: "1.0.0"
    enabled: true
```

**Step 4: Restart core**
```bash
make dev
```

Module will be cloned to `modules/.loaded/my_module/`

### Module with Database Models

**Create models.py:**
```python
from sqlalchemy import String, Integer, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

try:
    from core.database import Base
except ImportError:
    from sqlalchemy.orm import declarative_base
    Base = declarative_base()

class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

**Create migration in core:**
```bash
cd ai_lab_constructor_core
make migration  # Will auto-discover Article model
# Enter: "Add articles table"
make migrate    # Apply migration
```

**Use in router:**
```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

try:
    from core.database import get_db
except ImportError:
    async def get_db():
        yield None

from models import Article

router = APIRouter()

@router.get("/articles")
async def get_articles(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Article))
    articles = result.scalars().all()
    return {"articles": [{"id": a.id, "title": a.title} for a in articles]}
```

### Module with Pydantic Schemas

**Create schemas.py:**
```python
from pydantic import BaseModel, Field
from datetime import datetime

class ArticleCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    content: str

class ArticleResponse(BaseModel):
    id: int
    title: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
```

**Use in router:**
```python
from schemas import ArticleCreate, ArticleResponse

@router.post("/articles", response_model=ArticleResponse)
async def create_article(
    data: ArticleCreate,
    db: AsyncSession = Depends(get_db)
):
    article = Article(**data.model_dump())
    db.add(article)
    await db.commit()
    await db.refresh(article)
    return article
```

### Module with Service Layer

**Create service.py:**
```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import Article
from schemas import ArticleCreate

class ArticleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self) -> list[Article]:
        result = await self.db.execute(select(Article))
        return list(result.scalars().all())

    async def create(self, data: ArticleCreate) -> Article:
        article = Article(**data.model_dump())
        self.db.add(article)
        await self.db.commit()
        await self.db.refresh(article)
        return article
```

**Use in router:**
```python
from service import ArticleService

def get_article_service(db: AsyncSession = Depends(get_db)) -> ArticleService:
    return ArticleService(db)

@router.get("/articles")
async def get_articles(service: ArticleService = Depends(get_article_service)):
    articles = await service.get_all()
    return {"articles": articles}
```

## Environment Configuration

### Development (`config/dev.env`)

```bash
APP_NAME=AI Lab Constructor (Dev)
APP_ENV=development
DEBUG=true

HOST=0.0.0.0
PORT=8000

# Docker Compose services
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/ai_lab_dev
REDIS_URL=redis://redis:6379/0

# Dev keys - NOT FOR PRODUCTION
SECRET_KEY=dev-secret-key-1234567890-not-for-production-use-32-chars
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=30

# Allow all origins in dev
CORS_ORIGINS=["*"]
```

### Production (`config/prod.env`)

**CRITICAL CHANGES for Production:**

1. **Generate new SECRET_KEY:**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

2. **Set DEBUG=false** (disables /docs and /redoc)

3. **Configure CORS_ORIGINS** with real domains:
```bash
CORS_ORIGINS=["https://yourdomain.com","https://www.yourdomain.com"]
```

4. **Use production database/redis:**
```bash
DATABASE_URL=postgresql+asyncpg://user:password@prod-host:5432/dbname
REDIS_URL=redis://prod-redis:6379/0
```

### Key Environment Variables

- `DATABASE_URL` - PostgreSQL (MUST use `postgresql+asyncpg://`)
- `REDIS_URL` - Redis connection string
- `SECRET_KEY` - JWT signing (min 32 chars, change in prod!)
- `DEBUG` - `true` enables /docs, `false` disables
- `CORS_ORIGINS` - JSON array string of allowed origins
- `HOST` - Bind address (0.0.0.0 for Docker)
- `PORT` - Port number (default 8000)
- `ACCESS_TOKEN_EXPIRE_MINUTES` - JWT expiration
- `REFRESH_TOKEN_EXPIRE_DAYS` - Refresh token expiration

## Project Structure

```
ai_lab_constructor_core/
├── core/                          # Core infrastructure (DON'T edit module code here)
│   ├── app.py                    # FastAPI factory + lifespan + router registration
│   ├── loader.py                 # Dynamic module loading (Git clone, import)
│   ├── registry.py               # Module registry (tracking loaded modules)
│   ├── module_config.py          # YAML config parsing
│   ├── config.py                 # Pydantic Settings
│   ├── database.py               # SQLAlchemy async setup
│   ├── redis.py                  # Redis async client
│   ├── events.py                 # Event bus (pub/sub)
│   ├── security.py               # JWT, password hashing
│   ├── dependencies.py           # FastAPI dependencies
│   ├── middleware.py             # Logging middleware
│   └── exceptions.py             # Custom exceptions
│
├── modules/
│   ├── modules.yaml              # ⭐ MODULE CONFIGURATION (EDIT THIS)
│   └── .loaded/                  # Git-ignored - dynamically loaded modules
│
├── alembic/                       # Database migrations
│   ├── env.py                    # Auto-discovers models from all modules
│   ├── versions/                 # Migration files
│   └── alembic.ini               # Alembic config (symlinked from root)
│
├── tests/
│   ├── conftest.py               # Pytest fixtures (db, client, etc.)
│   ├── unit/                     # Unit tests
│   └── integration/              # Integration tests
│
├── shared/                        # Shared utilities
│   └── utils.py
│
├── docs/
│   └── module_template/          # Reference for creating modules
│
├── config/
│   ├── dev.env                   # Development config
│   └── prod.env                  # Production template
│
├── main.py                        # ⭐ Entry point (creates FastAPI app)
├── pyproject.toml                 # Poetry deps + ruff + mypy + pytest config
├── Makefile                       # ⭐ Development commands
├── docker-compose.yml             # PostgreSQL + Redis + App
├── Dockerfile                     # Production container
├── pytest.ini                     # Pytest configuration
├── alembic.ini                    # Alembic configuration
├── .pre-commit-config.yaml        # Pre-commit hooks
├── .env.example                   # Environment template
└── .gitignore
```

## Technology Stack

### Core Technologies
- **Python 3.11+** - Modern Python with type hints
- **FastAPI 0.104+** - Async web framework
- **Uvicorn** - ASGI server (dev: --reload, prod: + Gunicorn workers)
- **SQLAlchemy 2.x** - Async ORM with declarative models
- **asyncpg** - Fast async PostgreSQL driver
- **Alembic** - Database migrations
- **Pydantic v2** - Data validation and settings
- **Redis 7+** - Caching and pub/sub
- **PostgreSQL 15+** - Primary database
- **Poetry** - Dependency management

### Dev Tools
- **pytest** - Testing framework
- **pytest-asyncio** - Async test support
- **pytest-cov** - Coverage reporting
- **ruff** - Fast linter and formatter
- **mypy** - Static type checking
- **pre-commit** - Git hooks
- **loguru** - Structured logging

### Auth & Security
- **python-jose** - JWT tokens
- **passlib[bcrypt]** - Password hashing

## API Documentation

When `DEBUG=true`:
- **Swagger UI**: http://localhost:8000/docs (interactive)
- **ReDoc**: http://localhost:8000/redoc (documentation)
- **Health Check**: http://localhost:8000/health (shows loaded modules)

Example health check response:
```json
{
  "status": "healthy",
  "app": "AI Lab Constructor (Dev)",
  "environment": "development",
  "modules": [
    {
      "name": "auth",
      "version": "1.0.0",
      "enabled": true
    }
  ]
}
```

## Troubleshooting

### Module Not Loading

**Symptoms:** Module doesn't appear in /docs or /health

**Check:**
1. `modules/modules.yaml` syntax (YAML is whitespace-sensitive)
2. Module has `router.py` with `router = APIRouter()` export
3. For Git: verify repository URL and branch exist
4. For local: verify path is correct (relative to core root)
5. Check `enabled: true` in config
6. View logs: `make docker-logs` or terminal output

**Common mistakes:**
```python
# ❌ Wrong - router not exported
def get_router():
    return APIRouter()

# ✅ Correct - router exported at module level
router = APIRouter()
```

### Database Connection Errors

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# View PostgreSQL logs
docker-compose logs postgres

# Check DATABASE_URL
cat .env | grep DATABASE_URL

# Restart services
docker-compose down
docker-compose up -d postgres
make migrate
```

**Common issues:**
- Wrong driver: Use `postgresql+asyncpg://` not `postgresql://`
- Wrong host: In Docker use `postgres` not `localhost`
- Wrong credentials: Check username/password
- Database not created: PostgreSQL auto-creates on first connection

### Redis Connection Errors

```bash
# Check Redis is running
docker-compose ps redis

# View Redis logs
docker-compose logs redis

# Test Redis connection
docker-compose exec redis redis-cli ping
# Should return: PONG

# Restart Redis
docker-compose restart redis
```

### Import Errors in Modules

**Problem:** Module can't import from core

**Solution:** Wrap imports in try-except:
```python
try:
    from core.database import get_db, Base
    from core.security import get_current_user
    from core.dependencies import require_permission
except ImportError:
    # Fallback for standalone development
    async def get_db():
        yield None
    async def get_current_user():
        return {"id": 1, "username": "dev"}
    def require_permission(perm):
        return lambda: None
```

### Migration Errors

```bash
# Check Alembic can see models
poetry run alembic history

# Reset to specific migration
poetry run alembic downgrade <revision>

# Generate fresh migration
poetry run alembic revision --autogenerate -m "description"

# Check what would be migrated (dry run)
poetry run alembic upgrade head --sql
```

### Poetry/Dependency Issues

```bash
# Clear lock and reinstall
rm poetry.lock
poetry install

# Update dependencies
poetry update

# Add new dependency
poetry add package-name

# Add dev dependency
poetry add --group dev package-name

# Show installed packages
poetry show

# Show dependency tree
poetry show --tree
```

### Docker Issues

```bash
# Clean Docker cache
docker-compose down -v          # Remove volumes
docker system prune -a          # Clean all

# Rebuild from scratch
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# Check Docker networks
docker network ls
docker network inspect ai_lab_constructor_core_default
```

## Code Quality Standards

### Type Hints
```python
# All functions should have type hints
from typing import Optional, List, Dict, Any

async def get_user(user_id: int) -> Optional[User]:
    ...

def process_data(data: List[Dict[str, Any]]) -> List[str]:
    ...
```

### Async Patterns
```python
# All database operations are async
from sqlalchemy.ext.asyncio import AsyncSession

async def get_items(db: AsyncSession) -> List[Item]:
    result = await db.execute(select(Item))
    return list(result.scalars().all())

# FastAPI route handlers should be async
@router.get("/items")
async def list_items(db: AsyncSession = Depends(get_db)):
    items = await get_items(db)
    return {"items": items}
```

### Error Handling
```python
from core.exceptions import AppException

# Raise custom exceptions
if not user:
    raise AppException("User not found", status_code=404)

# Or use FastAPI HTTPException
from fastapi import HTTPException

if not authorized:
    raise HTTPException(status_code=403, detail="Forbidden")
```

### Logging
```python
from loguru import logger

# Log levels
logger.debug("Debug message")
logger.info("Info message")
logger.success("Success message")
logger.warning("Warning message")
logger.error("Error message")
logger.exception("Exception with traceback")

# Structured logging
logger.info("User action", user_id=123, action="login")
```

### SQLAlchemy 2.x Patterns
```python
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer, ForeignKey
from datetime import datetime

class User(Base):
    __tablename__ = "users"

    # Type hints with Mapped
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)

    # Optional field
    name: Mapped[Optional[str]] = mapped_column(String(255))

    # With default
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Foreign key
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
```

## Testing Patterns

### Unit Tests
```python
# tests/unit/test_service.py
import pytest
from your_module.service import UserService

@pytest.mark.asyncio
async def test_create_user(db_session):
    service = UserService(db_session)
    user = await service.create({"email": "test@example.com"})
    assert user.email == "test@example.com"
```

### Integration Tests
```python
# tests/integration/test_api.py
import pytest

@pytest.mark.asyncio
async def test_get_users_endpoint(client):
    response = await client.get("/api/v1/users/")
    assert response.status_code == 200
    assert "users" in response.json()
```

### Testing with Fixtures
```python
# tests/conftest.py provides:
# - db_session: AsyncSession
# - client: AsyncClient
# - app: FastAPI

@pytest.mark.asyncio
async def test_with_fixtures(db_session, client):
    # Use db_session for database operations
    # Use client for HTTP requests
    pass
```

## Deployment

### Docker Production

```bash
# Build production image
make prod-build
# Creates: ai-lab-constructor-core:latest

# Run production container
docker run -d \
  --name ai-lab-core \
  --env-file config/prod.env \
  -p 8000:8000 \
  ai-lab-constructor-core:latest

# Check logs
docker logs -f ai-lab-core
```

### Docker Compose Production

```yaml
# docker-compose.prod.yml
version: '3.9'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine

  app:
    image: ai-lab-constructor-core:latest
    env_file: config/prod.env
    depends_on:
      - postgres
      - redis
    ports:
      - "8000:8000"

volumes:
  postgres_data:
```

### Production Checklist

Before deploying:
- [ ] Change `SECRET_KEY` to secure random string (32+ chars)
- [ ] Set `DEBUG=false`
- [ ] Configure proper `CORS_ORIGINS`
- [ ] Use production `DATABASE_URL` and `REDIS_URL`
- [ ] Use strong database passwords
- [ ] Enable HTTPS/TLS
- [ ] Set up database backups
- [ ] Configure monitoring and logging
- [ ] Review all environment variables
- [ ] Test all module endpoints
- [ ] Run security scan on dependencies

### Scaling Strategy

**Start:** Modular monolith (current architecture)

**When to scale:**
- Single module becomes bottleneck
- Team wants independent deployment
- Different modules need different resources

**How to extract module:**
1. Create separate FastAPI app for module
2. Use same database (or create separate)
3. Communicate via HTTP or event bus
4. Deploy module independently
5. Update core to proxy or remove module

This architecture is designed for easy extraction - each module is already loosely coupled.

## Quick Reference

### Most Common Commands
```bash
make dev                # Start dev server
make docker-up          # Start PostgreSQL + Redis
make migrate            # Apply migrations
make migration          # Create migration
make test               # Run tests
make format             # Format code
make lint               # Check code quality
```

### Module Development Workflow
```bash
# 1. Create module locally
mkdir ../my-module && cd ../my-module
cat > router.py << 'EOF'
from fastapi import APIRouter
router = APIRouter()
@router.get("/")
async def root():
    return {"status": "ok"}
EOF

# 2. Add to modules.yaml
cd ../ai_lab_constructor_core
# Edit modules/modules.yaml -> add local_path entry

# 3. Test
make dev
curl http://localhost:8000/api/v1/my_module/

# 4. Publish to Git (when ready)
cd ../my-module
git init && git add . && git commit -m "Initial"
git remote add origin https://github.com/user/my-module.git
git push -u origin main

# 5. Update modules.yaml to use repository instead of local_path
```

### Database Migration Workflow
```bash
# After adding/modifying models
make migration          # Create migration (prompts for message)
make migrate            # Apply migration
poetry run alembic history   # Verify migration was created
```

### Debugging Tips
```bash
# Check loaded modules
curl http://localhost:8000/health | python -m json.tool

# View API docs
open http://localhost:8000/docs

# Check database connection
docker-compose exec postgres psql -U postgres -d ai_lab_dev -c "\dt"

# Check Redis connection
docker-compose exec redis redis-cli ping

# View application logs
docker-compose logs -f app

# Run specific test with verbose output
poetry run pytest tests/unit/test_config.py -vv -s
```
