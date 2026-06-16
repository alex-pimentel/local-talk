.PHONY: all lint format test build clean

all: lint test

# ---- Python (backend) ----
lint-py:
	cd backend && python3 -m ruff check app/

format-py:
	cd backend && python3 -m ruff format app/

# ---- TypeScript (frontend) ----
lint-ts:
	cd frontend && npx eslint src/

format-ts:
	cd frontend && npx prettier --write 'src/**/*.{ts,tsx,css}'

format-ts-check:
	cd frontend && npx prettier --check 'src/**/*.{ts,tsx,css}'

# ---- Both ----
lint: lint-py lint-ts
format: format-py format-ts

# ---- Tests ----
test:
	docker compose exec backend python3 -m pytest tests/ -v

test-local:
	cd backend && python3 -m pytest ../tests/ -v

# ---- Docker ----
build:
	docker compose build

build-nc:
	docker compose build --no-cache

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

# ---- Benchmark ----
benchmark:
	docker compose exec backend python3 benchmarks/benchmark.py

# ---- Clean ----
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete
	rm -rf frontend/node_modules frontend/dist
