# Technical Review & Improvement Plan

## Overview

Local Talk is a solid, well-structured project that demonstrates proficiency across multiple modern technologies. The application effectively serves its purpose: offline chat with integrated TTS.

---

## 1. Code Quality

### Strengths
- **Clean and concise code** — both backend and frontend are lean, with no unnecessary complexity
- **Clear separation of concerns** — well-divided modules (`chat.py`, `tts.py`, `config.py`, `langfuse_client.py`)
- **Efficient streaming** — correct use of SSE for real-time responses
- **Basic test coverage** with integration test markers
- **Tooling configured** — Ruff, ESLint, Prettier, pytest

### Improvements Made
- **Pydantic Settings** — replaced raw `os.getenv` with `pydantic-settings` for validation and auto-documentation
- **Shared utilities** — extracted `_flatten` and `_fmt` to `utils.py`
- **Type hints** — added throughout backend
- **SSE parser** — robust parsing with event stream spec compliance
- **Error handling** — exceptions propagate visible messages to the user

---

## 2. Architecture

### Strengths
- Clean frontend/backend separation with Vite proxy
- Well-configured Docker Compose with healthchecks and isolated network
- Lazy-loaded TTS model (only loaded on first request)
- Environment-based configuration

### Architecture Decisions

| Decision | Rationale |
|---|---|
| **MinIO for audio** instead of local tempfiles | Persistent, downloadable, backup-able audio storage |
| **No Redis** for v2.0 | Single-instance local app doesn't need distributed cache; `lru_cache` + MinIO suffice |
| **Async TTS via BackgroundTasks** | Text streams first, audio arrives via separate SSE event — no blocking |
| **Language selector as system prompt** | Simple, works with any LLM model without fine-tuning |

---

## 3. Frontend

### Strengths
- Well-encapsulated `useChat` hook
- Clean, minimal design with dark theme
- Modern stack (Vite + TypeScript + Tailwind)

### Improvements Made
- **Componentized UI** — `MessageBubble`, `AudioPlayer`, `EmptyState` as separate files
- **Persistent audio per message** — each bubble has play/pause/download controls
- **Language selector** — dropdown that forces LLM output language via system prompt
- **Accessibility** — `aria-label`, `role`, keyboard support added
- **Skeleton loading** while models/voices fetch

### Planned
- **Vitest + React Testing Library** for component tests
- **i18n with react-i18next** for multi-language UI

---

## 4. Backend

### Strengths
- FastAPI with correct SSE implementation
- Config managed via environment variables
- Optional Langfuse observability

### Improvements Made
- **Pydantic Settings** for validated configuration
- **Async TTS** with `BackgroundTasks` — text streams before audio is ready
- **LRU cache** for TTS to avoid regenerating the same text
- **Rate limiting** with `slowapi`
- **OpenAPI docs** — all endpoints documented with docstrings
- **MinIO client** for persistent audio storage
- **Improved logging** with structured format

---

## 5. Infrastructure

### Strengths
- Multi-service Docker Compose orchestration
- Healthchecks on postgres and ollama
- Named volumes for model persistence and TTS cache

### Improvements Made
- **MinIO service** for S3-compatible object storage
- **Restic backup service** with daily automated backups
- **Multi-stage frontend build** (dev → Nginx production)
- **Compose profiles** — `--profile minimal` to exclude optional services
- **Backend healthcheck** in docker-compose
- **Setup script** (`make setup`) for first-time configuration

---

## 6. Tests

### Strengths
- Fast tests (no external dependencies) separated from integration tests
- `conftest.py` correctly sets up Python path

### Improvements Made
- **Fixtures** — mocked `ollama.Client` and `generate_audio` for reliable testing
- **SSE parser tests** — unit tests for `extractText` and SSE parsing logic
- **Parametrized tests** — voice variations, text lengths, models
- **TTS metrics in benchmark** — `tts_duration_s` now populated

### Planned
- **GitHub Actions CI/CD** — lint + test on every push
- **Frontend tests** with Vitest + React Testing Library

---

## 7. Benchmark

### Strengths
- Standalone script with JSON result saving
- Representative questions

### Improvements
- `tts_duration_s` field now populated in results
- Multi-model comparison support
- English and Portuguese question sets

---

## 8. Developer Experience

### Strengths
- Makefile with useful commands
- Documented `.env.example`
- Comprehensive `.gitignore`

### Improvements Made
- `make setup` — copies `.env.example`, creates necessary directories
- `make up` — now uses `docker compose up -d --wait` for reliable startup
- CI/CD ready with GitHub Actions

---

## Priority Summary for v3.0

| Priority | What | Why |
|---|---|---|
| 🟡 Medium | Speech-to-text input | Complete voice interaction loop |
| 🟡 Medium | Multi-session chat history | Persistent conversations |
| 🟢 Low | Redis for distributed cache | Only if multi-instance needed |
| 🟢 Low | WebSocket upgrade | If SSE limits are hit |
| 🟢 Low | Mobile app (React Native) | Extend to native platforms |

---

## Technologies Showcased

This project demonstrates experience with:

- **Modern Python** — FastAPI, Pydantic v2, async/await, type hints, generators
- **React + TypeScript** — hooks, functional components, advanced typing
- **Infrastructure** — Docker Compose, multi-container orchestration, healthchecks, volumes
- **Object Storage** — MinIO, S3-compatible API, presigned URLs
- **LLMs** — Ollama integration, streaming, tokenization, system prompts
- **Audio/ML** — Pocket TTS, PyTorch CPU inference, offline speech synthesis
- **Backup/DevOps** — Restic, automated scheduling, restore workflows
- **Tooling** — Ruff, ESLint, Prettier, pytest, Vitest, Makefile
- **i18n** — react-i18next, multi-language support
