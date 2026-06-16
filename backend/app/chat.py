import logging
import time

import ollama

from .config import settings
from .langfuse_client import trace_chat
from .tts import generate_audio
from .utils import flatten_content, format_content

log = logging.getLogger("localtalk")

_client = ollama.Client(host=settings.ollama_host, timeout=settings.ollama_timeout)

SUPPORTED_LANGUAGES = {
    "english": "Always respond in English.",
    "portuguese": "Always respond in Portuguese.",
    "spanish": "Always respond in Spanish.",
    "french": "Always respond in French.",
    "german": "Always respond in German.",
}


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
):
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
        stream = _client.chat(model=model, messages=messages, stream=True)
    except Exception as e:
        history[-1]["content"] = format_content(f"**Error:** {e}")
        yield ("", history, None)
        return

    full = ""
    t0 = time.perf_counter()
    try:
        for chunk in stream:
            content = chunk.message.content or ""
            if content:
                full += content
                history[-1]["content"] = format_content(full)
                yield ("", history, None)
    except Exception as e:
        log.warning("stream interrupted: %s", e)

    dt = int((time.perf_counter() - t0) * 1000)
    tokens = len(full.split())

    tts_dt = None
    audio_path = None
    if full.strip():
        t1 = time.perf_counter()
        audio_path = generate_audio(full, voice)
        tts_dt = int((time.perf_counter() - t1) * 1000)

    trace_chat(message, full, model, dt, tokens, tts_dt)
    yield ("", history, {"path": audio_path} if audio_path else None)
