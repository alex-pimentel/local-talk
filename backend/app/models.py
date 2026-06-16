from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    history: list = []
    model: str = ""
    voice: str = ""
    language: str = "english"


class TTSRequest(BaseModel):
    text: str
    voice: str = ""


class BenchmarkRequest(BaseModel):
    questions: list[str]
    model: str = ""
    voice: str = ""


class BenchmarkResult(BaseModel):
    question: str
    response: str
    tokens: int
    duration_s: float
    tts_duration_s: float | None = None
    tokens_per_second: float
