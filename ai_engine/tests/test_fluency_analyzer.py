"""Unit tests for Phase 4: FluencyAnalysisService."""

from __future__ import annotations

import unittest

from ai_engine.exceptions import InvalidInputError
from ai_engine.schemas import TranscriptionResult, WordTimestamp
from ai_engine.services.fluency_analyzer import FluencyAnalysisService


class TestFluencyAnalysisService(unittest.TestCase):
    def setUp(self) -> None:
        self.service = FluencyAnalysisService()

    def test_fluent_full_analysis_with_timestamps(self) -> None:
        text = (
            "I built a REST API for our college placement portal using FastAPI. "
            "It reduced manual tracking and helped students review interview feedback."
        )
        # 22 words over 10 seconds -> 132 WPM (conversational)
        words = [
            WordTimestamp(word=w, start=i * 0.45, end=i * 0.45 + 0.35)
            for i, w in enumerate(text.split())
        ]
        result = self.service.analyze(text, duration_seconds=10.0, word_timestamps=words)
        self.assertEqual(result.data_completeness, "full")
        self.assertEqual(result.pacing_label, "conversational")
        self.assertAlmostEqual(result.speaking_speed_wpm or 0.0, 132.0, places=0)
        self.assertEqual(result.filler_word_count, 0)
        self.assertEqual(result.long_pause_count, 0)
        self.assertGreaterEqual(result.fluency_score or 0.0, 90.0)
        self.assertIn("not standalone measures", result.caveat.lower())

    def test_detects_fillers_and_immediate_repetitions(self) -> None:
        text = "Um I I think, you know, basically the the project was like really useful, uh yeah."
        result = self.service.analyze(text)
        self.assertEqual(result.data_completeness, "text_only")
        self.assertIsNone(result.speaking_speed_wpm)
        self.assertGreaterEqual(result.filler_word_count, 5)
        self.assertIn("i i", result.immediate_word_repetitions)
        self.assertIn("the the", result.immediate_word_repetitions)

    def test_detects_notable_and_long_pauses(self) -> None:
        words = [
            WordTimestamp(word="I", start=0.0, end=0.2),
            WordTimestamp(word="worked", start=0.3, end=0.6),
            WordTimestamp(word="on", start=1.6, end=1.8),       # 1.0s notable pause
            WordTimestamp(word="Docker", start=3.8, end=4.3),   # 2.0s long pause
        ]
        result = self.service.analyze(
            "I worked on Docker.",
            duration_seconds=4.3,
            word_timestamps=words,
        )
        self.assertEqual(result.pause_count, 2)
        self.assertEqual(result.long_pause_count, 1)
        classifications = {p.classification for p in result.pauses}
        self.assertIn("notable", classifications)
        self.assertIn("long", classifications)

    def test_analyze_transcription_object(self) -> None:
        tr = TranscriptionResult(
            text="I am excited to contribute to your engineering team this semester.",
            language="en",
            duration_seconds=5.0,
            word_count=11,
            provider="mock",
            audio_format="wav",
            is_empty=False,
        )
        result = self.service.analyze_transcription(tr)
        self.assertEqual(result.data_completeness, "duration_only")
        self.assertIsNotNone(result.speaking_speed_wpm)

    def test_rejects_empty_text_and_negative_duration(self) -> None:
        with self.assertRaises(InvalidInputError):
            self.service.analyze("   ")
        with self.assertRaises(InvalidInputError):
            self.service.analyze("Hello world.", duration_seconds=-2.0)


if __name__ == "__main__":
    unittest.main()
