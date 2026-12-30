"""CommuniqAI AI/ML engine package (Member 3 – feature/ai-engine)."""

from ai_engine.config import AIEngineConfig, GrammarConfig, LLMConfig, STTConfig
from ai_engine.exceptions import (
    AIEngineError,
    AudioValidationError,
    ConfigurationError,
    InvalidInputError,
    LLMServiceError,
    ProviderUnavailableError,
    TranscriptionError,
)
from ai_engine.services.conversation_service import ConversationService
from ai_engine.services.feedback_generator import FeedbackGeneratorService
from ai_engine.services.fluency_analyzer import FluencyAnalysisService
from ai_engine.services.grammar_analyzer import GrammarAnalysisService
from ai_engine.services.pipeline import CommunicationAnalysisPipeline
from ai_engine.services.speech_to_text import MockSTTProvider, SpeechToTextService
from ai_engine.services.vocabulary_analyzer import VocabularyAnalysisService

__all__ = [
    "AIEngineConfig",
    "AIEngineError",
    "AudioValidationError",
    "CommunicationAnalysisPipeline",
    "ConfigurationError",
    "ConversationService",
    "FeedbackGeneratorService",
    "FluencyAnalysisService",
    "GrammarAnalysisService",
    "GrammarConfig",
    "InvalidInputError",
    "LLMConfig",
    "LLMServiceError",
    "MockSTTProvider",
    "ProviderUnavailableError",
    "STTConfig",
    "SpeechToTextService",
    "TranscriptionError",
    "VocabularyAnalysisService",
]
