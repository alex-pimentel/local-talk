# Technical Review & Improvement Plan

## Overview

Local Talk is a solid, well-structured project that demonstrates proficiency across multiple modern technologies. The application effectively serves its purpose: offline chat with integrated TTS.

---

## 1. Code Quality

### Strengths
- **Clean and concise code** — both backend and frontend are lean, with no unnecessary complexity
- **Clear separation of concerns** — well-divided modules
- **Efficient streaming** — correct use of SSE for real-time responses
- **Test coverage** with integration test markers
- **Tooling configured** — Ruff, ESLint, Prettier, pytest, Vitest

### Improvements Made
- **Pydantic Settings** — replaced raw `os.getenv` with `pydantic-settings` for validation and auto-documentation
- **Shared utilities** — extracted `flatten_content` and `format_content` to `utils.py`
- **Type hints** — added throughout backend (Python 3.12 syntax)
- **SSE parser** — robust event stream parsing
- **Error handling** — exceptions propagate visible messages to the user
- **Rate limiting** — slowapi on all endpoints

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
| **MinIO for audio & files** | Persistent, downloadable, backup-able storage |
| **No Redis** for v2.0 | Single-instance local app doesn't need distributed cache; `lru_cache` + MinIO suffice |
| **Async TTS via BackgroundTasks** | Text streams first, audio polls via `/api/audio/pending/` — no SSE blocking |
| **TTS LRU cache** | Avoid regenerating same text+voice combination; cache persists across requests |
| **Language selector as system prompt** | Simple, works with any LLM model without fine-tuning |
| **File upload via multipart + MinIO** | User drops files; backend extracts text (txt, pdf, md, csv, json, xml) and sends as LLM context |

---

## 3. Frontend

### Strengths
- Well-encapsulated `useChat` hook
- Clean, minimal design with dark theme
- Modern stack (Vite + TypeScript + Tailwind)

### Improvements Made
- **Componentized UI** — `MessageBubble`, `AudioPlayer`, `EmptyState` as separate files
- **Persistent audio per message** — each bubble has play/pause/download controls; audio URL polled asynchronously
- **Language selector** — dropdown that forces LLM output language via system prompt
- **File upload** — file picker button + drag-and-drop zone; attached files shown as pills before sending
- **Async audio polling** — frontend polls `/api/audio/pending/{token}` until TTS is ready
- **Accessibility** — `aria-label`, `role`, keyboard support added
- **Skeleton loading** while models/voices fetch
- **Vitest** configured with unit tests for `extractText`
- **Conversation rename** — double-click inline editing in sidebar with rename API integration
- **Autoplay toggle** — checkbox in settings bar controls whether audio plays automatically when TTS ready
- **Loading spinner** — animated border on send button while streaming
- **File mode toggle enlarged** — text-labeled buttons ("📄 Context" / "🔊 Read aloud") with border styling
- **Read_aloud-only message building** — frontend builds messages from scratch when no LLM history

### Planned
- **i18n with react-i18next** for multi-language UI
- **Speech-to-text input** — record voice via MediaRecorder, transcribe with Ollama whisper

---

## 4. Backend

### Strengths
- FastAPI with correct SSE implementation
- Config managed via environment variables
- Optional Langfuse observability

### Improvements Made
- **Pydantic Settings** for validated configuration
- **Async TTS** with `BackgroundTasks` — text streams immediately; audio is generated asynchronously
- **LRU cache** for TTS (in-memory dict keyed by `voice:text`)
- **Rate limiting** with `slowapi` on all endpoints
- **OpenAPI docs** — all endpoints documented
- **MinIO client** for persistent audio and file storage
- **File upload** — `POST /api/upload` accepts txt, pdf (via PyMuPDF), md, csv, json, yaml, xml
- **Improved logging** with structured format (timestamp + logger name)
- **Non-blocking chat** — sync `chat_stream` generator runs in thread executor with `asyncio.Queue` bridge, preventing event loop freeze during SSE streaming
- **Default model** changed to `qwen2.5:0.5b` (faster, no thinking mode) — avoids runaway generation and long thinking delays
- **Ollama generation options** — `num_predict: 512` and `stop` tokens to limit output length; `thinking` field handling added
- **Read_aloud-only SSE path** — handles case with no LLM call (user text + file read_aloud); builds messages from scratch without LLM history
- **PUT /api/conversations/{cid} fix** — now accepts `UpdateConversationRequest` Pydantic model instead of synchronous `request.json()`

---

## 5. Infrastructure

### Strengths
- Multi-service Docker Compose orchestration
- Healthchecks on postgres and ollama
- Named volumes for model persistence and TTS cache

### Improvements Made
- **MinIO service** for S3-compatible object storage (ports 9000/9001)
- **Restic backup service** with daily automated backups
- **Multi-stage frontend build** (Node builder → Nginx production)
- **Compose profiles** — `--profile full` for optional services (Langfuse, Postgres, Restic)
- **Backend healthcheck** in docker-compose
- **Setup script** (`make setup`) for first-time configuration
- **CI/CD** — GitHub Actions workflow (lint + test on push/PR)

---

## 6. Tests

### Strengths
- Fast tests (no external dependencies) separated from integration tests
- `conftest.py` correctly sets up Python path

### Improvements Made
- **9 backend tests passing** (health, models, voices, languages, tts empty, tts short/long, SSE unit)
- **4 frontend tests passing** (`extractText` edge cases)
- **Integration tests** for Ollama-dependent endpoints (chat, benchmark, language)

### Planned
- Mock fixtures for `ollama.Client` and `generate_audio`
- Parametrized tests for voice/text variations
- E2E test with docker-compose

---

## 7. Benchmark

### Strengths
- Standalone script with JSON result saving
- English and Portuguese question sets

### Improvements
- `tts_duration_s` field available in model (populated by async TTS)

---

## 8. Developer Experience

### Strengths
- Makefile with useful commands
- Documented `.env.example`
- Comprehensive `.gitignore`

### Improvements Made
- `make setup` — copies `.env.example`, creates necessary directories
- `make up` — uses `docker compose up -d --wait`
- `make restore` — Restic snapshot listing + restore
- CI/CD with GitHub Actions
- English-first codebase (global-ready)

---

## Implemented Features Summary

| Feature | Status | Details |
|---|---|---|
| English translation | ✅ | README, REVIEW, UI, logs, comments, benchmark, tests |
| MinIO audio storage | ✅ | Persistent per-message audio via S3-compatible storage |
| Async TTS | ✅ | Text streams first; audio polls via `/api/audio/pending/{token}` |
| TTS LRU cache | ✅ | In-memory cache keyed by `voice:text` |
| Language selector | ✅ | System prompt forces LLM output language |
| File upload | ✅ | Drag-drop + file picker; txt/pdf/md/csv/json/xml/yaml |
| Componentized frontend | ✅ | MessageBubble, AudioPlayer, EmptyState |
| Pydantic Settings | ✅ | Validated env config |
| Rate limiting | ✅ | slowapi on all API endpoints |
| CI/CD | ✅ | GitHub Actions workflow |
| Restic backup | ✅ | Daily automated backup with retention policy |
| Docker profiles | ✅ | `--profile full` for optional services |
| Conversation persistence | ✅ | SQLite CRUD via `/api/conversations` with message/file/audio refs |
| Conversation rename | ✅ | Double-click sidebar entry for inline rename |
| Autoplay control | ✅ | Toggle in settings bar; controllable per-message autoPlay prop |
| Loading spinner | ✅ | Animated spin on send button during streaming |
| Speech-to-text input | ✅ | MediaRecorder + Ollama whisper via `/api/stt` |

---

## Priority for v3.0

| Priority | What | Why |
|---|---|---|
| 🟡 Medium | i18n (react-i18next) | Multi-language UI |
| 🟢 Low | Redis for distributed cache | Only if multi-instance needed |
| 🟢 Low | WebSocket upgrade | If SSE limits are hit |
| 🟢 Low | Mobile app (React Native) | Extend to native platforms |
| 🟢 Low | E2E tests | Full integration test suite |

---

## Technologies Showcased

This project demonstrates experience with:

- **Modern Python** — FastAPI, Pydantic v2, async/await, type hints (3.12), generators
- **React + TypeScript** — hooks, functional components, advanced typing, Vitest
- **Infrastructure** — Docker Compose, multi-container orchestration, healthchecks, volumes, profiles
- **Object Storage** — MinIO, S3-compatible API, presigned URLs
- **LLMs** — Ollama integration, streaming, tokenization, system prompts
- **Audio/ML** — Pocket TTS, PyTorch CPU inference, offline speech synthesis
- **File Processing** — PDF text extraction (PyMuPDF), multipart upload
- **Backup/DevOps** — Restic, automated scheduling, restore workflows, GitHub Actions
- **Performance** — LRU caching, async background tasks, rate limiting
- **Tooling** — Ruff, ESLint, Prettier, pytest, Vitest, Makefile
- **i18n-ready** — English-first codebase prepared for react-i18next
