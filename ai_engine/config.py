"""Environment-driven configuration for the CommuniqAI AI/ML engine.

No secrets, API keys, or credentials are hardcoded here. All sensitive values
are loaded from environment variables (or passed explicitly by the caller).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _parse_csv(value: str | None, default: tuple[str, ...]) -> tuple[str, ...]:
    if not value:
        return default
    items = tuple(item.strip().lower().lstrip(".") for item in value.split(",") if item.strip())
    return items or default


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    return int(value.strip())


def _parse_float(value: str | None, default: float) -> float:
    if value is None or not value.strip():
        return default
    return float(value.strip())


@dataclass(frozen=True)
class STTConfig:
    """Configuration for the Speech-to-Text service."""

    provider: str = "faster_whisper"
    whisper_model_size: str = "base"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    language: str = "en"
    max_audio_size_mb: float = 25.0
    max_audio_duration_seconds: float = 600.0
    allowed_formats: tuple[str, ...] = ("wav", "mp3", "m4a", "flac", "ogg", "webm")
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_stt_model: str = "whisper-1"
    deepgram_api_key: str | None = None
    deepgram_model: str = "nova-3"
    request_timeout_seconds: int = 60

    @classmethod
    def from_env(cls) -> "STTConfig":
        """Build an ``STTConfig`` instance from environment variables."""
        return cls(
            provider=os.getenv("STT_PROVIDER", "faster_whisper").strip().lower(),
            whisper_model_size=os.getenv("WHISPER_MODEL_SIZE", "base").strip(),
            whisper_device=os.getenv("WHISPER_DEVICE", "cpu").strip(),
            whisper_compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8").strip(),
            language=os.getenv("STT_LANGUAGE", "en").strip().lower(),
            max_audio_size_mb=_parse_float(os.getenv("STT_MAX_AUDIO_SIZE_MB"), 25.0),
            max_audio_duration_seconds=_parse_float(
                os.getenv("STT_MAX_AUDIO_DURATION_SECONDS"), 600.0
            ),
            allowed_formats=_parse_csv(
                os.getenv("STT_ALLOWED_FORMATS"),
                ("wav", "mp3", "m4a", "flac", "ogg", "webm"),
            ),
            openai_api_key=os.getenv("OPENAI_API_KEY") or None,
            openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            openai_stt_model=os.getenv("OPENAI_STT_MODEL", "whisper-1").strip(),
            deepgram_api_key=os.getenv("DEEPGRAM_API_KEY") or None,
            deepgram_model=os.getenv("DEEPGRAM_MODEL", "nova-3").strip(),
            request_timeout_seconds=_parse_int(os.getenv("STT_REQUEST_TIMEOUT_SECONDS"), 60),
        )


@dataclass(frozen=True)
class GrammarConfig:
    """Configuration for the Grammar Analysis service."""

    backend: str = "auto"  # "rule_based", "languagetool", or "auto"
    language: str = "en-US"
    use_llm_enrichment: bool = False

    @classmethod
    def from_env(cls) -> "GrammarConfig":
        use_llm = os.getenv("GRAMMAR_USE_LLM", "false").strip().lower() in ("1", "true", "yes")
        return cls(
            backend=os.getenv("GRAMMAR_BACKEND", "auto").strip().lower(),
            language=os.getenv("GRAMMAR_LANGUAGE", "en-US").strip(),
            use_llm_enrichment=use_llm,
        )


@dataclass(frozen=True)
class LLMConfig:
    """Configuration for pluggable LLM providers used in conversation/feedback."""

    provider: str = "fallback"  # "openai", "gemini", "ollama", or "fallback"
    model: str = "gpt-4o-mini"
    api_key: str | None = None
    base_url: str | None = None
    temperature: float = 0.6
    max_tokens: int = 512
    request_timeout_seconds: int = 45

    @classmethod
    def from_env(cls) -> "LLMConfig":
        provider = os.getenv("LLM_PROVIDER", "fallback").strip().lower()
        api_key = os.getenv("LLM_API_KEY") or None
        if not api_key:
            if provider == "openai":
                api_key = os.getenv("OPENAI_API_KEY") or None
            elif provider == "gemini":
                api_key = os.getenv("GEMINI_API_KEY") or None
        default_model = {
            "openai": "gpt-4o-mini",
            "gemini": "gemini-2.0-flash",
            "ollama": "llama3.2",
        }.get(provider, "rule-based-v1")
        default_base_url = {
            "openai": "https://api.openai.com/v1",
            "gemini": "https://generativelanguage.googleapis.com/v1beta",
            "ollama": "http://localhost:11434",
        }.get(provider)
        return cls(
            provider=provider,
            model=os.getenv("LLM_MODEL", default_model).strip(),
            api_key=api_key,
            base_url=(os.getenv("LLM_BASE_URL") or default_base_url or "").rstrip("/") or None,
            temperature=_parse_float(os.getenv("LLM_TEMPERATURE"), 0.6),
            max_tokens=_parse_int(os.getenv("LLM_MAX_TOKENS"), 512),
            request_timeout_seconds=_parse_int(os.getenv("LLM_REQUEST_TIMEOUT_SECONDS"), 45),
        )


@dataclass(frozen=True)
class AIEngineConfig:
    """Top-level configuration container for all AI/ML services."""

    stt: STTConfig = field(default_factory=STTConfig)
    grammar: GrammarConfig = field(default_factory=GrammarConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)

    @classmethod
    def from_env(cls) -> "AIEngineConfig":
        return cls(
            stt=STTConfig.from_env(),
            grammar=GrammarConfig.from_env(),
            llm=LLMConfig.from_env(),
        )

