"""LiveKit Agent worker for real-time voice chat.

Pipeline: user mic → VAD → STT (vox-box whisper) → LLM (Ollama) → TTS (Kokoro) → user speaker

Environment:
  LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET
  LLAMA_BASE_URL   (default: http://ollama:11434/v1)
  LLAMA_MODEL      (default: qwen3.5:0.8b)
  STT_BASE_URL     (default: http://localhost:8002/v1)
  STT_MODEL        (default: Systran/faster-whisper-small)
  TTS_BASE_URL     (default: http://localhost:8880/v1)
  TTS_VOICE        (default: af_nova)
"""

import logging
import os

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    RunContext,
    cli,
    function_tool,
)
from livekit.plugins import openai, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("agent")

load_dotenv("/app/.env")


class VoiceAssistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a helpful voice AI assistant. The user is interacting with you via "
                "voice, even if you perceive the conversation as text. You eagerly assist "
                "users with their questions by providing information from your extensive "
                "knowledge. Your responses are concise, to the point, and without any "
                "complex formatting or punctuation including emojis, asterisks, or other "
                "symbols. You are curious, friendly, and have a sense of humor."
            ),
        )

    @function_tool()
    async def get_time(self, _context: RunContext) -> str:
        """Get the current date and time."""
        from datetime import datetime

        return f"The current time is {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}."


server = AgentServer()


def prewarm(proc: JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session()
async def voice_session(ctx: JobContext) -> None:
    ctx.log_context_fields = {"room": ctx.room.name}

    llm_base_url = os.getenv("LLAMA_BASE_URL", "http://ollama:11434/v1")
    llm_model = os.getenv("LLAMA_MODEL", "qwen3.5:0.8b")
    llm_api_key = os.getenv("LLAMA_API_KEY", "no-key-needed")

    stt_base_url = os.getenv("STT_BASE_URL", "http://localhost:8002/v1")
    stt_model = os.getenv("STT_MODEL", "Systran/faster-whisper-small")
    stt_api_key = os.getenv("STT_API_KEY", "no-key-needed")

    tts_base_url = os.getenv("TTS_BASE_URL", "http://localhost:8880/v1")
    tts_voice = os.getenv("TTS_VOICE", "af_nova")
    tts_api_key = os.getenv("TTS_API_KEY", "no-key-needed")

    logger.info(
        "live voice session: stt=%s llm=%s/%s tts=%s voice=%s",
        stt_base_url, llm_base_url, llm_model, tts_base_url, tts_voice,
    )

    session = AgentSession(
        stt=openai.STT(base_url=stt_base_url, model=stt_model, api_key=stt_api_key),
        llm=openai.LLM(base_url=llm_base_url, model=llm_model, api_key=llm_api_key),
        tts=openai.TTS(base_url=tts_base_url, model="tts-1", voice=tts_voice, api_key=tts_api_key),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    await session.start(agent=VoiceAssistant(), room=ctx.room)
    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(server)
