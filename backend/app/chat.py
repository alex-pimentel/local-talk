import logging
import time

import ollama

from .config import LANG_CHAT_MODEL, OLLAMA_HOST, OLLAMA_TIMEOUT
from .langfuse_client import trace_chat
from .tts import generate_audio

log = logging.getLogger("localtalk")

_client = ollama.Client(host=OLLAMA_HOST, timeout=OLLAMA_TIMEOUT)


def list_models() -> list[str]:
    try:
        resp = _client.list()
        return [m.model for m in resp["models"]]
    except Exception as e:
        log.warning("erro listando modelos: %s", e)
        return [LANG_CHAT_MODEL]


def chat_stream(message: str, history: list, model: str = "", voice: str = ""):
    model = model or LANG_CHAT_MODEL

    messages = []
    for msg in history:
        messages.append(
            {
                "role": msg.get("role", "user"),
                "content": _flatten(msg.get("content", "")),
            }
        )
    messages.append({"role": "user", "content": message})

    history.append({"role": "user", "content": _fmt(message)})
    history.append({"role": "assistant", "content": _fmt("")})

    try:
        stream = _client.chat(model=model, messages=messages, stream=True)
    except Exception as e:
        history[-1]["content"] = _fmt(f"\u26a0\ufe0f **Erro:** {e}")
        yield ("", history, None)
        return

    full = ""
    t0 = time.perf_counter()
    try:
        for chunk in stream:
            content = chunk.message.content or ""
            if content:
                full += content
                history[-1]["content"] = _fmt(full)
                yield ("", history, None)
    except Exception as e:
        log.warning("stream interrompido: %s", e)

    dt = int((time.perf_counter() - t0) * 1000)
    tokens = len(full.split())

    # tts
    tts_dt = None
    audio_path = None
    if full.strip():
        t1 = time.perf_counter()
        audio_path = generate_audio(full, voice)
        tts_dt = int((time.perf_counter() - t1) * 1000)

    trace_chat(message, full, model, dt, tokens, tts_dt)
    yield ("", history, {"path": audio_path} if audio_path else None)


def _fmt(text: str) -> list:
    return [{"text": text, "type": "text"}]


def _flatten(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content or "")
