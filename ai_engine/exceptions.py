"""Custom exception hierarchy for the CommuniqAI AI/ML engine.

All services raise subclasses of ``AIEngineError`` so the backend can catch
and translate AI/ML errors into appropriate HTTP responses cleanly.
"""


class AIEngineError(Exception):
    """Base exception for all AI/ML engine errors."""


class ConfigurationError(AIEngineError):
    """Raised when required configuration or environment variables are missing or invalid."""


class AudioValidationError(AIEngineError):
    """Raised when uploaded or referenced audio is missing, empty, corrupt, or unsupported."""


class ProviderUnavailableError(AIEngineError):
    """Raised when a configured STT, NLP, or LLM backend is not installed or unreachable."""


class InvalidInputError(AIEngineError):
    """Raised when input text, conversation state, or analysis parameters are invalid."""


class TranscriptionError(AIEngineError):
    """Raised when speech-to-text transcription fails during provider execution."""


class LLMServiceError(AIEngineError):
    """Raised when an LLM request fails or returns an unparseable response."""

