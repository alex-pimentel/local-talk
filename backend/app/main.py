import json
import logging
import os
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from .chat import SUPPORTED_LANGUAGES, chat_stream, list_models
from .config import settings
from .minio_client import get_audio
from .models import BenchmarkRequest, BenchmarkResult, ChatRequest
from .tts import generate_audio, list_voices
from .utils import flatten_content

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s %(message)s",
)
log = logging.getLogger("localtalk")

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(title="Local Talk API", version="2.0.0")

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
@limiter.limit("30/minute")
def health(request: Request):  # noqa: ARG001
    return {
        "status": "ok",
        "ollama": settings.ollama_host,
        "langfuse": settings.use_langfuse,
        "minio": settings.minio_endpoint,
    }


@app.get("/api/models")
@limiter.limit("30/minute")
def api_models(request: Request):  # noqa: ARG001
    return {"models": list_models()}


@app.get("/api/voices")
@limiter.limit("30/minute")
def api_voices(request: Request):  # noqa: ARG001
    return {"voices": list_voices()}


@app.get("/api/languages")
@limiter.limit("30/minute")
def api_languages(request: Request):  # noqa: ARG001
    return {"languages": list(SUPPORTED_LANGUAGES.keys())}


@app.post("/api/chat")
@limiter.limit("10/minute")
async def api_chat(body: ChatRequest, request: Request):  # noqa: ARG001
    gen = chat_stream(
        message=body.message,
        history=body.history,
        model=body.model or settings.lang_chat_model,
        voice=body.voice,
        language=body.language or "english",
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


@app.get("/api/audio/{audio_id}")
def api_audio(audio_id: str):
    path = get_audio(audio_id)
    if not path or not os.path.exists(path):
        return {"error": "audio not found"}, 404
    return FileResponse(path, media_type="audio/wav", filename=f"{audio_id}.wav")


@app.get("/api/tts")
@limiter.limit("10/minute")
def api_tts(request: Request, text: str = "", voice: str = ""):  # noqa: ARG001
    path = generate_audio(text, voice)
    if not path or not os.path.exists(path):
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=500, content={"error": "tts failed"})
    return FileResponse(path, media_type="audio/wav")


@app.post("/api/benchmark")
@limiter.limit("5/minute")
async def api_benchmark(body: BenchmarkRequest, request: Request):  # noqa: ARG001
    results = []
    for q in body.questions:
        t0 = time.perf_counter()
        gen = chat_stream(q, [], body.model or settings.lang_chat_model, body.voice, "english")
        resp = ""
        for _msg, _hist, _audio in gen:
            if _hist:
                last = _hist[-1]
                resp = flatten_content(last.get("content", ""))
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
