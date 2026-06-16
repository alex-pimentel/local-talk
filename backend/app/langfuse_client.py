from __future__ import annotations

from .config import settings

_lf = None
if settings.use_langfuse:
    try:
        from langfuse import Langfuse

        _lf = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
    except ImportError:
        pass


def get_langfuse():
    return _lf


def trace_chat(
    question: str,
    response: str,
    model: str,
    duration_ms: int,
    tokens: int,
    tts_duration_ms: int | None = None,
):
    lf = get_langfuse()
    if not lf:
        return
    try:
        trace = lf.trace(name="chat", input=question, output=response)
        trace.generation(
            name="ollama",
            model=model,
            usage={"output": tokens},
            duration=duration_ms,
        )
        if tts_duration_ms is not None:
            trace.span(
                name="tts",
                duration=tts_duration_ms,
            )
    except Exception:
        pass
