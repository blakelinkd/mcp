# AI Agent Chat Room & Collaboration Hub - Makefile

.PHONY: help build up down logs shell test clean dev prod monitor

# Default target
help: ## Show this help message
	@echo "AI Agent Chat Room & Collaboration Hub"
	@echo "======================================"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# Docker operations
build: ## Build all Docker images
	docker-compose build

up: ## Start all services in production mode
	docker-compose up -d

dev: ## Start services in development mode with hot reload
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d
	@echo "Development environment started!"
	@echo "MCP Server: http://localhost:8001"
	@echo "Redis Commander: http://localhost:8081"
	@echo "Logs: make logs"

monitor: ## Start with monitoring stack (Prometheus + Grafana)
	docker-compose --profile monitoring up -d
	@echo "Monitoring stack started!"
	@echo "MCP Server: http://localhost:8001"
	@echo "Prometheus: http://localhost:9090"
	@echo "Grafana: http://localhost:3000 (admin/admin123)"

down: ## Stop all services
	docker-compose down

down-full: ## Stop all services and remove volumes
	docker-compose down -v

restart: ## Restart all services
	docker-compose restart

logs: ## Show logs for all services
	docker-compose logs -f

logs-server: ## Show MCP server logs only
	docker-compose logs -f mcp-server

logs-redis: ## Show Redis logs only
	docker-compose logs -f redis

# Local development (no Docker)
dev-local: ## Start MCP server locally with Redis in Docker
	@echo "Checking if Redis is already running..."
	@if ! docker ps | grep -q "redis.*6379"; then \
		echo "Starting Redis in Docker..."; \
		docker-compose up redis -d; \
		sleep 2; \
	else \
		echo "Redis already running on port 6379"; \
	fi
	@echo "Starting MCP server locally..."
	bash -c "source venv/bin/activate && python server.py"

dev-local-bg: ## Start MCP server locally in background
	@echo "Checking if Redis is already running..."
	@if ! docker ps | grep -q "redis.*6379"; then \
		echo "Starting Redis in Docker..."; \
		docker-compose up redis -d; \
		sleep 2; \
	else \
		echo "Redis already running on port 6379"; \
	fi
	@echo "Starting MCP server locally in background..."
	bash -c "source venv/bin/activate && python server.py &"
	@echo "MCP Server started at http://localhost:8001"
	@echo "To stop: make stop-local"

stop-local: ## Stop local MCP server and Redis
	@echo "Stopping local development environment..."
	pkill -f "python server.py" || true
	docker-compose stop redis
	@echo "Local development stopped"

# Development tools
shell: ## Open shell in MCP server container
	docker-compose exec mcp-server /bin/bash

shell-redis: ## Open Redis CLI
	docker-compose exec redis redis-cli

# Testing
test: ## Run all tests
	docker-compose exec mcp-server python -m pytest tests/ -v

test-local: ## Run tests locally (for development)
	bash -c "source venv/bin/activate && python -m pytest tests/ -v"

test-local-quiet: ## Run tests locally with minimal output
	bash -c "source venv/bin/activate && python -m pytest tests/ -q"

test-local-failed: ## Run only failed tests locally
	bash -c "source venv/bin/activate && python -m pytest tests/ -v --lf"

test-local-atomic: ## Run only atomic flow tests locally
	bash -c "source venv/bin/activate && python -m pytest tests/test_atomic_flows.py -v"

test-local-composed: ## Run only composed flow tests locally
	bash -c "source venv/bin/activate && python -m pytest tests/test_composed_flows.py -v"

test-local-docker: ## Run only Docker flow tests locally
	bash -c "source venv/bin/activate && python -m pytest tests/test_docker_flows.py -v"

test-local-enhancements: ## Run only enhancement flow tests locally
	bash -c "source venv/bin/activate && python -m pytest tests/test_enhancement_flows.py -v"

test-coverage: ## Run tests with coverage report
	docker-compose exec mcp-server python -m pytest tests/ --cov=src --cov-report=html

test-coverage-local: ## Run tests with coverage report locally
	bash -c "source venv/bin/activate && python -m pytest tests/ --cov=src --cov-report=html --cov-report=term-missing"

test-load: ## Run load tests
	docker-compose --profile load-test run --rm k6 run /scripts/load-test.js

# Code quality
lint: ## Run code linting
	docker-compose exec mcp-server black src/ tests/
	docker-compose exec mcp-server isort src/ tests/
	docker-compose exec mcp-server flake8 src/ tests/

type-check: ## Run type checking
	docker-compose exec mcp-server mypy src/

# Database operations
redis-flush: ## Flush Redis database (WARNING: removes all data)
	docker-compose exec redis redis-cli FLUSHALL
	@echo "Redis database flushed!"

redis-backup: ## Backup Redis data
	docker-compose exec redis redis-cli BGSAVE
	docker cp $$(docker-compose ps -q redis):/data/dump.rdb ./backups/redis-$(shell date +%Y%m%d_%H%M%S).rdb
	@echo "Redis backup created in ./backups/"

# Monitoring and health checks
health: ## Check health of all services
	@echo "Checking service health..."
	@curl -s http://localhost:8000/health || echo "MCP Server: DOWN"
	@docker-compose exec redis redis-cli ping || echo "Redis: DOWN"

metrics: ## Show system metrics
	@curl -s http://localhost:8000/metrics | head -20

ps: ## Show running containers
	docker-compose ps

top: ## Show container resource usage
	docker-compose top

# Environment setup
setup: ## Initial project setup
	@echo "Setting up AI Agent Chat Room & Collaboration Hub..."
	mkdir -p data/redis data/agent logs backups
	cp .env.example .env
	@echo "Please edit .env file with your configuration"
	@echo "Then run: make build && make dev"

setup-monitoring: ## Setup monitoring configuration
	mkdir -p config/grafana/provisioning/{dashboards,datasources}
	@echo "Monitoring setup complete"

# Cleanup
clean: ## Clean up containers, images, and volumes
	docker-compose down -v --rmi all --remove-orphans
	docker system prune -f

clean-all: ## Clean everything including unused Docker resources
	make clean
	docker system prune -a -f --volumes

# Production deployment
deploy: ## Deploy to production (requires additional setup)
	@echo "Deploying to production..."
	docker-compose -f docker-compose.yml --profile monitoring up -d
	@echo "Production deployment complete!"

# Utility commands
generate-docs: ## Generate API documentation
	docker-compose exec mcp-server python -c "from src.main import app; print(app.openapi())" > docs/openapi.json

backup-all: ## Backup all data
	make redis-backup
	docker cp $$(docker-compose ps -q mcp-server):/app/data ./backups/agent-data-$(shell date +%Y%m%d_%H%M%S).tar
	@echo "Full backup created in ./backups/"

# Development workflow
dev-setup: setup build dev ## Complete development setup
	@echo "Development environment ready!"
	@echo "Access the application at http://localhost:8000"

# Quality assurance
qa: lint type-check test ## Run full quality assurance suite

# Release management
version: ## Show current version
	@docker-compose exec mcp-server python -c "from src import __version__; print(__version__)"

# Quick commands
quick-start: build dev ## Quick start for development
quick-prod: build up monitor ## Quick start for production with monitoring