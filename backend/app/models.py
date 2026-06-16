from pydantic import BaseModel


class FileAttachment(BaseModel):
    filename: str
    content: str  # extracted text, truncated to 10k chars
    content_type: str
    mode: str = "context"  # "context" (send to LLM) or "read_aloud" (send to TTS only)


class ChatRequest(BaseModel):
    message: str
    history: list = []
    model: str = ""
    voice: str = ""
    language: str = "english"
    files: list[FileAttachment] = []
    conversation_id: str = ""


class UpdateAudioRequest(BaseModel):
    audio_url: str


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


class SaveMessageRequest(BaseModel):
    role: str
    content: str = ""
    audio_url: str | None = None
    audio_token: str | None = None
    audio_pending: bool = False
    files: list[FileAttachment] = []


class UpdateConversationRequest(BaseModel):
    title: str
