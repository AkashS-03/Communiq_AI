"""End-to-end tests for Phase 7: CommunicationAnalysisPipeline."""

from __future__ import annotations

import io
import math
import struct
import unittest
import wave

from ai_engine.config import AIEngineConfig, GrammarConfig
from ai_engine.exceptions import InvalidInputError
from ai_engine.schemas import WordTimestamp
from ai_engine.services.pipeline import CommunicationAnalysisPipeline
from ai_engine.services.speech_to_text import MockSTTProvider


def _make_wav(duration_seconds: float = 4.0, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    count = int(duration_seconds * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(count):
            sample = int(8000 * math.sin(2 * math.pi * 440 * i / sample_rate))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


class TestCommunicationAnalysisPipeline(unittest.TestCase):
    def test_analyze_audio_bytes_end_to_end(self) -> None:
        transcript = "I am genuinely interested in this position and excited to collaborate with your team."
        words = [
            WordTimestamp(word=w, start=i * 0.4, end=i * 0.4 + 0.3)
            for i, w in enumerate(transcript.split())
        ]
        pipeline = CommunicationAnalysisPipeline(
            config=AIEngineConfig(grammar=GrammarConfig(backend="rule_based")),
            stt_provider=MockSTTProvider(transcript=transcript, words=words),
        )
        report = pipeline.analyze_audio_bytes(_make_wav(6.0), "interview.wav")
        payload = report.to_dict()

        # Verify illustrative top-level integration keys exist
        for key in (
            "transcription",
            "grammar_score",
            "vocabulary_score",
            "filler_words",
            "speaking_speed",
            "feedback",
            "fluency_score",
            "overall_score",
        ):
            self.assertIn(key, payload)

        self.assertEqual(payload["transcription"], transcript)
        self.assertEqual(payload["filler_words"], 0)
        self.assertIsNotNone(payload["speaking_speed"])
        self.assertIsNotNone(payload["transcription_details"])
        self.assertIsNotNone(payload["feedback_details"])

    def test_analyze_silent_audio_returns_safe_empty_report(self) -> None:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(b"\x00\x00" * 16000)
        pipeline = CommunicationAnalysisPipeline(
            config=AIEngineConfig(grammar=GrammarConfig(backend="rule_based")),
            stt_provider=MockSTTProvider(transcript=""),
        )
        report = pipeline.analyze_audio_bytes(buf.getvalue(), "silent.wav")
        self.assertEqual(report.transcription, "")
        self.assertEqual(report.overall_score, 0.0)
        self.assertIsNone(report.speaking_speed)

    def test_analyze_text_without_audio(self) -> None:
        pipeline = CommunicationAnalysisPipeline(
            config=AIEngineConfig(grammar=GrammarConfig(backend="rule_based"))
        )
        report = pipeline.analyze_text("She don't like um delays in the project.")
        self.assertLess(report.grammar_score, 100.0)
        self.assertEqual(report.filler_words, 1)
        self.assertIsNone(report.speaking_speed)

    def test_analyze_text_rejects_empty(self) -> None:
        pipeline = CommunicationAnalysisPipeline()
        with self.assertRaises(InvalidInputError):
            pipeline.analyze_text("   ")


if __name__ == "__main__":
    unittest.main()

