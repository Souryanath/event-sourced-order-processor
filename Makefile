.PHONY: up down init-db seed run run-order run-inventory run-payment all clean test help

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
PYTHON ?= python
PIP ?= pip

# ─────────────────────────────────────────────
# Help
# ─────────────────────────────────────────────
help: ## Show this help message
	@echo "Event-Sourced Order Processor - Available Commands"
	@echo "=================================================="
	@echo ""
	@echo "  make up          Start Docker infrastructure (RabbitMQ + PostgreSQL)"
	@echo "  make down        Tear down Docker containers and volumes"
	@echo "  make install     Install Python dependencies"
	@echo "  make init-db     Initialize all databases and seed stock data"
	@echo "  make run         Start all three FastAPI services concurrently"
	@echo "  make all         Full pipeline: up → install → init-db → run"
	@echo "  make clean       Remove all containers, volumes, and __pycache__"
	@echo "  make test        Run end-to-end test scenarios"
	@echo ""

# ─────────────────────────────────────────────
# Infrastructure
# ─────────────────────────────────────────────
up: ## Start Docker infrastructure
	docker compose up -d
	@echo "Waiting for services to be healthy..."
	@sleep 10
	@echo "✅ Infrastructure is ready"
	@echo "   RabbitMQ Dashboard: http://localhost:15672 (guest/guest)"

down: ## Stop Docker infrastructure
	docker compose down

clean: ## Remove containers, volumes, and cache files
	docker compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✅ Cleaned up"

# ─────────────────────────────────────────────
# Dependencies
# ─────────────────────────────────────────────
install: ## Install Python dependencies
	$(PIP) install -r requirements.txt

# ─────────────────────────────────────────────
# Database
# ─────────────────────────────────────────────
init-db: ## Initialize databases and seed stock data
	@echo "Seeding inventory database..."
	$(PYTHON) -m inventory_service.seed
	@echo "✅ Databases initialized and seeded"

seed: init-db ## Alias for init-db

# ─────────────────────────────────────────────
# Services
# ─────────────────────────────────────────────
run-order: ## Start Order Service (port 8001)
	$(PYTHON) -m uvicorn order_service.main:app --host 0.0.0.0 --port 8001

run-inventory: ## Start Inventory Service (port 8002)
	$(PYTHON) -m uvicorn inventory_service.main:app --host 0.0.0.0 --port 8002

run-payment: ## Start Payment Service (port 8003)
	$(PYTHON) -m uvicorn payment_service.main:app --host 0.0.0.0 --port 8003

run: ## Start all three services concurrently
	@echo "Starting all microservices..."
	@$(PYTHON) -m uvicorn order_service.main:app --host 0.0.0.0 --port 8001 & \
	$(PYTHON) -m uvicorn inventory_service.main:app --host 0.0.0.0 --port 8002 & \
	$(PYTHON) -m uvicorn payment_service.main:app --host 0.0.0.0 --port 8003 & \
	wait
	@echo ""
	@echo "Services running:"
	@echo "  Order Service:     http://localhost:8001/docs"
	@echo "  Inventory Service: http://localhost:8002/docs"
	@echo "  Payment Service:   http://localhost:8003/docs"

# ─────────────────────────────────────────────
# Full Pipeline
# ─────────────────────────────────────────────
all: up install init-db run ## Full pipeline: up → install → init-db → run

# ─────────────────────────────────────────────
# Testing
# ─────────────────────────────────────────────
test: ## Run end-to-end test scenarios
	@echo "═══════════════════════════════════════════"
	@echo "  Test 1: Happy Path (Alice orders Laptop)"
	@echo "═══════════════════════════════════════════"
	curl -s -X POST http://localhost:8001/orders \
		-H "Content-Type: application/json" \
		-d '{"user_name": "Alice", "item_name": "Laptop", "quantity": 1}' | $(PYTHON) -m json.tool
	@echo ""
	@sleep 5
	@echo "═══════════════════════════════════════════"
	@echo "  Test 2: Saga Failure (Bob orders Phone)"
	@echo "═══════════════════════════════════════════"
	curl -s -X POST http://localhost:8001/orders \
		-H "Content-Type: application/json" \
		-d '{"user_name": "Bob", "item_name": "Phone", "quantity": 1}' | $(PYTHON) -m json.tool
	@echo ""
	@sleep 5
	@echo "═══════════════════════════════════════════"
	@echo "  Verifying Results"
	@echo "═══════════════════════════════════════════"
	@echo "\n--- All Orders ---"
	curl -s http://localhost:8001/orders | $(PYTHON) -m json.tool
	@echo "\n--- Stock Levels ---"
	curl -s http://localhost:8002/stock | $(PYTHON) -m json.tool
	@echo "\n--- Transactions ---"
	curl -s http://localhost:8003/transactions | $(PYTHON) -m json.tool
