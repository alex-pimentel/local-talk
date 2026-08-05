"""
Application configuration using Pydantic Settings.
All values can be overridden via environment variables.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Ollama
    ollama_host: str = "http://ollama:11434"
    lang_chat_model: str = "qwen2.5:0.5b"
    ollama_timeout: int = 120

    # TTS
    tts_voice: str = ""

    # STT
    stt_model: str = "whisper-large-v3"

    # Langfuse (optional)
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://langfuse:3000"

    @property
    def use_langfuse(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)

    # MinIO (S3-compatible storage)
    minio_endpoint: str = "http://minio:9000"
    minio_access_key: str = "admin"
    minio_secret_key: str = "password123"
    minio_bucket: str = "localtalk-audio"

    # LiveKit (real-time voice chat)
    livekit_url: str = "ws://livekit-server:7880"
    livekit_api_key: str = "devkey"
    livekit_api_secret: str = "secret"

    # Kokoro TTS (replaces Pocket TTS)
    kokoro_tts_url: str = "http://livekit-agent:8880/v1"

    # Vox-Box Whisper STT (replaces Ollama whisper)
    whisper_stt_url: str = "http://livekit-agent:8002/v1"

    model_config = {"env_prefix": "", "case_sensitive": False}


settings = Settings()
