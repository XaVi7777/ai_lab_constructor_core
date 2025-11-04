.PHONY: help install dev test lint format clean docker-build docker-up docker-down docker-logs migrate migration

# Default target
help:
	@echo "AI Lab Constructor Core - Available Commands:"
	@echo ""
	@echo "Development:"
	@echo "  make install        Install dependencies with Poetry"
	@echo "  make dev            Run development server"
	@echo "  make test           Run tests with coverage"
	@echo "  make lint           Run linters (ruff, mypy)"
	@echo "  make format         Format code with ruff"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build   Build Docker image"
	@echo "  make docker-up      Start Docker Compose services"
	@echo "  make docker-down    Stop Docker Compose services"
	@echo "  make docker-logs    Show Docker logs"
	@echo ""
	@echo "Database:"
	@echo "  make migrate        Apply database migrations"
	@echo "  make migration      Create new migration"
	@echo ""
	@echo "Utilities:"
	@echo "  make clean          Clean temporary files"
	@echo ""

# Install dependencies
install:
	poetry install

# Install dev dependencies and pre-commit hooks
dev-install: install
	poetry run pre-commit install

# Run development server
dev:
	poetry run uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Run tests
test:
	poetry run pytest -v --cov=core --cov=shared --cov-report=term-missing

# Run tests without coverage (faster)
test-fast:
	poetry run pytest -v

# Run linters
lint:
	poetry run ruff check .
	poetry run mypy core shared

# Format code
format:
	poetry run ruff check --fix .
	poetry run ruff format .

# Clean temporary files
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true

# Docker commands
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f app

docker-restart:
	docker-compose restart app

# Database migrations
migrate:
	poetry run alembic upgrade head

migration:
	@read -p "Enter migration message: " msg; \
	poetry run alembic revision --autogenerate -m "$$msg"

# Setup project (first time)
setup: install
	@echo "Setting up project..."
	@cp -n .env.example .env 2>/dev/null || echo ".env already exists"
	@echo "Setup complete! Edit .env file with your configuration"
	@echo "Then run: make docker-up && make migrate"

# Production build
prod-build:
	docker build -t ai-lab-constructor-core:latest -f Dockerfile .
