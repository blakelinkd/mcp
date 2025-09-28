# AI Agent Task Delegation System - Makefile

.PHONY: help build up down logs shell test clean dev prod monitor

# Default target
help: ## Show this help message
	@echo "AI Agent Task Delegation System"
	@echo "================================"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# Docker operations
build: ## Build all Docker images
	docker-compose build

up: ## Start all services in production mode
	docker-compose up -d

up-local-ollama: ## Start all services with local Ollama
	docker-compose --profile local-ollama up -d

up-external-ollama: ## Start services using external Ollama server
	docker-compose -f docker-compose.yml -f docker-compose.external-ollama.yml up -d

dev: ## Start services in development mode with hot reload (external Ollama)
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.external-ollama.yml up -d
	@echo "Development environment started with external Ollama!"
	@echo "MCP Server: http://localhost:8001"
	@echo "External Ollama API: ${OLLAMA_URL:-http://192.168.2.188:11434}"
	@echo "Redis Commander: http://localhost:8081"
	@echo "Logs: make logs"

dev-local-ollama: ## Start development environment with local Ollama
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml --profile local-ollama up -d
	@echo "Development environment started with local Ollama!"
	@echo "MCP Server: http://localhost:8001"
	@echo "Local Ollama API: http://localhost:11434"
	@echo "Redis Commander: http://localhost:8081"
	@echo "Logs: make logs"

dev-tools: ## Start with additional development tools
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml --profile dev-tools up -d
	@echo "Development environment with tools started!"
	@echo "MCP Server: http://localhost:8001"
	@echo "Ollama API: http://localhost:11434"
	@echo "Ollama WebUI: http://localhost:3001"
	@echo "Redis Commander: http://localhost:8081"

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

logs-ollama: ## Show Ollama logs only
	docker-compose logs -f ollama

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

shell-ollama: ## Open shell in Ollama container
	docker-compose exec ollama /bin/bash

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

test-local-ollama: ## Run only Ollama flow tests locally
	bash -c "source venv/bin/activate && python -m pytest tests/test_ollama_flows.py -v"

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
	@echo "Setting up AI Agent Task Delegation System..."
	mkdir -p data/redis data/agent data/ollama logs backups models
	cp .env.example .env
	@echo "Please edit .env file with your configuration"
	@echo "Then run: make build && make dev"

# Ollama model management
pull-model: ## Pull a specific Ollama model (usage: make pull-model MODEL=llama3.1:8b)
	docker-compose exec ollama ollama pull $(MODEL)

list-models: ## List available Ollama models
	docker-compose exec ollama ollama list

remove-model: ## Remove a specific Ollama model (usage: make remove-model MODEL=llama3.1:8b)
	docker-compose exec ollama ollama rm $(MODEL)

ollama-status: ## Show Ollama status and running models
	@echo "Ollama API Status:"
	@curl -s ${OLLAMA_URL:-http://192.168.2.188:11434}/api/tags | jq '.' || echo "Ollama not accessible"

test-external-ollama: ## Test connection to external Ollama server
	@echo "Testing connection to external Ollama server..."
	@curl -s ${OLLAMA_URL:-http://192.168.2.188:11434}/api/tags && echo "✓ External Ollama server accessible" || echo "✗ External Ollama server not accessible"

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