# Mellia - Development Commands

.PHONY: dev prod test frontend stop stop-backend stop-workers workers check-redis help

# Environment
REDIS_URL ?= redis://localhost:6379
WORKER_ENV = OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES REDIS_URL=$(REDIS_URL)

# =============================================================================
# Main Commands
# =============================================================================

# Run backend in dev mode with workers (no auth required, uses dev user)
dev: stop-backend check-redis workers
	@echo "Starting backend in DEV mode (no auth)..."
	DEV_MODE=true REDIS_URL=$(REDIS_URL) uvicorn src.api.main:app --reload

# Run backend in prod mode with workers (requires real Supabase JWT auth)
prod: stop-backend check-redis workers
	@echo "Starting backend in PROD mode (real auth)..."
	REDIS_URL=$(REDIS_URL) uvicorn src.api.main:app --reload

# Run backend only (no workers) - useful for quick testing
dev-only: stop-backend
	@echo "Starting backend in DEV mode (no workers)..."
	DEV_MODE=true uvicorn src.api.main:app --reload

prod-only: stop-backend
	@echo "Starting backend in PROD mode (no workers)..."
	uvicorn src.api.main:app --reload

# =============================================================================
# Workers
# =============================================================================

# Start workers if not already running (2 audio + 1 image)
workers:
	@echo "Checking workers..."
	@if ! pgrep -f "rq worker audio" > /dev/null; then \
		echo "Starting audio workers..."; \
		$(WORKER_ENV) rq worker audio --with-scheduler > /tmp/rq-audio-1.log 2>&1 & \
		$(WORKER_ENV) rq worker audio > /tmp/rq-audio-2.log 2>&1 & \
		echo "  Started 2 audio workers"; \
	else \
		echo "  Audio workers already running"; \
	fi
	@if ! pgrep -f "rq worker images" > /dev/null; then \
		echo "Starting image worker..."; \
		$(WORKER_ENV) rq worker images > /tmp/rq-images.log 2>&1 & \
		echo "  Started 1 image worker"; \
	else \
		echo "  Image worker already running"; \
	fi

# Stop all workers
stop-workers:
	@echo "Stopping workers..."
	@pkill -f "rq worker" 2>/dev/null || true
	@echo "  Workers stopped"

# =============================================================================
# Support Commands
# =============================================================================

# Check if Redis is running, start if not
check-redis:
	@if ! redis-cli ping > /dev/null 2>&1; then \
		echo "Starting Redis..."; \
		brew services start redis 2>/dev/null || redis-server --daemonize yes; \
		sleep 1; \
	fi
	@echo "Redis: OK"

# Stop backend (kill any running uvicorn)
stop-backend:
	@pkill -f "uvicorn src.api.main:app" 2>/dev/null || true

# Stop everything (backend + workers)
stop: stop-backend stop-workers
	@echo "All services stopped"

# =============================================================================
# Other Commands
# =============================================================================

# Run all tests
test:
	python -m pytest tests/ -q

# Run frontend dev server
frontend:
	cd frontend && pnpm dev

# Show running services
status:
	@echo "=== Service Status ==="
	@printf "Redis:   "; redis-cli ping 2>/dev/null || echo "NOT RUNNING"
	@printf "Backend: "; curl -s http://localhost:8000/api/health | grep -q ok && echo "RUNNING" || echo "NOT RUNNING"
	@printf "Workers: "; pgrep -f "rq worker" > /dev/null && echo "RUNNING ($$(pgrep -f 'rq worker' | wc -l | tr -d ' ') processes)" || echo "NOT RUNNING"

# Help
help:
	@echo "Mellia - Development Commands"
	@echo ""
	@echo "Main commands:"
	@echo "  make dev        - Backend (dev mode) + workers + Redis"
	@echo "  make prod       - Backend (prod mode) + workers + Redis"
	@echo "  make dev-only   - Backend only, no workers"
	@echo "  make prod-only  - Backend only, no workers"
	@echo "  make frontend   - Frontend dev server"
	@echo ""
	@echo "Service management:"
	@echo "  make stop       - Stop backend + workers"
	@echo "  make workers    - Start workers (if not running)"
	@echo "  make status     - Show running services"
	@echo ""
	@echo "Testing:"
	@echo "  make test       - Run all tests"
