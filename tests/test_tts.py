"""
Tests for the offline TTS module (Pocket TTS).

Requires: torch + pocket-tts installed.
If not available, generate_audio returns None (tests adapt).
"""

import os

from app.tts import generate_audio, list_voices


def test_list_voices():
    voices = list_voices()
    assert len(voices) > 0
    assert "alba" in voices


def test_generate_audio_empty():
    assert generate_audio("") is None
    assert generate_audio("   ") is None


def test_generate_audio_short():
    path = generate_audio("hello world")
    if path:
        assert os.path.exists(path)
        assert path.endswith(".wav")
        os.unlink(path)


def test_generate_audio_long():
    path = generate_audio("A" * 500)
    if path:
        assert os.path.exists(path)
        os.unlink(path)
