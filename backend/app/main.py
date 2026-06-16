import json
import logging
import os
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse

from .chat import chat_stream, list_models
from .config import LANG_CHAT_MODEL, OLLAMA_HOST, USE_LANGFUSE
from .models import BenchmarkRequest, BenchmarkResult, ChatRequest
from .tts import generate_audio, list_voices

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("localtalk")

app = FastAPI(title="Local Talk API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "ollama": OLLAMA_HOST, "langfuse": USE_LANGFUSE}


@app.get("/api/models")
def api_models():
    return {"models": list_models()}


@app.get("/api/voices")
def api_voices():
    return {"voices": list_voices()}


@app.post("/api/chat")
async def api_chat(body: ChatRequest):
    gen = chat_stream(
        message=body.message,
        history=body.history,
        model=body.model or LANG_CHAT_MODEL,
        voice=body.voice,
    )

    async def sse():
        first = True
        for _msg, history, audio in gen:
            if first:
                first = False
                yield "event: start\ndata: null\n\n"
            payload = {
                "history": history,
                "audio": audio,
            }
            yield f"event: chunk\ndata: {json.dumps(payload)}\n\n"
        yield "event: done\ndata: null\n\n"

    return StreamingResponse(sse(), media_type="text/event-stream")


@app.get("/api/tts")
async def api_tts(text: str = "", voice: str = ""):
    path = generate_audio(text, voice)
    if not path or not os.path.exists(path):
        return {"error": "tts failed"}, 500
    return FileResponse(path, media_type="audio/wav")


@app.post("/api/benchmark")
async def api_benchmark(body: BenchmarkRequest):
    results = []
    for q in body.questions:
        t0 = time.perf_counter()
        gen = chat_stream(q, [], body.model or LANG_CHAT_MODEL, body.voice)
        resp = ""
        for _msg, _hist, _audio in gen:
            if _hist:
                last = _hist[-1]
                resp = _flatten(last.get("content", ""))
        dt = time.perf_counter() - t0

        results.append(
            BenchmarkResult(
                question=q,
                response=resp,
                tokens=len(resp.split()),
                duration_s=round(dt, 2),
                tts_duration_s=None,
                tokens_per_second=round(len(resp.split()) / dt, 2) if dt > 0 else 0,
            )
        )

    return {"results": [r.model_dump() for r in results]}


def _flatten(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content or "")
