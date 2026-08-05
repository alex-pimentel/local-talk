"""
TTS module using Kokoro (HTTP client).

Kokoro runs as a separate uvicorn server in the livekit-agent container
at ``config.settings.kokoro_tts_url``.  This module calls it via the
OpenAI-compatible ``/v1/audio/speech`` endpoint.

Fallback: if Kokoro is unreachable, returns None (the caller handles it).
"""

import logging
import tempfile

import httpx

from .config import settings
from .minio_client import get_audio, upload_audio

log = logging.getLogger("localtalk")

_KOKORO_VOICES = [
    "af_nova",
    "af_bella",
    "af_sky",
    "am_adam",
    "am_liam",
    "bf_emma",
    "bm_george",
    "af_nicole",
    "af_sarah",
]

_tts_cache: dict[str, str | None] = {}
_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=60.0)
    return _client


def list_voices() -> list[str]:
    return list(_KOKORO_VOICES)


def _make_cache_key(text: str, voice: str) -> str:
    return f"{voice}:{text}"


async def _generate_audio_async(text: str, voice: str = "") -> str | None:
    if not text.strip():
        return None

    voice = voice or "af_nova"
    cache_key = _make_cache_key(text, voice)

    cached = _tts_cache.get(cache_key)
    if cached is not None:
        if get_audio(cached):
            log.info("TTS cache hit for key=%s", cache_key[:60])
            return cached
        _tts_cache.pop(cache_key, None)

    client = _get_client()
    url = f"{settings.kokoro_tts_url}/audio/speech"

    try:
        resp = await client.post(
            url,
            json={
                "model": "kokoro",
                "input": text,
                "voice": voice,
                "response_format": "wav",
            },
        )
        resp.raise_for_status()
    except Exception as e:
        log.warning("Kokoro TTS request failed: %s", e)
        return None

    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
        f.write(resp.content)
        tmp_path = f.name

    audio_id = upload_audio(tmp_path)
    import os
    os.unlink(tmp_path)

    if audio_id:
        _tts_cache[cache_key] = audio_id

    return audio_id


async def generate_audio(text: str, voice: str = "") -> str | None:
    """Generate TTS audio via Kokoro HTTP API."""
    return await _generate_audio_async(text, voice)


def clear_cache():
    _tts_cache.clear()
