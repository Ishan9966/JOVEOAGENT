# Talent Market Scout: common tasks. Run `make help` to list them.
PY ?= python3
VENV := backend/.venv
BIN := $(VENV)/bin

.PHONY: help setup demo api web test lint build check clean

help: ## List available commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  \033[1m%-8s\033[0m %s\n", $$1, $$2}'

setup: ## Install backend (venv) and frontend dependencies
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -q -r backend/requirements.txt
	cd frontend && npm ci --silent
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example: add your API keys")

demo: ## Run the full UI on synthetic data, no API keys needed (http://localhost:8000)
	cd frontend && npm run build
	$(BIN)/python backend/scripts/dev_fake_server.py

api: ## Run the real API on :8000 (needs keys in .env)
	cd backend && .venv/bin/uvicorn app.api:app --port 8000

web: ## Run the UI dev server on :5173 (proxies /api to :8000)
	cd frontend && npm run dev

test: ## Run the offline test suite (fake LLM + fake jobs API)
	cd backend && ADZUNA_MIN_INTERVAL_S=0 STORE_PATH= .venv/bin/python -m pytest -q

lint: ## Lint the frontend
	cd frontend && npx oxlint src

build: ## Type-check and build the frontend
	cd frontend && npm run build

check: test lint build ## Everything CI runs

clean: ## Remove build output and local data
	rm -rf frontend/dist backend/data backend/.pytest_cache
