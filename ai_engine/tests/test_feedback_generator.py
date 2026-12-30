"""Unit tests for Phase 6: FeedbackGeneratorService."""

from __future__ import annotations

import unittest

from ai_engine.config import GrammarConfig
from ai_engine.exceptions import InvalidInputError
from ai_engine.services.feedback_generator import FeedbackGeneratorService
from ai_engine.services.fluency_analyzer import FluencyAnalysisService
from ai_engine.services.grammar_analyzer import GrammarAnalysisService
from ai_engine.services.vocabulary_analyzer import VocabularyAnalysisService


class TestFeedbackGeneratorService(unittest.TestCase):
    def setUp(self) -> None:
        self.grammar = GrammarAnalysisService(GrammarConfig(backend="rule_based"))
        self.vocab = VocabularyAnalysisService()
        self.fluency = FluencyAnalysisService()
        self.feedback = FeedbackGeneratorService()

    def test_generates_complete_feedback_for_weak_response(self) -> None:
        text = (
            "Um myself Rahul and I didn't went to the meeting because I did a lot of stuff "
            "and things, you know, like really good things."
        )
        report = self.feedback.generate(
            grammar=self.grammar.analyze(text),
            vocabulary=self.vocab.analyze(text),
            fluency=self.fluency.analyze(text, duration_seconds=12.0),
        )
        self.assertTrue(report.summary)
        self.assertGreater(len(report.areas_for_improvement), 0)
        self.assertGreater(len(report.recommended_exercises), 0)
        self.assertGreaterEqual(report.overall_score, 0.0)
        self.assertLessEqual(report.overall_score, 100.0)
        self.assertIn("not as a definitive judgment", report.caveat.lower())

    def test_generates_positive_feedback_for_strong_response(self) -> None:
        text = (
            "I collaborated with my teammates to architect a scalable backend API using FastAPI "
            "and PostgreSQL. Automated testing resolved recurring integration failures and "
            "improved deployment reliability significantly."
        )
        report = self.feedback.generate(
            grammar=self.grammar.analyze(text),
            vocabulary=self.vocab.analyze(text),
            fluency=self.fluency.analyze(text, duration_seconds=12.5),
        )
        self.assertGreaterEqual(report.overall_score, 85.0)
        self.assertGreaterEqual(len(report.strengths), 3)

    def test_weighted_overall_score_matches_documented_formula(self) -> None:
        text = "I am genuinely interested in this engineering role and eager to contribute."
        g = self.grammar.analyze(text)
        v = self.vocab.analyze(text)
        f = self.fluency.analyze(text, duration_seconds=5.5)
        report = self.feedback.generate(g, v, f)
        expected = round(
            g.grammar_score * 0.35 + v.vocabulary_score * 0.30 + (f.fluency_score or 0.0) * 0.35,
            1,
        )
        self.assertAlmostEqual(report.overall_score, expected, places=1)

    def test_rejects_missing_inputs(self) -> None:
        with self.assertRaises(InvalidInputError):
            self.feedback.generate(None, None, None)  # type: ignore arg-type


if __name__ == "__main__":
    unittest.main()

