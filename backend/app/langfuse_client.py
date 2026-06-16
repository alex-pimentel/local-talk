from __future__ import annotations

from .config import LANGFUSE_HOST, LANGFUSE_PK, LANGFUSE_SK, USE_LANGFUSE

_lf = None
if USE_LANGFUSE:
    try:
        from langfuse import Langfuse

        _lf = Langfuse(
            public_key=LANGFUSE_PK,
            secret_key=LANGFUSE_SK,
            host=LANGFUSE_HOST,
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
