"""AI/ML boundary. The backend only transports and validates; analysis lives in the AI service."""
from typing import Protocol
import httpx
from pydantic import BaseModel, Field
from .config import get_settings

class Analysis(BaseModel):
    transcript: str
    overall_score: float = Field(ge=0, le=100)
    fluency_score: float = Field(ge=0, le=100)
    pace_wpm: float = Field(ge=0)
    filler_word_count: int = Field(ge=0)
    suggestions: list[str] = []
    is_mock: bool = False

class AIService(Protocol):
    def analyze(self, audio: bytes, content_type: str) -> Analysis: ...

class MockAI:
    def analyze(self, audio, content_type):
        return Analysis(transcript="Mock transcript", overall_score=75, fluency_score=70,
                        pace_wpm=130, filler_word_count=3, suggestions=["Mock suggestion"], is_mock=True)

class HttpAI:
    def __init__(self, url: str, timeout: float):
        self.url, self.timeout = url.rstrip("/"), timeout

    def analyze(self, audio, content_type):
        r = httpx.post(f"{self.url}/analyze", files={"audio": ("audio", audio, content_type)},
                       timeout=self.timeout)
        r.raise_for_status()
        return Analysis.model_validate(r.json())

def get_ai() -> AIService:
    s = get_settings()
    return HttpAI(s.ai_service_url, s.ai_timeout) if s.ai_service_url else MockAI()
