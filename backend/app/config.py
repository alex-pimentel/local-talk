import logging
import os

log = logging.getLogger("localtalk")

# Ollama — default aponta para o container, mas pode ser sobrescrito via env
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://ollama:11434")
LANG_CHAT_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:0.8b")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))

# TTS
LANG_TTS_VOICE = os.getenv("TTS_VOICE", "")

# Langfuse (opcional)
LANGFUSE_PK = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SK = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "http://langfuse:3000")
USE_LANGFUSE = bool(LANGFUSE_PK and LANGFUSE_SK)
