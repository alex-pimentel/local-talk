"""Entry point for the livekit-agent container.

Starts three services as asyncio subprocesses:
  1. Kokoro TTS server           (port 8880)
  2. Vox-Box Whisper STT server  (port 8002)
  3. LiveKit Agent worker        (no port)
"""

import asyncio
import logging
import os
import signal
import sys

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger("entrypoint")


async def run_subprocess(name: str, argv: list[str], env: dict[str, str] | None = None):
    logger.info("[%s] starting: %s", name, " ".join(argv))
    proc = await asyncio.create_subprocess_exec(
        *argv,
        env={**os.environ, **(env or {})},
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    async def pump(stream, level):
        while True:
            line = await stream.readline()
            if not line:
                break
            logger.log(level, "[%s] %s", name, line.decode(errors="replace").rstrip())

    asyncio.create_task(pump(proc.stdout, logging.INFO))
    asyncio.create_task(pump(proc.stderr, logging.WARNING))
    return proc


async def main():
    py = sys.executable

    services = [
        run_subprocess(
            "kokoro",
            [py, "-m", "uvicorn", "kokoro_server:app", "--host", "0.0.0.0", "--port", "8880"],
        ),
        run_subprocess(
            "whisper",
            [py, "-m", "uvicorn", "whisper_server:app", "--host", "0.0.0.0", "--port", "8002"],
        ),
        run_subprocess(
            "agent",
            [py, "agent.py", "start"],
        ),
    ]

    procs = await asyncio.gather(*services)

    stop_event = asyncio.Event()

    def handle_signal(signum):
        logger.info("received signal %s", signal.Signals(signum).name)
        stop_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        from contextlib import suppress
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, handle_signal, sig)

    await stop_event.wait()

    for name, proc in zip(["kokoro", "whisper", "agent"], procs, strict=False):
        if proc.returncode is None:
            logger.info("[%s] terminating", name)
            proc.terminate()

    for name, proc in zip(["kokoro", "whisper", "agent"], procs, strict=False):
        try:
            await asyncio.wait_for(proc.wait(), timeout=5)
        except TimeoutError:
            logger.warning("[%s] killing", name)
            proc.kill()
            await proc.wait()


if __name__ == "__main__":
    asyncio.run(main())
