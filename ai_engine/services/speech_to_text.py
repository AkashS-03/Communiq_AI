"""Speech-to-Text (STT) service for CommuniqAI (Phase 1).

Features:
- Validates audio existence, size, format, and integrity before transcription.
- Inspects WAV headers using Python's stdlib ``wave`` module to detect empty,
  corrupt, zero-duration, or near-silent audio without external binaries.
- Supports pluggable STT providers via environment configuration or dependency
  injection: ``faster_whisper`` (local/Docker default), ``openai`` (Whisper API),
  ``deepgram`` (Nova-3 API), and an explicit ``MockSTTProvider`` for unit tests.
- Returns structured ``TranscriptionResult`` objects including word-level
  timestamps required by Phase 4 Fluency Analysis.
"""

from __future__ import annotations

import io
import math
import struct
import tempfile
import wave
from pathlib import Path
from typing import Any, Protocol

import requests

from ai_engine.config import STTConfig
from ai_engine.exceptions import (
    AudioValidationError,
    ConfigurationError,
    ProviderUnavailableError,
    TranscriptionError,
)
from ai_engine.schemas import TranscriptSegment, TranscriptionResult, WordTimestamp

CONTENT_TYPES: dict[str, str] = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "m4a": "audio/mp4",
    "flac": "audio/flac",
    "ogg": "audio/ogg",
    "webm": "audio/webm",
}

# Minimum RMS amplitude (normalized 0.0..1.0) to distinguish audible speech from flat silence
_SILENCE_RMS_THRESHOLD = 0.002


class STTProvider(Protocol):
    """Protocol implemented by all Speech-to-Text providers."""

    name: str

    def transcribe(
        self,
        audio_bytes: bytes,
        audio_format: str,
        filename: str,
        language: str,
        duration_hint: float | None = None,
    ) -> TranscriptionResult:
        """Transcribe validated audio bytes into a ``TranscriptionResult``."""


def _detect_format(filename: str) -> str:
    ext = Path(filename).suffix.lower().lstrip(".")
    return ext


def _inspect_wav_bytes(audio_bytes: bytes) -> dict[str, Any]:
    """Parse WAV header and compute basic signal metadata using stdlib only."""
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            channels = wf.getnchannels()
            sample_width = wf.getsampwidth()
            sample_rate = wf.getframerate()
            frame_count = wf.getnframes()

            if channels <= 0 or sample_rate <= 0:
                raise AudioValidationError("WAV file has invalid channel count or sample rate.")

            duration = frame_count / float(sample_rate)
            if frame_count == 0 or duration <= 0.0:
                raise AudioValidationError("WAV audio contains zero frames (empty audio).")

            raw_frames = wf.readframes(min(frame_count, sample_rate * 30))
            rms = _compute_pcm_rms(raw_frames, sample_width)

            return {
                "channels": channels,
                "sample_width": sample_width,
                "sample_rate": sample_rate,
                "frame_count": frame_count,
                "duration_seconds": round(duration, 3),
                "rms_amplitude": round(rms, 6) if rms is not None else None,
                "is_silent": (rms < _SILENCE_RMS_THRESHOLD) if rms is not None else False,
            }
    except AudioValidationError:
        raise
    except (wave.Error, EOFError, struct.error) as exc:
        raise AudioValidationError(f"Invalid or corrupted WAV audio file: {exc}") from exc


def _compute_pcm_rms(raw_frames: bytes, sample_width: int) -> float | None:
    """Compute normalized RMS amplitude for 8-bit or 16-bit PCM WAV data."""
    if not raw_frames:
        return None
    if sample_width == 2:
        count = len(raw_frames) // 2
        if count == 0:
            return None
        samples = struct.unpack(f"<{count}h", raw_frames[: count * 2])
        mean_sq = sum(s * s for s in samples) / count
        return math.sqrt(mean_sq) / 32768.0
    if sample_width == 1:
        samples = [b - 128 for b in raw_frames]
        mean_sq = sum(s * s for s in samples) / len(samples)
        return math.sqrt(mean_sq) / 128.0
    return None


def _check_magic_bytes(audio_bytes: bytes, audio_format: str) -> None:
    """Perform lightweight container signature checks to catch mismatched/corrupt files."""
    header = audio_bytes[:12]
    if audio_format == "wav":
        if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WAVE":
            raise AudioValidationError("File claims to be WAV but is missing a valid RIFF/WAVE header.")
    elif audio_format == "flac":
        if not header.startswith(b"fLaC"):
            raise AudioValidationError("File claims to be FLAC but is missing the fLaC header.")
    elif audio_format == "ogg":
        if not header.startswith(b"OggS"):
            raise AudioValidationError("File claims to be OGG but is missing the OggS header.")
    elif audio_format == "webm":
        if not header.startswith(b"\x1a\x45\xdf\xa3"):
            raise AudioValidationError("File claims to be WebM but is missing the EBML header.")
    elif audio_format == "mp3":
        is_id3 = header.startswith(b"ID3")
        is_sync = len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0
        if not (is_id3 or is_sync):
            raise AudioValidationError("File claims to be MP3 but lacks an ID3 tag or MPEG sync frame.")
    elif audio_format == "m4a":
        if len(header) < 8 or header[4:8] != b"ftyp":
            raise AudioValidationError("File claims to be M4A but is missing an MP4 ftyp box header.")


class FasterWhisperProvider:
    """Local/Docker self-hosted STT using ``faster-whisper`` (CTranslate2)."""

    name = "faster_whisper"

    def __init__(self, config: STTConfig) -> None:
        self.config = config
        self._model: Any = None

    def _load_model(self) -> Any:
        if self._model is not None:
            return self._model
        try:
            from faster_whisper import WhisperModel  # type: ignore import-not-found
        except ImportError as exc:
            raise ProviderUnavailableError(
                "faster-whisper is not installed. Install it via "
                "`pip install faster-whisper` (recommended inside a Python 3.11/3.12 Docker image)."
            ) from exc
        self._model = WhisperModel(
            self.config.whisper_model_size,
            device=self.config.whisper_device,
            compute_type=self.config.whisper_compute_type,
        )
        return self._model

    def transcribe(
        self,
        audio_bytes: bytes,
        audio_format: str,
        filename: str,
        language: str,
        duration_hint: float | None = None,
    ) -> TranscriptionResult:
        model = self._load_model()
        suffix = f".{audio_format}" if audio_format else ".wav"
        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            raw_segments, info = model.transcribe(
                tmp_path,
                language=language or None,
                word_timestamps=True,
                vad_filter=True,
            )

            segments: list[TranscriptSegment] = []
            words: list[WordTimestamp] = []
            text_parts: list[str] = []

            for seg in raw_segments:
                seg_text = (seg.text or "").strip()
                if seg_text:
                    text_parts.append(seg_text)
                segments.append(
                    TranscriptSegment(
                        start=round(float(seg.start), 3),
                        end=round(float(seg.end), 3),
                        text=seg_text,
                        avg_logprob=round(float(seg.avg_logprob), 4)
                        if getattr(seg, "avg_logprob", None) is not None
                        else None,
                    )
                )
                for w in getattr(seg, "words", None) or []:
                    token = (w.word or "").strip()
                    if token:
                        words.append(
                            WordTimestamp(
                                word=token,
                                start=round(float(w.start), 3),
                                end=round(float(w.end), 3),
                                probability=round(float(w.probability), 4)
                                if getattr(w, "probability", None) is not None
                                else None,
                            )
                        )

            full_text = " ".join(text_parts).strip()
            duration = float(getattr(info, "duration", 0.0) or duration_hint or 0.0)
            detected_lang = str(getattr(info, "language", language or "en"))
            lang_prob = getattr(info, "language_probability", None)

            return TranscriptionResult(
                text=full_text,
                language=detected_lang,
                language_probability=round(float(lang_prob), 4) if lang_prob is not None else None,
                duration_seconds=round(duration, 3),
                word_count=len(full_text.split()) if full_text else 0,
                provider=self.name,
                audio_format=audio_format,
                is_empty=not bool(full_text),
                segments=segments,
                words=words,
                metadata={"model_size": self.config.whisper_model_size},
            )
        except (ProviderUnavailableError, AudioValidationError):
            raise
        except Exception as exc:
            raise TranscriptionError(f"faster-whisper transcription failed: {exc}") from exc
        finally:
            if tmp_path:
                Path(tmp_path).unlink(missing_ok=True)


class OpenAIWhisperAPIProvider:
    """Cloud STT provider using OpenAI's Audio Transcriptions REST API."""

    name = "openai"

    def __init__(self, config: STTConfig) -> None:
        self.config = config

    def transcribe(
        self,
        audio_bytes: bytes,
        audio_format: str,
        filename: str,
        language: str,
        duration_hint: float | None = None,
    ) -> TranscriptionResult:
        if not self.config.openai_api_key:
            raise ConfigurationError(
                "OPENAI_API_KEY environment variable is required for STT_PROVIDER=openai."
            )

        url = f"{self.config.openai_base_url}/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self.config.openai_api_key}"}
        mime = CONTENT_TYPES.get(audio_format, "application/octet-stream")
        files = {"file": (filename, audio_bytes, mime)}
        data = {
            "model": self.config.openai_stt_model,
            "response_format": "verbose_json",
            "timestamp_granularities[]": ["word", "segment"],
        }
        if language:
            data["language"] = language

        try:
            response = requests.post(
                url,
                headers=headers,
                files=files,
                data=data,
                timeout=self.config.request_timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise TranscriptionError(f"OpenAI Whisper API request failed: {exc}") from exc
        except ValueError as exc:
            raise TranscriptionError(f"OpenAI Whisper API returned invalid JSON: {exc}") from exc

        text = str(payload.get("text", "")).strip()
        duration = float(payload.get("duration") or duration_hint or 0.0)
        segments = [
            TranscriptSegment(
                start=round(float(seg.get("start", 0.0)), 3),
                end=round(float(seg.get("end", 0.0)), 3),
                text=str(seg.get("text", "")).strip(),
                avg_logprob=round(float(seg["avg_logprob"]), 4)
                if seg.get("avg_logprob") is not None
                else None,
            )
            for seg in payload.get("segments", [])
        ]
        words = [
            WordTimestamp(
                word=str(w.get("word", "")).strip(),
                start=round(float(w.get("start", 0.0)), 3),
                end=round(float(w.get("end", 0.0)), 3),
            )
            for w in payload.get("words", [])
            if str(w.get("word", "")).strip()
        ]
        return TranscriptionResult(
            text=text,
            language=str(payload.get("language") or language or "en"),
            duration_seconds=round(duration, 3),
            word_count=len(text.split()) if text else 0,
            provider=self.name,
            audio_format=audio_format,
            is_empty=not bool(text),
            segments=segments,
            words=words,
            metadata={"model": self.config.openai_stt_model},
        )


class DeepgramAPIProvider:
    """Cloud STT provider using Deepgram's REST API (Nova-3 by default)."""

    name = "deepgram"

    def __init__(self, config: STTConfig) -> None:
        self.config = config

    def transcribe(
        self,
        audio_bytes: bytes,
        audio_format: str,
        filename: str,
        language: str,
        duration_hint: float | None = None,
    ) -> TranscriptionResult:
        if not self.config.deepgram_api_key:
            raise ConfigurationError(
                "DEEPGRAM_API_KEY environment variable is required for STT_PROVIDER=deepgram."
            )

        url = "https://api.deepgram.com/v1/listen"
        params = {
            "model": self.config.deepgram_model,
            "smart_format": "true",
            "punctuate": "true",
            "filler_words": "true",
        }
        if language:
            params["language"] = language
        headers = {
            "Authorization": f"Token {self.config.deepgram_api_key}",
            "Content-Type": CONTENT_TYPES.get(audio_format, "application/octet-stream"),
        }

        try:
            response = requests.post(
                url,
                params=params,
                headers=headers,
                data=audio_bytes,
                timeout=self.config.request_timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as exc:
            raise TranscriptionError(f"Deepgram API request failed: {exc}") from exc
        except ValueError as exc:
            raise TranscriptionError(f"Deepgram API returned invalid JSON: {exc}") from exc

        results = payload.get("results") or {}
        channels = results.get("channels") or []
        alt = (channels[0].get("alternatives") or [{}])[0] if channels else {}
        text = str(alt.get("transcript", "")).strip()
        duration = float((payload.get("metadata") or {}).get("duration") or duration_hint or 0.0)
        words = [
            WordTimestamp(
                word=str(w.get("punctuated_word") or w.get("word") or "").strip(),
                start=round(float(w.get("start", 0.0)), 3),
                end=round(float(w.get("end", 0.0)), 3),
                probability=round(float(w["confidence"]), 4)
                if w.get("confidence") is not None
                else None,
            )
            for w in alt.get("words", [])
            if str(w.get("word", "")).strip()
        ]
        segments = (
            [TranscriptSegment(start=0.0, end=round(duration, 3), text=text)]
            if text
            else []
        )
        return TranscriptionResult(
            text=text,
            language=language or "en",
            duration_seconds=round(duration, 3),
            word_count=len(text.split()) if text else 0,
            provider=self.name,
            audio_format=audio_format,
            is_empty=not bool(text),
            segments=segments,
            words=words,
            metadata={"model": self.config.deepgram_model},
        )


class MockSTTProvider:
    """Explicit test double for unit tests and offline integration checks."""

    name = "mock"

    def __init__(
        self,
        transcript: str = "",
        words: list[WordTimestamp] | None = None,
        language: str = "en",
    ) -> None:
        self.transcript = transcript.strip()
        self.words = words or []
        self.language = language

    def transcribe(
        self,
        audio_bytes: bytes,
        audio_format: str,
        filename: str,
        language: str,
        duration_hint: float | None = None,
    ) -> TranscriptionResult:
        duration = round(float(duration_hint or 0.0), 3)
        segments = (
            [TranscriptSegment(start=0.0, end=duration, text=self.transcript)]
            if self.transcript
            else []
        )
        return TranscriptionResult(
            text=self.transcript,
            language=language or self.language,
            language_probability=1.0,
            duration_seconds=duration,
            word_count=len(self.transcript.split()) if self.transcript else 0,
            provider=self.name,
            audio_format=audio_format,
            is_empty=not bool(self.transcript),
            segments=segments,
            words=list(self.words),
        )


def build_stt_provider(config: STTConfig) -> STTProvider:
    """Instantiate the configured STT provider from ``STTConfig``."""
    provider = config.provider.lower()
    if provider == "faster_whisper":
        return FasterWhisperProvider(config)
    if provider == "openai":
        return OpenAIWhisperAPIProvider(config)
    if provider == "deepgram":
        return DeepgramAPIProvider(config)
    raise ConfigurationError(
        f"Unsupported STT_PROVIDER '{config.provider}'. "
        "Supported values: faster_whisper, openai, deepgram."
    )


class SpeechToTextService:
    """High-level audio validation and transcription service.

    Parameters
    ----------
    config:
        Optional ``STTConfig``; defaults to ``STTConfig.from_env()``.
    provider:
        Optional injected ``STTProvider`` (useful for testing or custom models).
    """

    def __init__(
        self,
        config: STTConfig | None = None,
        provider: STTProvider | None = None,
    ) -> None:
        self.config = config or STTConfig.from_env()
        self._provider = provider

    @property
    def provider(self) -> STTProvider:
        if self._provider is None:
            self._provider = build_stt_provider(self.config)
        return self._provider

    def validate_audio(
        self,
        audio_bytes: bytes,
        filename: str,
    ) -> tuple[str, dict[str, Any]]:
        """Validate audio bytes and format; return ``(format, metadata)``.

        Raises ``AudioValidationError`` for empty, oversized, unsupported, or
        corrupted audio files.
        """
        if not filename or not filename.strip():
            raise AudioValidationError("Audio filename with extension is required.")

        audio_format = _detect_format(filename)
        if audio_format not in self.config.allowed_formats:
            allowed = ", ".join(self.config.allowed_formats)
            raise AudioValidationError(
                f"Unsupported audio format '.{audio_format or 'unknown'}'. Allowed formats: {allowed}."
            )

        if not audio_bytes:
            raise AudioValidationError("Audio file is empty (0 bytes).")

        max_bytes = int(self.config.max_audio_size_mb * 1024 * 1024)
        if len(audio_bytes) > max_bytes:
            raise AudioValidationError(
                f"Audio file exceeds maximum allowed size of {self.config.max_audio_size_mb} MB."
            )

        _check_magic_bytes(audio_bytes, audio_format)

        metadata: dict[str, Any] = {"size_bytes": len(audio_bytes)}
        if audio_format == "wav":
            wav_meta = _inspect_wav_bytes(audio_bytes)
            metadata.update(wav_meta)
            if wav_meta["duration_seconds"] > self.config.max_audio_duration_seconds:
                raise AudioValidationError(
                    f"Audio duration ({wav_meta['duration_seconds']}s) exceeds maximum "
                    f"allowed duration ({self.config.max_audio_duration_seconds}s)."
                )
        return audio_format, metadata

    def transcribe_file(
        self,
        file_path: str | Path,
        language: str | None = None,
    ) -> TranscriptionResult:
        """Validate and transcribe an audio file from disk."""
        path = Path(file_path)
        if not path.exists() or not path.is_file():
            raise AudioValidationError(f"Audio file not found: {path}")
        return self.transcribe_bytes(
            audio_bytes=path.read_bytes(),
            filename=path.name,
            language=language,
        )

    def transcribe_bytes(
        self,
        audio_bytes: bytes,
        filename: str,
        language: str | None = None,
    ) -> TranscriptionResult:
        """Validate and transcribe raw audio bytes."""
        audio_format, metadata = self.validate_audio(audio_bytes, filename)
        target_language = (language if language is not None else self.config.language).strip().lower()
        duration_hint = metadata.get("duration_seconds")

        # Short-circuit completely silent WAV files instead of hallucinating text
        if metadata.get("is_silent"):
            return TranscriptionResult(
                text="",
                language=target_language or "en",
                duration_seconds=float(duration_hint or 0.0),
                word_count=0,
                provider=self._provider.name if self._provider else self.config.provider,
                audio_format=audio_format,
                is_empty=True,
                warnings=["Audio appears silent (no audible speech detected)."],
                metadata=metadata,
            )

        result = self.provider.transcribe(
            audio_bytes=audio_bytes,
            audio_format=audio_format,
            filename=filename,
            language=target_language,
            duration_hint=duration_hint,
        )
        result.metadata.update(metadata)
        if result.is_empty and not result.warnings:
            result.warnings.append("No speech was detected in the provided audio.")
        return result

