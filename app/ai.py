"""AI/ML boundary. The backend only transports, validates, and maps; analysis lives in ai_engine."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol
import httpx
from pydantic import BaseModel, Field
from ai_engine import (
    AIEngineConfig,
    CommunicationAnalysisPipeline,
    ConversationService,
)
from ai_engine.schemas import CommunicationAnalysisReport
from ai_engine.services.speech_to_text import STTProvider
from .config import get_settings

CONTENT_TYPE_EXTENSIONS: dict[str, str] = {
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/mpeg": "mp3",
    "audio/mp4": "m4a",
    "audio/x-m4a": "m4a",
    "audio/flac": "flac",
    "audio/ogg": "ogg",
    "audio/webm": "webm",
}


class Analysis(BaseModel):
    transcript: str
    overall_score: float = Field(ge=0, le=100)
    fluency_score: float | None = Field(default=None, ge=0, le=100)
    pace_wpm: float | None = Field(default=None, ge=0)
    filler_word_count: int = Field(ge=0)
    suggestions: list[str] = []
    is_mock: bool = False
    # Extended fields mapped from ai_engine.CommunicationAnalysisReport (all optional for compatibility)
    grammar_score: float | None = Field(default=None, ge=0, le=100)
    vocabulary_score: float | None = Field(default=None, ge=0, le=100)
    feedback: str | None = None
    strengths: list[str] = []
    areas_for_improvement: list[str] = []
    recommended_exercises: list[dict[str, Any]] = []
    corrections: list[dict[str, Any]] = []
    provider: str | None = None
    is_empty: bool = False
    warnings: list[str] = []
    data_completeness: str | None = None
    caveat: str | None = None
    details: dict[str, Any] | None = None


class AIService(Protocol):
    def analyze(self, audio: bytes, content_type: str, filename: str | None = None) -> Analysis: ...
    def analyze_text(self, text: str, duration_seconds: float | None = None) -> Analysis: ...


def _resolve_audio_filename(filename: str | None, content_type: str) -> str:
    """Ensure STT receives a filename carrying a supported audio extension."""
    ext = CONTENT_TYPE_EXTENSIONS.get(content_type.lower().split(";")[0].strip(), "")
    if filename and filename.strip():
        clean = Path(filename.strip()).name
        if Path(clean).suffix:
            return clean
        if ext:
            return f"{clean}.{ext}"
        return clean
    return f"audio.{ext}" if ext else "audio"


def _build_corrections(report: CommunicationAnalysisReport) -> list[dict[str, Any]]:
    """Map grammar issues and vocabulary upgrades into a unified corrections list."""
    corrections: list[dict[str, Any]] = []
    if report.grammar_details:
        for idx, issue in enumerate(report.grammar_details.issues, start=1):
            corrections.append(
                {
                    "id": f"grammar-{idx}",
                    "category": "grammar",
                    "original": issue.original_text,
                    "suggested": issue.suggestion,
                    "explanation": issue.explanation,
                    "severity": "warning" if issue.severity in ("medium", "high") else "info",
                }
            )
    if report.vocabulary_details:
        for idx, suggestion in enumerate(report.vocabulary_details.word_suggestions, start=1):
            corrections.append(
                {
                    "id": f"vocab-{idx}",
                    "category": "vocabulary",
                    "original": suggestion.original,
                    "suggested": ", ".join(suggestion.alternatives[:3]),
                    "explanation": suggestion.reason,
                    "severity": "info",
                }
            )
    return corrections


def map_report_to_analysis(report: CommunicationAnalysisReport) -> Analysis:
    """Map an ``ai_engine.CommunicationAnalysisReport`` into the backend ``Analysis`` schema.

    Preserves nullable ``fluency_score`` and ``pace_wpm`` without fabricating values,
    and sets ``is_mock=True`` whenever a mock STT provider generated the transcript.
    """
    transcription = report.transcription_details
    provider = transcription.provider if transcription is not None else "text_pipeline"
    is_mock = provider == "mock"
    is_empty = transcription.is_empty if transcription is not None else not bool(report.transcription.strip())
    warnings = list(transcription.warnings) if transcription is not None else []

    feedback_details = report.feedback_details
    strengths = list(feedback_details.strengths) if feedback_details else []
    areas_for_improvement = list(feedback_details.areas_for_improvement) if feedback_details else []
    recommended_exercises = (
        [ex.to_dict() for ex in feedback_details.recommended_exercises] if feedback_details else []
    )
    suggestions = list(areas_for_improvement)
    if not suggestions and report.feedback:
        suggestions = [report.feedback]

    fluency_details = report.fluency_details
    data_completeness = fluency_details.data_completeness if fluency_details else None
    caveat = (
        fluency_details.caveat
        if fluency_details
        else (feedback_details.caveat if feedback_details else None)
    )

    details: dict[str, Any] = {}
    if transcription is not None:
        details["transcription_details"] = transcription.to_dict()
    if report.grammar_details is not None:
        details["grammar_details"] = report.grammar_details.to_dict()
    if report.vocabulary_details is not None:
        details["vocabulary_details"] = report.vocabulary_details.to_dict()
    if fluency_details is not None:
        details["fluency_details"] = fluency_details.to_dict()
    if feedback_details is not None:
        details["feedback_details"] = feedback_details.to_dict()

    return Analysis(
        transcript=report.transcription,
        overall_score=report.overall_score,
        fluency_score=report.fluency_score,
        pace_wpm=report.speaking_speed,
        filler_word_count=report.filler_words,
        suggestions=suggestions,
        is_mock=is_mock,
        grammar_score=report.grammar_score,
        vocabulary_score=report.vocabulary_score,
        feedback=report.feedback,
        strengths=strengths,
        areas_for_improvement=areas_for_improvement,
        recommended_exercises=recommended_exercises,
        corrections=_build_corrections(report),
        provider=provider,
        is_empty=is_empty,
        warnings=warnings,
        data_completeness=data_completeness,
        caveat=caveat,
        details=details or None,
    )


class MockAI:
    """Explicit development/testing mock adapter. Never used silently on errors."""

    def analyze(self, audio: bytes, content_type: str, filename: str | None = None) -> Analysis:
        return Analysis(
            transcript="Mock transcript",
            overall_score=75,
            fluency_score=70,
            pace_wpm=130,
            filler_word_count=3,
            suggestions=["Mock suggestion"],
            is_mock=True,
            provider="mock",
        )

    def analyze_text(self, text: str, duration_seconds: float | None = None) -> Analysis:
        return Analysis(
            transcript=text,
            overall_score=75,
            fluency_score=70 if duration_seconds else None,
            pace_wpm=None,
            filler_word_count=0,
            suggestions=["Mock suggestion"],
            is_mock=True,
            provider="mock",
        )


class HttpAI:
    """Optional external HTTP AI service adapter (enabled when AI_MODE=http or AI_SERVICE_URL is set)."""

    def __init__(self, url: str, timeout: float):
        self.url, self.timeout = url.rstrip("/"), timeout

    def analyze(self, audio: bytes, content_type: str, filename: str | None = None) -> Analysis:
        resolved = _resolve_audio_filename(filename, content_type)
        r = httpx.post(
            f"{self.url}/analyze",
            files={"audio": (resolved, audio, content_type)},
            timeout=self.timeout,
        )
        r.raise_for_status()
        return Analysis.model_validate(r.json())

    def analyze_text(self, text: str, duration_seconds: float | None = None) -> Analysis:
        payload: dict[str, Any] = {"text": text}
        if duration_seconds is not None:
            payload["duration_seconds"] = duration_seconds
        r = httpx.post(f"{self.url}/analyze-text", json=payload, timeout=self.timeout)
        r.raise_for_status()
        return Analysis.model_validate(r.json())


class LocalPipelineAI:
    """In-process adapter wrapping ``ai_engine.CommunicationAnalysisPipeline``.

    Lazy-initializes the pipeline on first call so FastAPI startup stays fast
    and does not load STT model weights until transcription is requested.
    """

    def __init__(
        self,
        config: AIEngineConfig | None = None,
        stt_provider: STTProvider | None = None,
        max_audio_bytes: int | None = None,
    ) -> None:
        self._explicit_config = config
        self._stt_provider = stt_provider
        self._max_audio_bytes = max_audio_bytes
        self._pipeline: CommunicationAnalysisPipeline | None = None

    def _get_pipeline(self) -> CommunicationAnalysisPipeline:
        if self._pipeline is None:
            base_config = self._explicit_config or AIEngineConfig.from_env()
            if self._max_audio_bytes is not None:
                stt_cfg = replace(
                    base_config.stt,
                    max_audio_size_mb=self._max_audio_bytes / (1024 * 1024),
                )
                base_config = replace(base_config, stt=stt_cfg)
            self._pipeline = CommunicationAnalysisPipeline(
                config=base_config,
                stt_provider=self._stt_provider,
            )
        return self._pipeline

    def analyze(self, audio: bytes, content_type: str, filename: str | None = None) -> Analysis:
        resolved = _resolve_audio_filename(filename, content_type)
        report = self._get_pipeline().analyze_audio_bytes(
            audio_bytes=audio,
            filename=resolved,
        )
        return map_report_to_analysis(report)

    def analyze_text(self, text: str, duration_seconds: float | None = None) -> Analysis:
        report = self._get_pipeline().analyze_text(
            text=text,
            duration_seconds=duration_seconds,
        )
        return map_report_to_analysis(report)


@lru_cache
def _cached_local_ai(max_audio_bytes: int) -> LocalPipelineAI:
    return LocalPipelineAI(max_audio_bytes=max_audio_bytes)


@lru_cache
def get_conversation_service() -> ConversationService:
    """Return a cached in-process ``ConversationService`` configured from env."""
    return ConversationService(config=AIEngineConfig.from_env().llm)


def get_ai() -> AIService:
    """Resolve the active AI service based on ``AI_MODE`` and ``AI_SERVICE_URL``.

    - ``mock``: explicit dev/test mock adapter (forbidden in production)
    - ``http``: external HTTP AI microservice (requires ``AI_SERVICE_URL``)
    - ``local``: in-process ``CommunicationAnalysisPipeline``
    - ``auto`` (default): ``HttpAI`` if ``AI_SERVICE_URL`` is set, else ``LocalPipelineAI``
    """
    s = get_settings()
    if s.ai_mode == "mock":
        return MockAI()
    if s.ai_mode == "http":
        if not s.ai_service_url:
            raise ValueError("AI_SERVICE_URL is required when AI_MODE=http")
        return HttpAI(s.ai_service_url, s.ai_timeout)
    if s.ai_mode == "local":
        return _cached_local_ai(s.max_audio_bytes)
    if s.ai_service_url:
        return HttpAI(s.ai_service_url, s.ai_timeout)
    return _cached_local_ai(s.max_audio_bytes)
