import asyncio
import json
import logging
import os
import random
import time
import uuid
from datetime import timedelta

import httpx
from fastapi import BackgroundTasks, FastAPI, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from livekit import api as lk_api
from prometheus_client import generate_latest
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from .chat import (
    SUPPORTED_LANGUAGES,
    chat_stream,
    generate_audio_background,
    get_pending_audio,
    list_models,
    queue_tts,
)
from .config import settings
from .db import (
    create_conversation,
    delete_conversation,
    ensure_conversation,
    get_conversation,
    init_db,
    list_conversations,
    save_message,
    update_conversation_title,
    update_file_audio,
    update_message_audio,
)
from .metrics import (  # noqa: F401 — registered at import time
    HTTP_DURATION,
    HTTP_REQUESTS,
    LLM_TOKENS,
    STT_LATENCY,
    TTS_LATENCY,
)
from .minio_client import get_audio
from .minio_client import upload_file as upload_to_minio
from .models import (
    BenchmarkRequest,
    BenchmarkResult,
    ChatRequest,
    SaveMessageRequest,
    UpdateAudioRequest,
    UpdateConversationRequest,
)
from .tts import generate_audio, list_voices
from .utils import extract_file_text, flatten_content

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


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    endpoint = request.url.path
    HTTP_REQUESTS.labels(method=request.method, endpoint=endpoint).inc()
    with HTTP_DURATION.labels(method=request.method, endpoint=endpoint).time():
        response = await call_next(request)
    return response


@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type="text/plain")


@app.on_event("startup")
def startup():
    init_db()
    try:
        from .otel import setup_opentelemetry
        setup_opentelemetry(app)
    except Exception as exc:
        log.warning("OpenTelemetry setup skipped: %s", exc)


@app.get("/health")
@limiter.limit("30/minute")
def health(request: Request):  # noqa: ARG001
    return {
        "status": "ok",
        "ollama": settings.ollama_host,
        "langfuse": settings.use_langfuse,
        "minio": settings.minio_endpoint,
    }


@app.post("/api/livekit/token")
@limiter.limit("30/minute")
async def api_livekit_token(request: Request):  # noqa: ARG001
    """Mint a LiveKit access token for the voice chat client.

    The token includes a room config that dispatches our voice assistant agent,
    ensuring LiveKit routes the session to the livekit-agent worker.
    """
    participant_name = "user"
    participant_identity = f"voice_user_{random.randint(0, 9999)}"
    room_name = f"voice_room_{random.randint(0, 9999)}"

    token = (
        lk_api.AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
        .with_identity(participant_identity)
        .with_name(participant_name)
        .with_ttl(timedelta(minutes=15))
        .with_grants(
            lk_api.VideoGrants(
                room=room_name,
                room_join=True,
                can_publish=True,
                can_publish_data=True,
                can_subscribe=True,
            )
        )
        .with_room_config(
            lk_api.RoomConfiguration(
                agents=[lk_api.RoomAgentDispatch()]
            )
        )
    )

    return {
        "serverUrl": settings.livekit_url,
        "roomName": room_name,
        "participantName": participant_name,
        "participantToken": token.to_jwt(),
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


@app.get("/api/conversations")
@limiter.limit("30/minute")
def api_list_conversations(request: Request):  # noqa: ARG001
    return {"conversations": list_conversations()}


@app.post("/api/conversations")
@limiter.limit("30/minute")
def api_create_conversation(request: Request):  # noqa: ARG001
    return create_conversation()


@app.get("/api/conversations/{cid}")
@limiter.limit("30/minute")
def api_get_conversation(cid: str, request: Request):  # noqa: ARG001
    conv = get_conversation(cid)
    if not conv:
        return JSONResponse(status_code=404, content={"error": "conversation not found"})
    return conv


@app.delete("/api/conversations/{cid}")
@limiter.limit("30/minute")
def api_delete_conversation(cid: str, request: Request):  # noqa: ARG001
    delete_conversation(cid)
    return {"ok": True}


@app.put("/api/conversations/{cid}")
@limiter.limit("30/minute")
def api_update_conversation(cid: str, body: UpdateConversationRequest, request: Request):  # noqa: ARG001
    update_conversation_title(cid, body.title)
    return {"ok": True}


@app.post("/api/conversations/{cid}/messages")
@limiter.limit("30/minute")
def api_save_message(cid: str, body: SaveMessageRequest, request: Request):  # noqa: ARG001
    mid = save_message(
        conversation_id=cid,
        role=body.role,
        content=body.content,
        audio_url=body.audio_url,
        audio_token=body.audio_token,
        audio_pending=body.audio_pending,
        files=[f.model_dump() for f in body.files] if body.files else None,
    )
    return {"message_id": mid}


@app.put("/api/conversations/{cid}/messages/{mid}/audio")
@limiter.limit("30/minute")
def api_update_message_audio(cid: str, mid: int, body: UpdateAudioRequest, request: Request):  # noqa: ARG001
    update_message_audio(mid, body.audio_url)
    return {"ok": True}


@app.put("/api/conversations/{cid}/messages/{mid}/files/{filename}/audio")
@limiter.limit("30/minute")
def api_update_file_audio(
    cid: str,  # noqa: ARG001
    mid: int,
    filename: str,
    body: UpdateAudioRequest,
    request: Request,  # noqa: ARG001
):
    update_file_audio(mid, filename, body.audio_url)
    return {"ok": True}


@app.post("/api/chat")
@limiter.limit("10/minute")
async def api_chat(body: ChatRequest, background_tasks: BackgroundTasks, request: Request):  # noqa: ARG001
    # Separate files by mode
    context_files = [f for f in (body.files or []) if f.mode == "context"]
    read_aloud_files = [f for f in (body.files or []) if f.mode == "read_aloud"]

    user_message = body.message

    # Context files: append to user message for LLM context
    if context_files:
        file_context = "\n\n---\n".join(f"[File: {f.filename}]\n{f.content}" for f in context_files)
        if user_message.strip():
            user_message = f"{user_message}\n\nContext from uploaded files:\n{file_context}"
        else:
            user_message = f"Analyze these files:\n\n{file_context}"

    # Read-aloud files: queue TTS immediately, return tokens in SSE
    read_aloud_tokens = []
    for f in read_aloud_files:
        ra_token = str(uuid.uuid4())
        read_aloud_tokens.append({"filename": f.filename, "token": ra_token})
        queue_tts(ra_token, f.content, body.voice or "alba")
        background_tasks.add_task(generate_audio_background, ra_token)

    # Only create audio_token for LLM response TTS when voice is set
    audio_token = str(uuid.uuid4()) if body.voice else ""

    # Ensure we have a conversation
    conversation_id: str = body.conversation_id or str(uuid.uuid4())
    try:
        ensure_conversation(conversation_id)
    except Exception:
        log.warning("failed to create conversation", exc_info=True)

    # Save user message to DB
    assistant_msg_id: int = 0
    has_llm_input = bool(user_message.strip()) or bool(context_files)
    if has_llm_input and conversation_id:
        try:
            save_message(
                conversation_id=conversation_id,
                role="user",
                content=user_message,
                files=[f.model_dump() for f in context_files] if context_files else None,
            )
            amsg = save_message(
                conversation_id=conversation_id,
                role="assistant",
                content="",
                audio_token=audio_token or None,
                audio_pending=bool(audio_token),
            )
            assistant_msg_id = amsg
        except Exception:
            log.warning("failed to save messages to db", exc_info=True)

    loop = asyncio.get_event_loop()
    queue: asyncio.Queue = asyncio.Queue()

    if has_llm_input:
        def run_chat_gen():
            gen = chat_stream(
                message=user_message,
                history=body.history,
                model=body.model or settings.lang_chat_model,
                voice=body.voice,
                language=body.language or "english",
                audio_token=audio_token,
                conversation_id=conversation_id,
                assistant_msg_id=assistant_msg_id,
            )
            for item in gen:
                loop.call_soon_threadsafe(queue.put_nowait, item)
            loop.call_soon_threadsafe(queue.put_nowait, None)

        loop.run_in_executor(None, run_chat_gen)
        if body.voice:
            background_tasks.add_task(generate_audio_background, audio_token)
    elif read_aloud_files:
        loop.call_soon_threadsafe(
            queue.put_nowait,
            ("", [], {"read_aloud_only": True}),
        )
        loop.call_soon_threadsafe(queue.put_nowait, None)
    else:
        loop.call_soon_threadsafe(queue.put_nowait, None)

    async def sse():
        while True:
            item = await queue.get()
            if item is None:
                break
            _msg, history, audio = item
            if isinstance(audio, dict) and audio.get("read_aloud_only"):
                payload: dict = {"history": []}
                if read_aloud_tokens:
                    payload["read_aloud"] = read_aloud_tokens
                yield f"event: chunk\ndata: {json.dumps(payload)}\n\n"
            else:
                payload = {"history": history, "audio": audio}
                payload["conversation_id"] = conversation_id
                if read_aloud_tokens and not payload.get("read_aloud"):
                    payload["read_aloud"] = read_aloud_tokens
                yield f"event: chunk\ndata: {json.dumps(payload)}\n\n"
        yield "event: done\ndata: null\n\n"

    return StreamingResponse(sse(), media_type="text/event-stream")


@app.get("/api/audio/pending/{audio_token}")
def api_audio_pending(audio_token: str):
    """Poll endpoint for async TTS completion."""
    status = get_pending_audio(audio_token)
    return status


@app.get("/api/audio/{audio_id}")
def api_audio(audio_id: str):
    path = get_audio(audio_id)
    if not path or not os.path.exists(path):
        return JSONResponse(status_code=404, content={"error": "audio not found"})
    return FileResponse(path, media_type="audio/wav", filename=f"{audio_id}.wav")


@app.post("/api/tts")
@limiter.limit("10/minute")
async def api_tts(request: Request, text: str = "", voice: str = ""):  # noqa: ARG001
    audio_id = await generate_audio(text, voice)
    if not audio_id:
        return JSONResponse(status_code=500, content={"error": "tts failed"})
    path = get_audio(audio_id)
    if not path:
        return JSONResponse(status_code=500, content={"error": "audio not found"})
    return FileResponse(path, media_type="audio/wav")


@app.post("/api/stt")
@limiter.limit("10/minute")
async def api_stt(request: Request, file: UploadFile | None = None):  # noqa: ARG001
    """Transcribe audio via whisper server.

    Converts webm/opus to wav via ffmpeg before forwarding,
    since faster-whisper requires a format supported by soundfile.
    """
    if not file or not file.filename:
        return JSONResponse(status_code=400, content={"error": "no audio file provided"})

    audio_bytes = await file.read()
    if not audio_bytes:
        return JSONResponse(status_code=400, content={"error": "empty audio file"})

    ct = file.content_type or ""
    filename = file.filename

    # Convert webm/opus to wav so the whisper server can parse it
    if "webm" in ct or "opus" in ct or filename.endswith((".webm", ".opus")):
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-i", "pipe:0", "-f", "wav", "-ac", "1", "-ar", "16000", "pipe:1",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, err = await proc.communicate(audio_bytes)
        if proc.returncode != 0:
            log.warning("ffmpeg conversion failed: %s", err.decode(errors="replace")[:200])
            return JSONResponse(status_code=500, content={"error": "audio conversion failed"})
        audio_bytes = out
        filename = "converted.wav"
        ct = "audio/wav"

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{settings.whisper_stt_url}/audio/transcriptions",
                files={"file": (filename, audio_bytes, ct)},
                data={"response_format": "json"},
            )
            resp.raise_for_status()
            result = resp.json()
            text = result.get("text", "").strip()
            if not text:
                return JSONResponse(
                    status_code=500, content={"error": "transcription returned empty"}
                )
            return {"text": text}
    except Exception as e:
        log.warning("STT failed: %s", e)
        return JSONResponse(status_code=500, content={"error": f"transcription failed: {e}"})


@app.post("/api/upload")
@limiter.limit("10/minute")
async def api_upload(request: Request, file: UploadFile | None = None):  # noqa: ARG001
    """Upload a file (txt, pdf, md) for the LLM to read."""
    if not file:
        return JSONResponse(status_code=400, content={"error": "no file provided"})
    if not file.filename:
        return JSONResponse(status_code=400, content={"error": "no filename"})

    ext = os.path.splitext(file.filename)[1].lower()
    supported = {".txt", ".pdf", ".md", ".csv", ".json", ".yaml", ".yml", ".xml"}
    if ext not in supported:
        return JSONResponse(
            status_code=400,
            content={"error": f"unsupported file type '{ext}'. Supported: {supported}"},
        )

    content_bytes = await file.read()
    if not content_bytes:
        return JSONResponse(status_code=400, content={"error": "empty file"})

    # Extract text content
    extracted_text = extract_file_text(content_bytes, ext)
    if not extracted_text:
        return JSONResponse(status_code=400, content={"error": "could not extract text from file"})

    # Store in MinIO
    file_id = upload_to_minio(content_bytes, f"files/{uuid.uuid4().hex}_{file.filename}")

    return {
        "file_id": file_id,
        "filename": file.filename,
        "content_type": ext,
        "size": len(content_bytes),
        "content": extracted_text[:10000],  # limit context sent to LLM
    }


@app.post("/api/benchmark")
@limiter.limit("5/minute")
def api_benchmark(body: BenchmarkRequest, request: Request):  # noqa: ARG001
    results = []
    for q in body.questions:
        t0 = time.perf_counter()
        gen = chat_stream(q, [], body.model or settings.lang_chat_model, body.voice, "english", "")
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
