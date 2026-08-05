.PHONY: all lint format test build clean setup up down logs benchmark restore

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

test-e2e:
	cd frontend && npx playwright test --config=../tests/e2e/playwright.config.ts

test-e2e-ui:
	cd frontend && npx playwright test --config=../tests/e2e/playwright.config.ts --ui

# ---- Docker ----
setup:
	cp -n .env.example .env || true
	mkdir -p benchmarks/results
	@echo "✓ Setup complete. Edit .env if needed."

build:
	docker compose build

build-nc:
	docker compose build --no-cache

up:
	docker compose up -d --wait

up-full:
	docker compose --profile full up -d --wait

up-monitor:
	docker compose --profile monitor up -d --wait

down:
	docker compose down

logs:
	docker compose logs -f

# ---- Benchmark ----
benchmark:
	docker compose exec backend python3 benchmarks/benchmark.py

# ---- Backup (Restic) ----
restore:
	@echo "Listing snapshots..."
	docker compose exec restic restic -r /backup snapshots
	@echo ""
	@read -p "Enter snapshot ID to restore (or 'latest'): " snap; \
	docker compose exec restic restic -r /backup restore $$snap --target /restore

# ---- Clean ----
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete
	rm -rf frontend/node_modules frontend/dist
