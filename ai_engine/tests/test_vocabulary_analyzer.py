"""Unit tests for Phase 3: VocabularyAnalysisService."""

from __future__ import annotations

import unittest

from ai_engine.exceptions import InvalidInputError
from ai_engine.services.vocabulary_analyzer import VocabularyAnalysisService


class TestVocabularyAnalysisService(unittest.TestCase):
    def setUp(self) -> None:
        self.service = VocabularyAnalysisService()

    def test_strong_professional_vocabulary_scores_high(self) -> None:
        text = (
            "I collaborated with backend engineers to architect a scalable, maintainable "
            "microservice pipeline that significantly improved deployment reliability and "
            "reduced integration latency across testing environments."
        )
        result = self.service.analyze(text)
        self.assertGreaterEqual(result.vocabulary_score, 80.0)
        self.assertGreater(result.advanced_word_count, 5)
        self.assertEqual(len(result.repeated_words), 0)

    def test_detects_repeated_content_words(self) -> None:
        text = (
            "The project was great because the project taught our team project planning "
            "and project tracking across the project timeline."
        )
        result = self.service.analyze(text)
        repeated_map = {r.word: r.count for r in result.repeated_words}
        self.assertIn("project", repeated_map)
        self.assertEqual(repeated_map["project"], 5)

    def test_detects_weak_phrases_without_double_counting(self) -> None:
        text = "I worked on a lot of things and got very good results with cool stuff."
        result = self.service.analyze(text)
        suggested_originals = {s.original for s in result.word_suggestions}
        self.assertIn("very good", suggested_originals)
        # 'very good' should not also separately flag 'good'
        self.assertNotIn("good", suggested_originals)
        self.assertIn("a lot of", suggested_originals)
        self.assertIn("things", suggested_originals)
        self.assertIn("stuff", suggested_originals)
        self.assertIn("got", suggested_originals)
        for suggestion in result.word_suggestions:
            self.assertTrue(len(suggestion.alternatives) > 0)
            self.assertTrue(suggestion.reason)

    def test_rich_vocab_outscores_repetitive_vague_vocab(self) -> None:
        strong = (
            "I designed an automated validation framework that resolved recurring "
            "deployment failures and accelerated peer code reviews."
        )
        weak = (
            "I did a lot of stuff and got good things done and did more stuff "
            "because the stuff was very good and really nice stuff."
        )
        strong_res = self.service.analyze(strong)
        weak_res = self.service.analyze(weak)
        self.assertGreater(strong_res.vocabulary_score, weak_res.vocabulary_score)

    def test_rejects_empty_and_punctuation_only(self) -> None:
        with self.assertRaises(InvalidInputError):
            self.service.analyze("")
        with self.assertRaises(InvalidInputError):
            self.service.analyze("!!! ??? ...")


if __name__ == "__main__":
    unittest.main()

