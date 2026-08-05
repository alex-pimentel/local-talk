import json
import logging
import time

import ollama

from .config import settings
from .db import update_message_content
from .langfuse_client import trace_chat
from .metrics import LLM_TOKENS, TTS_LATENCY
from .tts import generate_audio
from .utils import flatten_content, format_content

log = logging.getLogger("localtalk")

# reasoning log file — structured JSON lines for downstream analytics
_reasoning_log = logging.getLogger("localtalk.reasoning")
_reasoning_log.setLevel(logging.INFO)
try:
    _rlh = logging.FileHandler("/data/reasoning.jsonl")
    _rlh.setFormatter(logging.Formatter("%(message)s"))
    _reasoning_log.addHandler(_rlh)
except OSError:
    pass  # /data may not exist outside Docker

_client = ollama.Client(host=settings.ollama_host, timeout=settings.ollama_timeout)

SUPPORTED_LANGUAGES = {
    "english": "Always respond in English.",
    "portuguese": "Always respond in Portuguese.",
    "spanish": "Always respond in Spanish.",
    "french": "Always respond in French.",
    "german": "Always respond in German.",
}

# In-memory store for async TTS results: token -> audio_id or None
_pending_audio: dict[str, str | None] = {}


def list_models() -> list[str]:
    try:
        resp = _client.list()
        return [m.model for m in resp["models"]]
    except Exception as e:
        log.warning("error listing models: %s", e)
        return [settings.lang_chat_model]


def chat_stream(
    message: str,
    history: list,
    model: str = "",
    voice: str = "",
    language: str = "english",
    audio_token: str = "",
    conversation_id: str = "",
    assistant_msg_id: int = 0,
):
    """Stream LLM response via SSE. Yields (msg, history, audio_dict)."""
    model = model or settings.lang_chat_model

    messages = []
    lang_instruction = SUPPORTED_LANGUAGES.get(language, SUPPORTED_LANGUAGES["english"])
    messages.append({"role": "system", "content": lang_instruction})

    for msg in history:
        messages.append(
            {
                "role": msg.get("role", "user"),
                "content": flatten_content(msg.get("content", "")),
            }
        )
    messages.append({"role": "user", "content": message})

    history.append({"role": "user", "content": format_content(message)})
    history.append({"role": "assistant", "content": format_content("")})

    try:
        stream = _client.chat(
            model=model,
            messages=messages,
            stream=True,
            options={"num_predict": 512, "stop": ["<|im_end|>", "<|end|>"]},
        )
    except Exception as e:
        history[-1]["content"] = format_content(f"**Error:** {e}")
        yield ("", history, {"error": str(e)})
        return

    full = ""
    thinking_log: list[str] = []
    t0 = time.perf_counter()
    try:
        for chunk in stream:
            if chunk.message.thinking:
                thinking_log.append(chunk.message.thinking)
                if len(thinking_log) <= 3:
                    log.info("reasoning: %s", chunk.message.thinking[-120:])
            content = chunk.message.content or ""
            if content:
                full += content
                history[-1]["content"] = format_content(full)
                yield ("", history, None)
    except Exception as e:
        log.warning("stream interrupted: %s", e)

    dt = int((time.perf_counter() - t0) * 1000)
    tokens = len(full.split())
    LLM_TOKENS.labels(model=model).inc(tokens)

    if thinking_log:
        _reasoning_log.info(
            json.dumps({
                "model": model,
                "duration_ms": dt,
                "output_tokens": tokens,
                "thinking_blocks": len(thinking_log),
                "thinking_preview": thinking_log[0][:200] if thinking_log else "",
            })
        )

    # Persist assistant message content to DB
    if conversation_id and assistant_msg_id:
        try:
            update_message_content(assistant_msg_id, full)
        except Exception:
            log.warning("failed to persist assistant message", exc_info=True)

    # Store text for background TTS (only when voice is set)
    if full.strip() and audio_token and voice:
        _pending_audio[audio_token] = None
        _pending_audio[audio_token + "_text"] = full
        _pending_audio[audio_token + "_voice"] = voice
        yield (
            "",
            history,
            {"token": audio_token, "pending": True, "assistant_msg_id": assistant_msg_id},
        )
    else:
        yield ("", history, None)

    trace_chat(message, full, model, dt, tokens, None)


async def generate_audio_background(audio_token: str):
    """Background task: generate TTS and store result."""
    text = _pending_audio.pop(audio_token + "_text", None)
    voice = _pending_audio.pop(audio_token + "_voice", "af_nova")
    if not text or not text.strip() or not voice:
        _pending_audio[audio_token] = None
        return

    t1 = time.perf_counter()
    audio_id = await generate_audio(text, voice)
    tts_dt = time.perf_counter() - t1
    TTS_LATENCY.observe(tts_dt)
    log.info("background TTS done in %dms for token=%s", int(tts_dt * 1000), audio_token)

    _pending_audio[audio_token] = audio_id


def queue_tts(audio_token: str, text: str, voice: str = "af_nova"):
    """Register text for async TTS generation. Called before background task."""
    _pending_audio[audio_token] = None
    _pending_audio[audio_token + "_text"] = text
    _pending_audio[audio_token + "_voice"] = voice


def get_pending_audio(audio_token: str) -> dict:
    """Check async TTS status. Returns {ready: bool, audio_id: str | None}."""
    audio_id = _pending_audio.get(audio_token)
    if audio_id is None and audio_token in _pending_audio:
        return {"ready": False, "audio_id": None}
    if audio_id:
        _pending_audio.pop(audio_token, None)
        return {"ready": True, "audio_id": audio_id}
    return {"ready": False, "audio_id": None}
