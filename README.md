# AI Lab Constructor Core

Python Core Framework for AI SDK with modular hexagonal architecture. A production-ready platform for managing multiple AI SDK adapters with dynamic module loading, event-driven architecture, and RESTful API.

## Features

- **Hexagonal Architecture**: Clean separation of concerns with domain, application, infrastructure, and interface layers
- **Dynamic Module Loading**: Load AI SDK modules from Git repositories or local directories
- **Event-Driven**: Asynchronous event bus using Redis Streams for inter-service communication
- **Multiple AI SDKs**: Support for OpenAI, Anthropic, and custom AI providers
- **RESTful API**: FastAPI-based REST API with automatic OpenAPI documentation
- **Database Integration**: PostgreSQL with SQLAlchemy 2.0+ and async support
- **Caching**: Redis-based caching for fast data access
- **Production Ready**: Docker support, migrations, logging, health checks, and monitoring
- **Type Safe**: Comprehensive type hints throughout the codebase
- **Well Tested**: Pytest-based test suite with async support

## Architecture

```
┌──────────────────────┐
│   Web / CLI / Bot UI │
└──────────┬───────────┘
           │
    HTTP/WebSocket
           │
┌──────────┴──────────────┐
│     Core API Layer       │
│  (FastAPI + DI)          │
└──────────┬──────────────┘
           │
  ┌────────┴────────┐
  │                 │
┌─▼────────┐  ┌────▼─────┐
│  Module  │  │  Event   │
│ Manager  │  │   Bus    │
└─┬────────┘  └────┬─────┘
  │                │
┌─▼────────────────▼──┐
│  AI SDK Adapters    │
│ (OpenAI, Anthropic) │
└─────────────────────┘
```

## Project Structure

```
ai_lab_constructor_core/
├── domain/                 # Domain entities and business logic
│   ├── entities/          # Business entities (Conversation, Message, Module)
│   ├── services/          # Domain services (AI Service protocol)
│   └── value_objects/     # Value objects (AIRequest, AIResponse)
│
├── application/           # Use cases and orchestrators
│   ├── chat_orchestrator.py    # Chat conversation management
│   ├── module_manager.py       # Module lifecycle management
│   └── ai_router.py            # Smart AI request routing
│
├── infrastructure/        # External service implementations
│   ├── storage/          # Database and cache implementations
│   ├── sdk_adapters/     # AI SDK adapter implementations
│   └── event_bus/        # Event bus implementation
│
├── interfaces/           # External interfaces
│   ├── rest/            # FastAPI REST API
│   ├── cli/             # Command-line interface
│   └── bots/            # Bot adapters (Telegram, Discord)
│
├── core/                # Core system components
│   ├── settings.py      # Configuration management
│   ├── registry.py      # SDK registry
│   ├── loader.py        # Dynamic module loader
│   └── events.py        # Event bus
│
├── modules/             # Dynamically loaded AI SDK modules
├── config/              # Environment configurations
├── alembic/             # Database migrations
├── tests/               # Test suite
└── main.py              # Application entry point
```

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Poetry (for dependency management)

### Option 1: Docker Compose (Recommended)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd ai_lab_constructor_core
   ```

2. **Configure environment**
   ```bash
   cp config/dev.env .env
   # Edit .env and add your API keys
   ```

3. **Start services**
   ```bash
   docker-compose up -d
   ```

4. **Access the API**
   - API: http://localhost:8000
   - Documentation: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

### Option 2: Local Development

1. **Install dependencies**
   ```bash
   poetry install
   ```

2. **Start PostgreSQL and Redis**
   ```bash
   docker-compose up -d postgres redis
   ```

3. **Configure environment**
   ```bash
   cp config/dev.env .env
   # Edit .env with your configuration
   ```

4. **Run database migrations**
   ```bash
   poetry run alembic upgrade head
   ```

5. **Start application**
   ```bash
   poetry run python main.py
   ```

## Configuration

### Environment Variables

Key configuration options (see `config/dev.env` for full list):

```bash
# Application
APP_ENV=development
APP_DEBUG=true
APP_LOG_LEVEL=INFO
APP_PORT=8000

# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=ailab
POSTGRES_PASSWORD=ailab_password
POSTGRES_DB=ailab_db

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=redis_password

# AI SDK API Keys
OPENAI_API_KEY=sk-your-key-here

# Module Configuration
MODULE_STORAGE_PATH=./modules
MODULE_AUTO_LOAD=true
```

### Module Configuration

Configure AI SDK modules in `modules/modules.yaml`:

```yaml
modules:
  - name: openai
    version: "1.0.0"
    entrypoint: "sdk:OpenAIAdapter"
    capabilities:
      - text_generation
      - chat
      - embeddings
    enabled: true
```

## API Endpoints

### Health Check
```bash
GET /health
```

### Chat
```bash
POST /chat
{
  "message": "Hello, AI!",
  "sdk_name": "openai",
  "temperature": 0.7,
  "max_tokens": 1000
}
```

### Module Management
```bash
GET /modules              # List all modules
GET /modules/{name}       # Get module info
POST /modules/{name}/health  # Check module health
```

## Development

### Running Tests

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov

# Run specific test file
poetry run pytest tests/unit/test_registry.py
```

### Code Quality

```bash
# Format code
poetry run black .

# Lint
poetry run ruff check .

# Type check
poetry run mypy .

# Pre-commit hooks
poetry run pre-commit install
poetry run pre-commit run --all-files
```

### Database Migrations

```bash
# Create new migration
poetry run alembic revision --autogenerate -m "description"

# Apply migrations
poetry run alembic upgrade head

# Rollback
poetry run alembic downgrade -1
```

## Creating Custom SDK Adapters

To create a custom AI SDK adapter:

1. **Implement the adapter interface**

```python
from typing import List
from domain.value_objects.ai_request import AIRequest, AIResponse

class CustomAdapter:
    def __init__(self, name: str, version: str, capabilities: List[str]):
        self.name = name
        self.version = version
        self.capabilities = capabilities

    async def initialize(self) -> None:
        """Initialize the SDK"""
        pass

    async def shutdown(self) -> None:
        """Cleanup resources"""
        pass

    async def health_check(self) -> bool:
        """Check if SDK is accessible"""
        return True

    async def generate(self, request: AIRequest) -> AIResponse:
        """Generate AI response"""
        # Your implementation here
        pass
```

2. **Register in modules.yaml**

```yaml
modules:
  - name: custom_sdk
    version: "1.0.0"
    entrypoint: "adapter:CustomAdapter"
    repository: "https://github.com/your-org/custom-sdk.git"
    capabilities:
      - text_generation
    enabled: true
```

## Deployment

### Production Checklist

- [ ] Set `APP_ENV=production` in environment
- [ ] Use strong `SECRET_KEY`
- [ ] Enable `API_KEY_ENABLED=true`
- [ ] Configure proper CORS origins
- [ ] Set up SSL/TLS certificates
- [ ] Configure rate limiting
- [ ] Set up monitoring (Prometheus/Grafana)
- [ ] Configure backup strategy for PostgreSQL
- [ ] Review and secure all API keys
- [ ] Enable logging to external service
- [ ] Set up health check monitoring

### Docker Production Build

```bash
docker build -t ai-lab-core:latest .
docker-compose -f docker-compose.prod.yml up -d
```

## Monitoring and Logging

### Logs

Logs are written to:
- Console: `stderr` with colored output
- Files: `logs/ai_lab_YYYY-MM-DD.log` (rotated daily)

### Health Checks

- Application health: `GET /health`
- Module health: `POST /modules/{name}/health`

## Architecture Principles

### Hexagonal Architecture (Ports & Adapters)

- **Domain Layer**: Pure business logic, no external dependencies
- **Application Layer**: Use cases and orchestration
- **Infrastructure Layer**: Implementations of external services
- **Interface Layer**: APIs, CLI, and other entry points

### Dependency Injection

All dependencies are injected, making the system highly testable and modular.

### Event-Driven

Components communicate via events through Redis Streams, enabling loose coupling and scalability.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Code Standards

- Follow PEP 8
- Use type hints everywhere
- Write docstrings for public APIs
- Maintain test coverage above 80%
- Use meaningful commit messages

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For questions and support:
- Open an issue on GitHub
- Check documentation: http://localhost:8000/docs
- Review architecture document: `STACK_AND_ARCITECTURE.md`

## Roadmap

- [ ] Web UI for module management
- [ ] Plugin marketplace
- [ ] Multi-agent orchestration
- [ ] Telegram/Discord bot integration
- [ ] Prometheus metrics export
- [ ] GraphQL API
- [ ] WebSocket streaming support
- [ ] Advanced caching strategies
- [ ] Module versioning system

## Acknowledgments

Built with:
- FastAPI
- SQLAlchemy 2.0
- Pydantic
- Redis
- PostgreSQL
- Docker
- Poetry
