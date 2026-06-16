"""
TTS module using Pocket TTS (kyutai) — 100% local, CPU, offline.
https://huggingface.co/kyutai/pocket-tts
"""

import logging
import os
import tempfile

from .minio_client import get_audio, upload_audio

log = logging.getLogger("localtalk")

_BUILTIN_VOICES = [
    "alba",
    "marius",
    "javert",
    "jean",
    "fantine",
    "cosette",
    "eponine",
    "azelma",
]

_model = None
_tts_cache: dict[str, str | None] = {}


def _get_model():
    global _model
    if _model is None:
        log.info("loading Pocket TTS (first run downloads checkpoint)...")
        from pocket_tts import TTSModel

        _model = TTSModel.load_model()
        log.info("Pocket TTS ready — sample_rate=%d", _model.sample_rate)
    return _model


def list_voices() -> list[str]:
    return list(_BUILTIN_VOICES)


def _make_cache_key(text: str, voice: str) -> str:
    return f"{voice}:{text}"


def generate_audio(text: str, voice: str = "") -> str | None:
    if not text.strip():
        return None

    voice = voice or "alba"
    cache_key = _make_cache_key(text, voice)

    cached = _tts_cache.get(cache_key)
    if cached is not None:
        if get_audio(cached):
            log.info("TTS cache hit for key=%s", cache_key[:60])
            return cached
        _tts_cache.pop(cache_key, None)

    try:
        model = _get_model()
    except Exception as e:
        log.warning("error loading Pocket TTS: %s", e)
        return None

    try:
        if voice in _BUILTIN_VOICES or os.path.isfile(voice):
            voice_state = model.get_state_for_audio_prompt(voice)
        else:
            log.warning("voice '%s' not found, using 'alba'", voice)
            voice_state = model.get_state_for_audio_prompt("alba")

        audio = model.generate_audio(voice_state, text)

        import scipy.io.wavfile

        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
            scipy.io.wavfile.write(f.name, model.sample_rate, audio.numpy())
            audio_id = upload_audio(f.name)
            os.unlink(f.name)

            if audio_id:
                _tts_cache[cache_key] = audio_id

            return audio_id

    except Exception as e:
        log.warning("Pocket TTS error: %s", e)
        return None


def clear_cache():
    _tts_cache.clear()
