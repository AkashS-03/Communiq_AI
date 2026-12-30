"""Unit tests for Phase 2: GrammarAnalysisService."""

from __future__ import annotations

import unittest

from ai_engine.config import GrammarConfig
from ai_engine.exceptions import InvalidInputError
from ai_engine.services.grammar_analyzer import GrammarAnalysisService


class TestGrammarAnalysisService(unittest.TestCase):
    def setUp(self) -> None:
        self.service = GrammarAnalysisService(GrammarConfig(backend="rule_based"))

    def test_clean_sentence_scores_100(self) -> None:
        text = "I am genuinely interested in this software engineering position at your company."
        result = self.service.analyze(text)
        self.assertEqual(result.issue_count, 0)
        self.assertEqual(result.grammar_score, 100.0)
        self.assertEqual(result.corrected_text, text)
        self.assertEqual(result.analyzer_backend, "rule_based")

    def test_detects_subject_verb_and_tense_errors(self) -> None:
        text = "She don't like delays and he didn't went to the meeting."
        result = self.service.analyze(text)
        self.assertGreaterEqual(result.issue_count, 2)
        self.assertIn("doesn't", result.corrected_text)
        self.assertIn("didn't go", result.corrected_text)
        self.assertLess(result.grammar_score, 100.0)

    def test_detects_article_and_redundancy_errors(self) -> None:
        text = "It was a honest effort to discuss about the project and revert back soon."
        result = self.service.analyze(text)
        self.assertIn("an honest", result.corrected_text)
        self.assertIn("discuss the project", result.corrected_text)
        self.assertNotIn("revert back", result.corrected_text.lower())

    def test_detects_student_interview_patterns(self) -> None:
        text = "Myself Rahul and i am good in python. I have more better skills."
        result = self.service.analyze(text)
        self.assertIn("My name is Rahul", result.corrected_text)
        self.assertIn("good at python", result.corrected_text)
        self.assertIn("better skills", result.corrected_text)
        categories = {i.category for i in result.issues}
        self.assertIn("sentence_structure", categories)
        self.assertIn("comparative", categories)

    def test_respects_silent_h_and_consonant_sound_u(self) -> None:
        text = "I spent an hour studying at a university before the interview."
        result = self.service.analyze(text)
        self.assertEqual(result.issue_count, 0)
        self.assertEqual(result.grammar_score, 100.0)

    def test_flags_run_on_sentence_in_structure_notes(self) -> None:
        long_text = (
            "I worked on a full stack web application using React and Python and PostgreSQL "
            "and Docker where I built the frontend dashboard and also configured the database "
            "migrations and wrote the deployment scripts and tested every single endpoint "
            "under heavy load before presenting to our faculty mentor."
        )
        result = self.service.analyze(long_text)
        self.assertTrue(any("run-on" in note.lower() or "long" in note.lower() for note in result.structure_notes))

    def test_every_issue_has_explanation(self) -> None:
        result = self.service.analyze("They is happy because I have went home.")
        self.assertGreaterEqual(result.issue_count, 2)
        for issue in result.issues:
            self.assertTrue(issue.explanation)
            self.assertTrue(issue.message)

    def test_rejects_empty_text(self) -> None:
        with self.assertRaises(InvalidInputError):
            self.service.analyze("   ")

    def test_rejects_non_string(self) -> None:
        with self.assertRaises(InvalidInputError):
            self.service.analyze(123)  # type: ignore arg-type


if __name__ == "__main__":
    unittest.main()

