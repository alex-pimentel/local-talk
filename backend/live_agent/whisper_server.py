"""OpenAI-compatible STT server backed by ``vox-box`` (Whisper).

Endpoints:
  - POST /v1/audio/transcriptions  → transcribed text
  - GET  /v1/models                → list of one model
  - GET  /health                   → readiness probe
"""

from __future__ import annotations

import logging
import os
import tempfile
import time
from contextlib import asynccontextmanager

import soundfile as sf
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse

logger = logging.getLogger("whisper-stt")
logging.basicConfig(level=logging.INFO)

MODEL_ID = os.getenv("STT_MODEL", "Systran/faster-whisper-small")
HF_REPO = os.getenv("VOXBOX_HF_REPO_ID", "Systran/faster-whisper-small")
DEVICE = os.getenv("VOXBOX_DEVICE", "cpu")

_pipe = None


def _load_model() -> None:
    global _pipe
    logger.info("loading whisper model: %s (device=%s)", HF_REPO, DEVICE)
    from faster_whisper.transcribe import WhisperModel

    _pipe = WhisperModel(HF_REPO, device=DEVICE)
    logger.info("whisper model ready")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _load_model()
    yield


app = FastAPI(title="Whisper STT Server", lifespan=lifespan)


@app.post("/v1/audio/transcriptions")
async def transcribe(request: Request):
    if _pipe is None:
        raise HTTPException(status_code=503, detail="model not loaded")

    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" not in content_type:
        raise HTTPException(status_code=400, detail="expected multipart/form-data")

    form = await request.form()
    file = form.get("file")
    if not file:
        raise HTTPException(status_code=400, detail="no file provided")

    response_format = form.get("response_format", "json")
    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="empty audio file")

    suffix = os.path.splitext(file.filename or "audio.wav")[1] or ".wav"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        data, sr = sf.read(tmp_path, dtype="float32")
        if data.ndim > 1:
            data = data.mean(axis=1)
    except Exception as e:
        os.unlink(tmp_path)
        raise HTTPException(status_code=400, detail=f"failed to read audio: {e}") from e

    os.unlink(tmp_path)

    try:
        segments, _ = _pipe.transcribe(data, language="en")
        text = " ".join(seg.text for seg in segments).strip()
    except Exception as e:
        logger.exception("transcription failed")
        raise HTTPException(status_code=500, detail=f"transcription failed: {e}") from e

    if response_format == "text":
        return PlainTextResponse(content=text)

    return JSONResponse(content={"text": text})


@app.get("/v1/models")
async def list_models() -> JSONResponse:
    return JSONResponse(
        {
            "object": "list",
            "data": [
                {
                    "id": MODEL_ID,
                    "object": "model",
                    "created": int(time.time()),
                    "owned_by": "faster-whisper",
                }
            ],
        }
    )


@app.get("/health")
async def health() -> dict[str, object]:
    return {"status": "ok", "model_loaded": _pipe is not None}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8002)
    args = parser.parse_args()

    uvicorn.run(app, host=args.host, port=args.port)
