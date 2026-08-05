# Local Talk

![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-3-06B6D4?logo=tailwindcss&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-local-000000?logo=ollama&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)
![LiveKit](https://img.shields.io/badge/LiveKit-FF2D55?logo=livekit&logoColor=white)
![MinIO](https://img.shields.io/badge/MinIO-FE2C25?logo=minio&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

**Offline AI Chat with voice responses, 100% local.**

> ⚠️ **Beta Version** — Text-to-speech, speech-to-text, and real-time voice chat are all available.

Local Talk is a full-stack Dockerized application that lets you chat with LLMs running entirely on your machine — no external APIs required. Every assistant response can be automatically converted to audio via offline TTS, and a real-time "Live Voice" mode provides bidirectional voice conversation through WebRTC, delivering a complete conversational experience with full privacy.

---

## Stack

| Layer | Technology | Role |
|---|---|---|
| **Frontend** | React 18 + TypeScript + Vite + Tailwind CSS | Responsive chat UI with real-time SSE streaming and WebRTC |
| **Backend** | Python 3.12 + FastAPI + Uvicorn | REST API with streaming, Ollama integration, TTS/STT, rate limiting |
| **LLM** | Ollama (local) | Local LLM inference (default: Qwen 3.5 0.8B) |
| **TTS** | Kokoro | 100% local, CPU-only, offline speech synthesis |
| **STT** | faster-whisper (Vox-Box) | Local speech-to-text for mic recording and live voice |
| **Voice Chat** | LiveKit | Real-time WebRTC voice sessions via a LiveKit Agent |
| **Storage** | MinIO (S3-compatible) + SQLite | Persistent audio files and conversation history |
| **Observability** | Prometheus + Grafana + Loki + Jaeger + Langfuse | Metrics, logs, and optional LLM call tracing |
| **Backup** | Restic | Automated daily backups |
| **Infra** | Docker Compose | Multi-service orchestration |

---

## Features

- **Streaming chat** — LLM responses displayed in real-time via SSE
- **Model selection** — Pick any model available in your local Ollama
- **Voice output** — Automatic TTS on every response; 9 built-in voices
- **Voice input** — Record your mic and transcribe it locally (whisper)
- **Live voice mode** — Real-time bidirectional voice conversation via LiveKit WebRTC
- **Language selection** — Force the LLM to respond in your chosen language (English, Portuguese, Spanish, French, German)
- **File support** — Upload `.txt`, `.pdf`, `.md`, `.csv`, `.json` and more as context or read-aloud content
- **Conversation history** — Conversations and messages persisted in SQLite with a sidebar
- **Persistent audio** — Every response audio is saved; replay or download anytime
- **Rate limiting** — Per-IP limits on chat, TTS, STT and upload endpoints
- **Benchmark** — Script to measure tokens/s, latency, and model throughput
- **Observability** — Prometheus metrics, Grafana dashboards, Loki logs, Jaeger traces
- **100% offline** — No data leaves your machine (Langfuse is optional)
- **Dark UI** — Modern dark mode interface with Tailwind CSS

![Screenshot of Local Talk interface](dev-docs/img/Screenshot_beta.jpg)

---

## Benchmark

The `benchmarks/` folder contains a standalone script for model performance evaluation:

```
benchmarks/
├── benchmark.py          # Benchmark script (httpx)
├── Dockerfile            # Container for isolated execution
├── requirements.txt      # Dependencies (httpx)
├── test_sets/
│   ├── questions.json    # 10 questions in Portuguese
│   └── questions_en.json # 10 questions in English
└── results/              # JSON results (gitignored)
```

**What it measures:**
- Tokens per second (tokens/s)
- Total duration per question
- Average model latency
- Consolidated summary

**How to run:**

```bash
make benchmark
# or directly:
docker compose exec backend python3 benchmarks/benchmark.py
```

Results are saved to `benchmarks/results/benchmark_YYYYMMDD_HHMMSS.json` including:
- Model name
- Timestamp
- Per-question metrics
- Summary (avg tokens/s, avg duration, total tokens)

---

## Architecture

```
                 ┌── postgres ── langfuse (optional, profile: full)
                 │
   restic (backup) ── minio ── backend ── frontend
                 │             │
                 ├── ollama ───┘
                 │
                 ├── livekit-server ── livekit-agent
                 │      └── Kokoro TTS (uvicorn :8880)
                 │      └── Vox-Box Whisper STT (uvicorn :8002)
                 │      └── LiveKit Agent worker (WebRTC)
                 │
                 └── prometheus ── grafana (profile: monitor)
                        └── loki ── promtail
                        └── jaeger
```

### Data flow

**Text chat:**
1. User types a message in the React frontend
2. Frontend sends `POST /api/chat` with `{ message, history, model, voice, language, files }`
3. Backend streams the LLM response from Ollama via SSE, yielding partial text chunks
4. After the full text is received, backend runs TTS via Kokoro and stores the audio in MinIO
5. Backend sends a final SSE event with the audio URL
6. Frontend displays the text incrementally and shows an audio player for the response
7. Users can replay or download any past audio response

**Live voice:**
1. User clicks "Live Voice", frontend requests `POST /api/livekit/token`
2. Frontend connects to `livekit-server` via WebRTC (mic + speaker)
3. LiveKit dispatches a `livekit-agent` worker: STT (vox-box whisper) → LLM (Ollama) → TTS (Kokoro)
4. The agent streams its audio reply back over the room in real time

---

## Quick Start

```bash
git clone https://github.com/alex-pimentel/local-talk.git
cd local-talk

cp .env.example .env

docker compose up -d

# Frontend: http://localhost:5173
# MinIO Console: http://localhost:9001 (admin / password123)
# Grafana: http://localhost:3001 (optional)
# Langfuse: http://localhost:4000 (optional)

make test
make benchmark
```

Optional profiles:
- `make up-full` — adds Langfuse + PostgreSQL + Restic backup
- `make up-monitor` — adds Prometheus, Grafana, Loki, Jaeger, cAdvisor

---

## API

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/metrics` | Prometheus metrics |
| `POST` | `/api/livekit/token` | Mint a LiveKit voice session token |
| `GET` | `/api/models` | List Ollama models |
| `GET` | `/api/voices` | List TTS voices |
| `GET` | `/api/languages` | List supported response languages |
| `GET` | `/api/conversations` | List conversations |
| `POST` | `/api/conversations` | Create a conversation |
| `GET` | `/api/conversations/{id}` | Get a conversation |
| `PUT` | `/api/conversations/{id}` | Rename a conversation |
| `DELETE` | `/api/conversations/{id}` | Delete a conversation |
| `POST` | `/api/conversations/{id}/messages` | Save a message |
| `POST` | `/api/chat` | Streamed chat (SSE) |
| `GET` | `/api/audio/pending/{token}` | Poll async TTS status |
| `GET` | `/api/audio/{id}` | Fetch stored audio |
| `POST` | `/api/tts` | Generate TTS audio |
| `POST` | `/api/stt` | Transcribe an audio file |
| `POST` | `/api/upload` | Upload a file for context/read-aloud |
| `POST` | `/api/benchmark` | Run an in-process benchmark |

---

## Project Structure

```
localtalk/
├── README.md                # This file
├── docker-compose.yml       # Multi-service orchestration
├── Makefile                 # Automation targets
├── pyproject.toml           # Python project config
├── .env.example             # Environment template
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── docker-entrypoint.sh
│   ├── live_agent/          # LiveKit voice agent container
│   │   ├── agent.py         # LiveKit Agent worker (STT → LLM → TTS)
│   │   ├── kokoro_server.py # Kokoro TTS uvicorn server
│   │   ├── whisper_server.py# Vox-Box whisper STT uvicorn server
│   │   ├── entrypoint.py
│   │   └── requirements.txt
│   └── app/
│       ├── main.py          # FastAPI app + routes
│       ├── chat.py          # LLM chat logic
│       ├── tts.py           # Kokoro TTS client
│       ├── minio_client.py  # MinIO S3 storage client
│       ├── db.py            # SQLite conversation persistence
│       ├── metrics.py       # Prometheus metrics
│       ├── otel.py          # OpenTelemetry setup
│       ├── langfuse_client.py
│       ├── config.py        # Pydantic settings
│       ├── models.py        # Pydantic request/response models
│       └── utils.py         # Shared utilities
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── index.css
│       ├── components/
│       │   ├── ChatInterface.tsx
│       │   ├── ConversationSidebar.tsx
│       │   ├── MessageBubble.tsx
│       │   ├── AudioPlayer.tsx
│       │   └── EmptyState.tsx
│       └── hooks/
│           ├── useChat.ts
│           └── useLiveVoice.ts
│
├── benchmarks/
│   ├── benchmark.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── test_sets/
│       ├── questions.json
│       └── questions_en.json
│
├── dev-docs/
│   ├── REVIEW.md                    # Technical review & improvement plan
│   ├── live-voice-integration-plan.md
│   ├── prometheus.yml
│   ├── loki-config.yml
│   ├── promtail-config.yml
│   ├── grafana/dashboards/
│   │   └── localtalk.json
│   └── img/
│       └── Screenshot_beta.jpg
│
├── tests/
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_tts.py
│   └── e2e/                 # Playwright e2e tests
│       ├── playwright.config.ts
│       ├── api/
│       ├── smoke/
│       ├── responsive/
│       └── voice/
│
└── .github/workflows/
    └── ci.yml               # Lint + test pipeline (backend & frontend)
```

---

## Development

```bash
make setup      # copy .env and prepare directories
make build      # docker compose build
make up         # docker compose up -d --wait
make lint       # ruff (backend) + eslint (frontend)
make test       # backend unit tests inside Docker
make test-local # backend unit tests on host (.venv)
make test-e2e   # Playwright e2e tests
make benchmark  # run the benchmark
make logs       # follow service logs
make down       # stop everything
```

---

## Next Steps

See `dev-docs/REVIEW.md` for a detailed technical analysis and improvement roadmap, and `dev-docs/live-voice-integration-plan.md` for the real-time voice chat design.
