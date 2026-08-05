# Live Voice Chat Integration Plan

## Goal

Bring real-time voice chat from `local-voice-ai-main/` into Local Talk as an
additive feature — a "Live Voice" button beside the existing text interface.

## Architecture

```
┌─ Existing (unchanged) ──────────────────────────────────────────┐
│  ollama ──► backend (FastAPI) ──► frontend (Vite/React 18)      │
│              └── SQLite, MinIO, Langfuse                        │
└─────────────────────────────────────────────────────────────────┘

┌─ New (additive) ────────────────────────────────────────────────┐
│  livekit-server ──► livekit-agent container                     │
│                       ├── Kokoro TSS uvicorn server             │
│                       ├── Vox-Box Whisper STT uvicorn server    │
│                       └── LiveKit Agent worker                  │
│                          ├── STT: vox-box API                   │
│                          ├── LLM: existing ollama API           │
│                          └── TTS: Kokoro API                    │
│  frontend ───► livekit-client (WebRTC to livekit-server)        │
└─────────────────────────────────────────────────────────────────┘
```

## TTS Strategy

**Replace Pocket TTS with Kokoro entirely.**

- Kokoro (hexgrad/kokoro) is higher quality, more voices, and has a clean
  OpenAI-compatible HTTP API — usable by both the live voice agent and the
  existing text-chat `/api/tts` endpoint.
- Pocket TTS (`pocket-tts` + `scipy`) is removed.

## STT Strategy

**Add vox-box whisper as a dedicated server for the live voice agent.**

- Existing Ollama whisper stays only for the text-chat recording button.
- Vox-box gives better real-time performance and runs as its own uvicorn
  process in the livekit-agent container.

## Deployment

**New dedicated `livekit-agent` container** — clean separation, matches the
existing multi-service docker-compose pattern.

---

## Files to Copy / Adapt from `local-voice-ai-main/`

| Source | Destination | Action |
|--------|-------------|--------|
| `local_voice_ai/services/kokoro/server.py` | `backend/live_agent/kokoro_server.py` | Copy as-is |
| `local_voice_ai/agent.py` | `backend/live_agent/agent.py` | Adapt: point LLM/TTS/STT at service URLs in the compose network |
| `local_voice_ai/api.py` (token logic) | `backend/app/main.py` | Copy `_mint_token` as new `POST /api/livekit/token` |

---

## Implementation Steps

### Step 1 — New `backend/live_agent/` directory

Create with:
- `Dockerfile` — custom Python image with `livekit-agents`, `kokoro`, `vox-box`,
  `torch` (CPU), `uvicorn`, `fastapi`, `numpy`, `soundfile`, `httpx`
- `requirements.txt`
- `kokoro_server.py` — copy from local-voice-ai
- `whisper_server.py` — vox-box uvicorn wrapper (OpenAI-compatible STT)
- `agent.py` — LiveKit Agent worker using OpenAI-compatible plugins

### Step 2 — `docker-compose.yml`

Add two services:
- `livekit-server`: `livekit/livekit-server:latest`, ports `7880-7882`
- `livekit-agent`: builds from `backend/live_agent/`, depends on `livekit-server` and `ollama`

### Step 3 — Existing backend (`backend/app/`)

- Add `POST /api/livekit/token` endpoint (mints LiveKit JWT)
- Replace TTS module: delete Pocket TTS code, call Kokoro HTTP API instead

### Step 4 — Frontend

- Add `livekit-client` + `@livekit/components-react` to `package.json`
- Create `frontend/src/hooks/useLiveVoice.ts`
- Add "Live Voice" toggle button to `ChatInterface.tsx`
- Wire voice transcripts into existing conversation DB via existing API

### Step 5 — Remove

- `pocket-tts`, `scipy` from `backend/requirements.txt`
- `backend/app/tts.py` (Pocket TTS implementation)
- `backend/Dockerfile` torch install (only needed by Pocket TTS — now Kokoro
  lives in the livekit-agent container, and text chat TTS calls Kokoro via HTTP)

---

## UI Flow

```
Normal state:
  [Text input] [Send →] [🎤 Record mic for STT] [🎤 Live Voice]

Clicked "Live Voice":
  - Connects to LiveKit room (WebRTC)
  - Text input hidden, replaced by "🔴 End Call" button
  - Real-time bidirectional audio: mic → agent → speaker
  - Live transcript appears as messages in chat view
  - Audio files stored in MinIO

Clicked "End Call":
  - Disconnects from LiveKit
  - Returns to text interface
  - Voice conversation saved as a conversation in sidebar
```
