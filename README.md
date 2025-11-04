# AI Lab Constructor Core

Modern, scalable Python backend with **dynamic module loading** from Git repositories.

## Features

- 🚀 **FastAPI** - Modern, async web framework
- 🔌 **Dynamic Module Loading** - Load modules from Git repositories or local paths
- 🗄️ **PostgreSQL + SQLAlchemy** - Async ORM with type safety
- ⚡ **Redis** - Caching and pub/sub event bus
- 🔐 **JWT Authentication** - Secure token-based auth
- 🐳 **Docker** - Ready for containerization
- 📝 **Auto-generated API Docs** - OpenAPI/Swagger
- ✅ **Type-safe** - Full type hints with mypy
- 🧪 **Testing** - pytest with async support

## Architecture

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

## Quick Start

### Prerequisites

- Python 3.11+
- Poetry
- Docker & Docker Compose (optional)
- Git

### 1. Clone and Setup

```bash
git clone <your-repo-url>
cd ai_lab_constructor_core

# Copy environment file
cp .env.example .env

# Edit .env with your settings
# Important: Change SECRET_KEY in production!
```

### 2. Install Dependencies

```bash
# Install with Poetry
make install

# Or manually
poetry install
```

### 3. Start Services (Docker)

```bash
# Start PostgreSQL and Redis
make docker-up

# Check logs
make docker-logs
```

### 4. Run Migrations

```bash
make migrate
```

### 5. Start Application

```bash
# Development mode (with auto-reload)
make dev

# Or
poetry run uvicorn main:app --reload
```

Visit:
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

## Module System

### How It Works

Modules are loaded dynamically from Git repositories or local paths based on `modules/modules.yaml` configuration:

```yaml
modules:
  - name: auth
    repository: "https://github.com/your-org/ai-lab-auth.git"
    branch: "main"
    version: "1.0.0"
    enabled: true

  - name: ai_chat
    local_path: "../ai-lab-ai-chat"  # Local development
    version: "1.0.0"
    enabled: true
```

### Creating a Module

See [Module Template Documentation](docs/module_template/README.md) for detailed guide.

**Minimal module structure:**

```
your-module/
├── router.py          # FastAPI router (required!)
├── models.py          # SQLAlchemy models (optional)
├── schemas.py         # Pydantic schemas (optional)
└── service.py         # Business logic (optional)
```

**Example `router.py`:**

```python
from fastapi import APIRouter

router = APIRouter()  # Required!

@router.get("/")
async def hello():
    return {"message": "Hello from module!"}
```

### Loading Modules

1. Add module to `modules/modules.yaml`
2. Restart application
3. Module routes will be available at `/api/v1/{module_name}/`

## Development Commands

```bash
# Setup project (first time)
make setup

# Run development server
make dev

# Run tests
make test

# Format code
make format

# Lint code
make lint

# Create database migration
make migration

# Apply migrations
make migrate

# Docker commands
make docker-up       # Start services
make docker-down     # Stop services
make docker-logs     # View logs
make docker-build    # Rebuild images
```

## Project Structure

```
ai_lab_constructor_core/
├── core/                      # Core infrastructure
│   ├── app.py                # FastAPI app factory
│   ├── config.py             # Settings
│   ├── database.py           # Database setup
│   ├── loader.py             # Module loader
│   ├── registry.py           # Module registry
│   ├── events.py             # Event bus
│   ├── security.py           # Auth utilities
│   └── ...
├── modules/
│   ├── .loaded/              # Loaded modules (git-ignored)
│   └── modules.yaml          # Module configuration
├── shared/                    # Shared utilities
├── alembic/                   # Database migrations
├── tests/                     # Tests
├── docs/                      # Documentation
├── config/                    # Environment configs
│   ├── dev.env               # Development
│   └── prod.env              # Production
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── main.py
└── README.md
```

## Environment Configuration

### Development

Use `config/dev.env` for local development:

```bash
# Use dev configuration
cp config/dev.env .env
make docker-up
make dev
```

### Production

Use `config/prod.env` for production:

1. Copy prod.env: `cp config/prod.env .env`
2. **Change SECRET_KEY** to a secure random string (min 32 chars)
3. Update DATABASE_URL with production database
4. Update REDIS_URL with production Redis
5. Set DEBUG=false
6. Configure CORS_ORIGINS with your frontend URLs

```bash
# Generate secure secret key
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## API Documentation

When running in DEBUG mode, interactive API documentation is available:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Database Migrations

```bash
# Create new migration
make migration
# Enter migration message when prompted

# Or with direct command
poetry run alembic revision --autogenerate -m "Add users table"

# Apply migrations
make migrate

# Rollback one migration
poetry run alembic downgrade -1
```

## Testing

```bash
# Run all tests with coverage
make test

# Run specific test file
poetry run pytest tests/unit/test_config.py -v

# Run without coverage (faster)
make test-fast
```

## Module Development Workflow

### Scenario 1: Create New Module Repository

```bash
# 1. Create new repository
mkdir ai-lab-mymodule
cd ai-lab-mymodule
git init

# 2. Create router.py
cat > router.py << 'EOF'
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def root():
    return {"module": "mymodule", "status": "working"}
EOF

# 3. Commit and push
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/you/ai-lab-mymodule.git
git push -u origin main

# 4. Add to core's modules.yaml
# modules:
#   - name: mymodule
#     repository: "https://github.com/you/ai-lab-mymodule.git"
#     branch: "main"
#     version: "1.0.0"
#     enabled: true

# 5. Restart core application
```

### Scenario 2: Local Development

```bash
# 1. Clone module for development
cd ..
git clone https://github.com/you/ai-lab-mymodule.git

# 2. Update modules.yaml to use local path
# modules:
#   - name: mymodule
#     local_path: "../ai-lab-mymodule"
#     version: "1.0.0"
#     enabled: true

# 3. Make changes to module
cd ai-lab-mymodule
# Edit files...

# 4. Restart core to see changes
cd ../ai_lab_constructor_core
make dev
```

## Deployment

### Docker Production Build

```bash
# Build production image
docker build -t ai-lab-core:latest .

# Run with production config
docker run -d \
  --name ai-lab-core \
  --env-file config/prod.env \
  -p 8000:8000 \
  ai-lab-core:latest
```

### Docker Compose Production

```yaml
# docker-compose.prod.yml
version: '3.9'
services:
  app:
    image: ai-lab-core:latest
    env_file: config/prod.env
    depends_on:
      - postgres
      - redis
```

## Security Checklist

Before deploying to production:

- [ ] Change SECRET_KEY to secure random string
- [ ] Set DEBUG=false
- [ ] Configure proper CORS_ORIGINS
- [ ] Use strong database passwords
- [ ] Enable HTTPS/TLS
- [ ] Review all environment variables
- [ ] Set up database backups
- [ ] Enable logging and monitoring
- [ ] Review module access permissions

## Troubleshooting

### Modules Not Loading

1. Check `modules/modules.yaml` syntax
2. Verify Git repository URL is accessible
3. Check logs for error messages
4. Ensure `router` is exported in module's `router.py`

### Database Connection Errors

1. Verify DATABASE_URL in `.env`
2. Check PostgreSQL is running: `docker-compose ps`
3. Test connection: `psql $DATABASE_URL`

### Redis Connection Errors

1. Verify REDIS_URL in `.env`
2. Check Redis is running: `docker-compose ps redis`
3. Test connection: `redis-cli ping`

## Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature-name`
3. Make changes and add tests
4. Run tests: `make test`
5. Format code: `make format`
6. Commit changes: `git commit -am 'Add feature'`
7. Push branch: `git push origin feature-name`
8. Create Pull Request

## License

[Your License Here]

## Support

For issues and questions:
- GitHub Issues: [link]
- Documentation: [link]

---

**Built with ❤️ using FastAPI and modern Python**
