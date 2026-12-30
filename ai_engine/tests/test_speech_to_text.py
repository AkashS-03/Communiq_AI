"""Unit tests for Phase 1: SpeechToTextService."""

from __future__ import annotations

import io
import math
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from ai_engine.config import STTConfig
from ai_engine.exceptions import AudioValidationError, ConfigurationError
from ai_engine.schemas import WordTimestamp
from ai_engine.services.speech_to_text import (
    MockSTTProvider,
    SpeechToTextService,
    build_stt_provider,
)


def _make_wav_bytes(
    duration_seconds: float = 1.0,
    sample_rate: int = 16000,
    amplitude: int = 8000,
) -> bytes:
    """Create a valid mono 16-bit PCM WAV byte buffer for testing."""
    buf = io.BytesIO()
    frame_count = int(duration_seconds * sample_rate)
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        if frame_count > 0:
            frames = bytearray()
            for i in range(frame_count):
                sample = int(amplitude * math.sin(2 * math.pi * 440 * i / sample_rate))
                frames.extend(struct.pack("<h", sample))
            wf.writeframes(bytes(frames))
    return buf.getvalue()


class TestSpeechToTextService(unittest.TestCase):
    def setUp(self) -> None:
        self.words = [
            WordTimestamp(word="I", start=0.0, end=0.2, probability=0.98),
            WordTimestamp(word="am", start=0.25, end=0.4, probability=0.99),
            WordTimestamp(word="interested", start=0.45, end=0.9, probability=0.97),
        ]
        self.mock_provider = MockSTTProvider(
            transcript="I am interested",
            words=self.words,
        )
        self.service = SpeechToTextService(
            config=STTConfig(max_audio_size_mb=1.0, max_audio_duration_seconds=30.0),
            provider=self.mock_provider,
        )

    def test_transcribe_valid_wav_bytes(self) -> None:
        wav = _make_wav_bytes(duration_seconds=1.2)
        result = self.service.transcribe_bytes(wav, "sample.wav")
        self.assertEqual(result.text, "I am interested")
        self.assertEqual(result.word_count, 3)
        self.assertEqual(result.audio_format, "wav")
        self.assertAlmostEqual(result.duration_seconds, 1.2, places=2)
        self.assertFalse(result.is_empty)
        self.assertEqual(len(result.words), 3)
        self.assertEqual(result.provider, "mock")

    def test_transcribe_valid_wav_file(self) -> None:
        wav = _make_wav_bytes(duration_seconds=0.8)
        with tempfile.TemporaryDirectory() as tmpdir:
            audio_path = Path(tmpdir) / "clip.wav"
            audio_path.write_bytes(wav)
            result = self.service.transcribe_file(audio_path)
        self.assertEqual(result.text, "I am interested")
        self.assertAlmostEqual(result.duration_seconds, 0.8, places=2)

    def test_silent_wav_returns_empty_result_with_warning(self) -> None:
        silent_wav = _make_wav_bytes(duration_seconds=1.0, amplitude=0)
        result = self.service.transcribe_bytes(silent_wav, "silent.wav")
        self.assertTrue(result.is_empty)
        self.assertEqual(result.text, "")
        self.assertEqual(result.word_count, 0)
        self.assertTrue(any("silent" in w.lower() for w in result.warnings))

    def test_rejects_empty_bytes(self) -> None:
        with self.assertRaises(AudioValidationError):
            self.service.transcribe_bytes(b"", "empty.wav")

    def test_rejects_unsupported_format(self) -> None:
        with self.assertRaises(AudioValidationError):
            self.service.transcribe_bytes(b"fake data", "notes.txt")

    def test_rejects_corrupt_wav_header(self) -> None:
        with self.assertRaises(AudioValidationError):
            self.service.transcribe_bytes(b"not a valid wav file at all", "bad.wav")

    def test_rejects_zero_frame_wav(self) -> None:
        zero_wav = _make_wav_bytes(duration_seconds=0.0)
        with self.assertRaises(AudioValidationError):
            self.service.transcribe_bytes(zero_wav, "zero.wav")

    def test_rejects_oversized_audio(self) -> None:
        small_service = SpeechToTextService(
            config=STTConfig(max_audio_size_mb=0.001),
            provider=self.mock_provider,
        )
        wav = _make_wav_bytes(duration_seconds=1.0)
        with self.assertRaises(AudioValidationError):
            small_service.transcribe_bytes(wav, "big.wav")

    def test_rejects_missing_file(self) -> None:
        with self.assertRaises(AudioValidationError):
            self.service.transcribe_file("does_not_exist.wav")

    def test_rejects_excessive_duration(self) -> None:
        short_service = SpeechToTextService(
            config=STTConfig(max_audio_duration_seconds=0.5),
            provider=self.mock_provider,
        )
        wav = _make_wav_bytes(duration_seconds=1.0)
        with self.assertRaises(AudioValidationError):
            short_service.transcribe_bytes(wav, "long.wav")

    def test_unknown_provider_raises_config_error(self) -> None:
        with self.assertRaises(ConfigurationError):
            build_stt_provider(STTConfig(provider="unknown_engine"))

    def test_to_dict_is_json_compatible(self) -> None:
        wav = _make_wav_bytes(duration_seconds=0.5)
        payload = self.service.transcribe_bytes(wav, "sample.wav").to_dict()
        self.assertIn("text", payload)
        self.assertIn("words", payload)
        self.assertIsInstance(payload["words"], list)


if __name__ == "__main__":
    unittest.main()

