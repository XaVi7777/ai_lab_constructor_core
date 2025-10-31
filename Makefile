.PHONY: help install dev-install run test lint format clean docker-up docker-down migrate

help:
	@echo "AI Lab Constructor Core - Makefile Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install       - Install production dependencies"
	@echo "  make dev-install   - Install all dependencies including dev"
	@echo ""
	@echo "Development:"
	@echo "  make run           - Run application locally"
	@echo "  make test          - Run tests with coverage"
	@echo "  make lint          - Run linters and type checkers"
	@echo "  make format        - Format code with black and ruff"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up     - Start all services with docker-compose"
	@echo "  make docker-down   - Stop all services"
	@echo "  make docker-logs   - Show logs from all services"
	@echo ""
	@echo "Database:"
	@echo "  make migrate       - Run database migrations"
	@echo "  make migration     - Create new migration"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean         - Clean temporary files"

install:
	poetry install --no-dev

dev-install:
	poetry install
	poetry run pre-commit install

run:
	poetry run python main.py

test:
	poetry run pytest -v --cov --cov-report=html

test-fast:
	poetry run pytest -v -x

lint:
	poetry run ruff check .
	poetry run mypy .

format:
	poetry run black .
	poetry run ruff check . --fix

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-rebuild:
	docker-compose up -d --build

migrate:
	poetry run alembic upgrade head

migration:
	@read -p "Enter migration message: " msg; \
	poetry run alembic revision --autogenerate -m "$$msg"

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov/
	rm -rf .coverage

dev: dev-install
	cp config/dev.env .env

setup: dev-install
	@echo "Setting up development environment..."
	docker-compose up -d postgres redis
	@echo "Waiting for services to be ready..."
	@sleep 5
	poetry run alembic upgrade head
	@echo "Setup complete! Run 'make run' to start the application."
