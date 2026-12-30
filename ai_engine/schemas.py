"""Typed input/output schemas for CommuniqAI's AI/ML services.

These dataclasses are framework-agnostic (no Pydantic version coupling) and
provide ``to_dict()`` helpers so FastAPI (Member 2) can serialize responses
directly or wrap them in Pydantic models matching ``docs/INTEGRATION_CONTRACT.md``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


class SerializableSchema:
    """Mixin adding clean JSON-serializable dictionary conversion."""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Phase 1: Speech-to-Text
# ---------------------------------------------------------------------------


@dataclass
class WordTimestamp(SerializableSchema):
    """Timestamp metadata for a single transcribed word."""

    word: str
    start: float
    end: float
    probability: float | None = None


@dataclass
class TranscriptSegment(SerializableSchema):
    """A continuous utterance segment produced by speech recognition."""

    start: float
    end: float
    text: str
    avg_logprob: float | None = None


@dataclass
class TranscriptionResult(SerializableSchema):
    """Structured output returned by ``SpeechToTextService``."""

    text: str
    language: str
    duration_seconds: float
    word_count: int
    provider: str
    audio_format: str
    is_empty: bool
    language_probability: float | None = None
    segments: list[TranscriptSegment] = field(default_factory=list)
    words: list[WordTimestamp] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Phase 2: Grammar Analysis
# ---------------------------------------------------------------------------


@dataclass
class GrammarIssue(SerializableSchema):
    """A single detected grammatical or sentence-structure issue."""

    category: str
    message: str
    explanation: str
    original_text: str
    suggestion: str
    start_offset: int
    end_offset: int
    severity: str = "medium"  # "low" | "medium" | "high"
    rule_id: str = ""
    source: str = "rule_based"  # "rule_based" | "languagetool" | "llm"


@dataclass
class GrammarAnalysisResult(SerializableSchema):
    """Structured output returned by ``GrammarAnalysisService``."""

    original_text: str
    corrected_text: str
    issue_count: int
    word_count: int
    sentence_count: int
    grammar_score: float
    error_density_per_100_words: float
    issues: list[GrammarIssue] = field(default_factory=list)
    structure_notes: list[str] = field(default_factory=list)
    analyzer_backend: str = "rule_based"
    scoring_methodology: str = (
        "100 - min(100, weighted_penalty_per_100_words); see docs/SCORING_METHODOLOGY.md"
    )


# ---------------------------------------------------------------------------
# Phase 3: Vocabulary Analysis
# ---------------------------------------------------------------------------


@dataclass
class RepeatedWordItem(SerializableSchema):
    """A content word repeated frequently within the response."""

    word: str
    count: int
    ratio_percent: float


@dataclass
class WordSuggestion(SerializableSchema):
    """Contextual upgrade suggestion for a vague, weak, or informal word/phrase."""

    original: str
    occurrences: int
    alternatives: list[str]
    reason: str
    context_category: str  # "general" | "interview" | "academic" | "filler_phrase"


@dataclass
class VocabularyAnalysisResult(SerializableSchema):
    """Structured output returned by ``VocabularyAnalysisService``."""

    total_words: int
    unique_words: int
    content_words: int
    unique_content_words: int
    type_token_ratio: float
    lexical_density: float
    average_word_length: float
    advanced_word_count: int
    vocabulary_score: float
    repeated_words: list[RepeatedWordItem] = field(default_factory=list)
    word_suggestions: list[WordSuggestion] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    scoring_methodology: str = (
        "Weighted blend of lexical diversity, repetition penalty, weak-word rate, "
        "and professional/varied word usage; see docs/SCORING_METHODOLOGY.md"
    )


# ---------------------------------------------------------------------------
# Phase 4: Fluency Analysis
# ---------------------------------------------------------------------------


@dataclass
class FillerWordOccurrence(SerializableSchema):
    """Counts and positions of a detected filler word or hedge phrase."""

    phrase: str
    count: int
    indices: list[int] = field(default_factory=list)


@dataclass
class PauseEvent(SerializableSchema):
    """Detected silence gap between consecutive transcribed words."""

    start: float
    end: float
    duration_seconds: float
    classification: str  # "short" | "notable" | "long"
    after_word: str
    before_word: str


@dataclass
class FluencyAnalysisResult(SerializableSchema):
    """Structured output returned by ``FluencyAnalysisService``."""

    word_count: int
    duration_seconds: float | None
    speaking_speed_wpm: float | None
    pacing_label: str  # "slow" | "conversational" | "fast" | "unknown"
    filler_word_count: int
    filler_ratio_percent: float
    filler_words: list[FillerWordOccurrence] = field(default_factory=list)
    pause_count: int = 0
    long_pause_count: int = 0
    total_pause_duration_seconds: float = 0.0
    pause_ratio_percent: float | None = None
    pauses: list[PauseEvent] = field(default_factory=list)
    immediate_word_repetitions: list[str] = field(default_factory=list)
    sentence_count: int = 0
    average_sentence_length_words: float = 0.0
    sentence_continuity_ratio: float = 1.0
    fluency_score: float | None = None
    data_completeness: str = "full"  # "full" | "text_only" | "duration_only"
    caveat: str = (
        "Speaking speed and pauses vary naturally by accent, thoughtfulness, and context; "
        "they are directional signals, not standalone measures of communication ability."
    )
    scoring_methodology: str = (
        "Weighted composite of filler rate, immediate repetition, sentence continuity, "
        "and (when audio timing is provided) pacing & pause indicators; "
        "see docs/SCORING_METHODOLOGY.md"
    )


# ---------------------------------------------------------------------------
# Phase 5: AI Conversation
# ---------------------------------------------------------------------------


@dataclass
class ConversationMessage(SerializableSchema):
    """A single turn inside a practice or interview conversation."""

    role: str  # "user" | "assistant" | "system"
    content: str
    timestamp: str | None = None


@dataclass
class ConversationContext(SerializableSchema):
    """Stateless session state passed into ``ConversationService`` by the backend."""

    mode: str = "general"  # "general" | "hr_interview" | "technical_interview"
    target_role: str | None = None
    topic: str | None = None
    difficulty: str = "intermediate"  # "beginner" | "intermediate" | "advanced"
    max_history_turns: int = 12
    history: list[ConversationMessage] = field(default_factory=list)


@dataclass
class ConversationResponse(SerializableSchema):
    """Structured turn response returned by ``ConversationService``."""

    reply: str
    follow_up_question: str
    mode: str
    turn_number: int
    provider: str
    model: str
    updated_history: list[ConversationMessage] = field(default_factory=list)
    coach_hint: str | None = None
    used_fallback: bool = False


# ---------------------------------------------------------------------------
# Phase 6: Personalized Feedback
# ---------------------------------------------------------------------------


@dataclass
class RecommendedExercise(SerializableSchema):
    """A concrete, actionable communication practice exercise."""

    area: str  # "grammar" | "vocabulary" | "fluency" | "structure"
    title: str
    description: str
    estimated_minutes: int
    priority: str  # "high" | "medium" | "low"


@dataclass
class PersonalizedFeedbackResult(SerializableSchema):
    """Structured coaching report returned by ``FeedbackGeneratorService``."""

    summary: str
    overall_score: float
    grammar_feedback: str
    vocabulary_feedback: str
    fluency_feedback: str
    strengths: list[str] = field(default_factory=list)
    areas_for_improvement: list[str] = field(default_factory=list)
    recommended_exercises: list[RecommendedExercise] = field(default_factory=list)
    scoring_methodology: str = (
        "Weighted average: grammar (35%), vocabulary (30%), fluency (35%); "
        "see docs/SCORING_METHODOLOGY.md"
    )
    caveat: str = (
        "Automated scores highlight practice opportunities and should be interpreted "
        "alongside qualitative feedback, not as a definitive judgment of ability."
    )


# ---------------------------------------------------------------------------
# Phase 7: Unified Pipeline Output
# ---------------------------------------------------------------------------


@dataclass
class CommunicationAnalysisReport(SerializableSchema):
    """End-to-end analysis report combining Phases 1–4 and Phase 6."""

    transcription: str
    grammar_score: float
    vocabulary_score: float
    fluency_score: float | None
    overall_score: float
    filler_words: int
    speaking_speed: float | None
    feedback: str
    transcription_details: TranscriptionResult | None = None
    grammar_details: GrammarAnalysisResult | None = None
    vocabulary_details: VocabularyAnalysisResult | None = None
    fluency_details: FluencyAnalysisResult | None = None
    feedback_details: PersonalizedFeedbackResult | None = None

