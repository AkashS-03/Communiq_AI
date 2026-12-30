"""End-to-end orchestration pipeline for CommuniqAI (Phase 7).

Provides a single importable interface for the FastAPI backend (Member 2) to
analyze either uploaded audio or already-transcribed text, returning a unified
``CommunicationAnalysisReport`` matching ``docs/INTEGRATION_CONTRACT.md``.
"""

from __future__ import annotations

from pathlib import Path

from ai_engine.config import AIEngineConfig
from ai_engine.exceptions import InvalidInputError
from ai_engine.schemas import CommunicationAnalysisReport, WordTimestamp
from ai_engine.services.conversation_service import ConversationService
from ai_engine.services.feedback_generator import FeedbackGeneratorService
from ai_engine.services.fluency_analyzer import FluencyAnalysisService
from ai_engine.services.grammar_analyzer import GrammarAnalysisService
from ai_engine.services.speech_to_text import SpeechToTextService, STTProvider
from ai_engine.services.vocabulary_analyzer import VocabularyAnalysisService


class CommunicationAnalysisPipeline:
    """High-level facade wiring Phases 1–4 and Phase 6 together."""

    def __init__(
        self,
        config: AIEngineConfig | None = None,
        stt_provider: STTProvider | None = None,
        stt_service: SpeechToTextService | None = None,
        grammar_service: GrammarAnalysisService | None = None,
        vocabulary_service: VocabularyAnalysisService | None = None,
        fluency_service: FluencyAnalysisService | None = None,
        feedback_service: FeedbackGeneratorService | None = None,
        conversation_service: ConversationService | None = None,
    ) -> None:
        self.config = config or AIEngineConfig.from_env()
        self.stt = stt_service or SpeechToTextService(
            config=self.config.stt,
            provider=stt_provider,
        )
        self.grammar = grammar_service or GrammarAnalysisService(config=self.config.grammar)
        self.vocabulary = vocabulary_service or VocabularyAnalysisService()
        self.fluency = fluency_service or FluencyAnalysisService()
        self.feedback = feedback_service or FeedbackGeneratorService()
        self.conversation = conversation_service or ConversationService(config=self.config.llm)

    def analyze_audio_file(
        self,
        file_path: str | Path,
        language: str | None = None,
    ) -> CommunicationAnalysisReport:
        """Validate, transcribe, and fully analyze an audio file from disk."""
        path = Path(file_path)
        return self.analyze_audio_bytes(
            audio_bytes=path.read_bytes() if path.exists() else b"",
            filename=path.name,
            language=language,
        )

    def analyze_audio_bytes(
        self,
        audio_bytes: bytes,
        filename: str,
        language: str | None = None,
    ) -> CommunicationAnalysisReport:
        """Validate, transcribe, and fully analyze raw audio bytes."""
        transcription = self.stt.transcribe_bytes(
            audio_bytes=audio_bytes,
            filename=filename,
            language=language,
        )
        if transcription.is_empty or not transcription.text.strip():
            return CommunicationAnalysisReport(
                transcription="",
                grammar_score=0.0,
                vocabulary_score=0.0,
                fluency_score=None,
                overall_score=0.0,
                filler_words=0,
                speaking_speed=None,
                feedback=(
                    transcription.warnings[0]
                    if transcription.warnings
                    else "No speech was detected in the audio. Please try speaking closer to the microphone."
                ),
                transcription_details=transcription,
            )

        grammar_res = self.grammar.analyze(transcription.text)
        vocab_res = self.vocabulary.analyze(transcription.text)
        fluency_res = self.fluency.analyze_transcription(transcription)
        feedback_res = self.feedback.generate(grammar_res, vocab_res, fluency_res)

        return CommunicationAnalysisReport(
            transcription=transcription.text,
            grammar_score=grammar_res.grammar_score,
            vocabulary_score=vocab_res.vocabulary_score,
            fluency_score=fluency_res.fluency_score,
            overall_score=feedback_res.overall_score,
            filler_words=fluency_res.filler_word_count,
            speaking_speed=fluency_res.speaking_speed_wpm,
            feedback=feedback_res.summary,
            transcription_details=transcription,
            grammar_details=grammar_res,
            vocabulary_details=vocab_res,
            fluency_details=fluency_res,
            feedback_details=feedback_res,
        )

    def analyze_text(
        self,
        text: str,
        duration_seconds: float | None = None,
        word_timestamps: list[WordTimestamp] | None = None,
    ) -> CommunicationAnalysisReport:
        """Run Phases 2, 3, 4, and 6 on an already-transcribed text response."""
        if not isinstance(text, str) or not text.strip():
            raise InvalidInputError("Input text cannot be empty.")

        cleaned = text.strip()
        grammar_res = self.grammar.analyze(cleaned)
        vocab_res = self.vocabulary.analyze(cleaned)
        fluency_res = self.fluency.analyze(
            text=cleaned,
            duration_seconds=duration_seconds,
            word_timestamps=word_timestamps,
        )
        feedback_res = self.feedback.generate(grammar_res, vocab_res, fluency_res)

        return CommunicationAnalysisReport(
            transcription=cleaned,
            grammar_score=grammar_res.grammar_score,
            vocabulary_score=vocab_res.vocabulary_score,
            fluency_score=fluency_res.fluency_score,
            overall_score=feedback_res.overall_score,
            filler_words=fluency_res.filler_word_count,
            speaking_speed=fluency_res.speaking_speed_wpm,
            feedback=feedback_res.summary,
            grammar_details=grammar_res,
            vocabulary_details=vocab_res,
            fluency_details=fluency_res,
            feedback_details=feedback_res,
        )

