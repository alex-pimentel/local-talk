"""
Tests for the TTS module (Kokoro HTTP client).

Requires: livekit-agent container running with Kokoro server.
Without it, generate_audio returns None (tests adapt).
"""

import os

from app.minio_client import get_audio
from app.tts import generate_audio, list_voices


def test_list_voices():
    voices = list_voices()
    assert len(voices) > 0
    assert "af_nova" in voices


async def test_generate_audio_empty():
    assert await generate_audio("") is None
    assert await generate_audio("   ") is None


async def test_generate_audio_short():
    audio_id = await generate_audio("hello world")
    if audio_id:
        path = get_audio(audio_id)
        assert path and os.path.exists(path)
        os.unlink(path)


async def test_generate_audio_long():
    audio_id = await generate_audio("A" * 500)
    if audio_id:
        path = get_audio(audio_id)
        assert path and os.path.exists(path)
        os.unlink(path)
