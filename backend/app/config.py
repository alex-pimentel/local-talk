"""
Application configuration using Pydantic Settings.
All values can be overridden via environment variables.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Ollama
    ollama_host: str = "http://ollama:11434"
    lang_chat_model: str = "qwen3.5:0.8b"
    ollama_timeout: int = 120

    # TTS
    tts_voice: str = ""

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

    model_config = {"env_prefix": "", "case_sensitive": False}


settings = Settings()
