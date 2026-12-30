"""Fluency Analysis service for CommuniqAI (Phase 4).

Analyzes:
- Speaking speed (WPM) when audio duration is available.
- Filler words and hedge phrases.
- Speech pauses derived from word-level timestamps.
- Immediate word repetitions (e.g., "I I think", "the the API").
- Sentence continuity (fragment ratio and average sentence length).

Important nuance:
Speaking speed and pauses naturally vary by accent, thoughtfulness, topic
complexity, and speaking style. They are reported as directional coaching
signals — NEVER as standalone judgments of a person's communication ability.
"""

from __future__ import annotations

import re

from ai_engine.exceptions import InvalidInputError
from ai_engine.schemas import (
    FillerWordOccurrence,
    FluencyAnalysisResult,
    PauseEvent,
    TranscriptionResult,
    WordTimestamp,
)

# Ordered longest-first so multi-word fillers match before single tokens
FILLER_PHRASES: tuple[str, ...] = (
    "you know what i mean",
    "at the end of the day",
    "if that makes sense",
    "sort of like",
    "kind of like",
    "to be honest",
    "you know",
    "i mean",
    "kind of",
    "sort of",
    "or something",
    "so yeah",
    "okay so",
    "right so",
    "basically",
    "actually",
    "literally",
    "honestly",
    "umm",
    "uhh",
    "um",
    "uh",
    "er",
    "ah",
    "hmm",
    "like",
)

# Pause classification thresholds (seconds between consecutive words)
SHORT_PAUSE_MIN_SEC = 0.35
NOTABLE_PAUSE_MIN_SEC = 0.80
LONG_PAUSE_MIN_SEC = 1.50

# Gentle reference pacing band for conversational English interviews (WPM)
PACING_SLOW_MAX = 100.0
PACING_FAST_MIN = 160.0

_WORD_RE = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

# Words immediately before "like" that usually indicate verb/preference usage
_LIKE_VERB_PREDECESSORS: frozenset[str] = frozenset(
    {
        "i", "you", "we", "they", "he", "she", "people", "students",
        "don't", "do", "didn't", "did", "doesn't", "does",
        "would", "could", "should", "might", "will", "won't", "to",
        "also", "really", "always", "never", "still", "usually",
        "feels", "feel", "felt", "looks", "look", "looked",
        "sounds", "sound", "sounded", "seems", "seem", "seemed",
        "acts", "act", "works", "work", "just", "something", "nothing",
    }
)


def _is_filler_like(text_lower: str, start: int, end: int) -> bool:
    """Distinguish likely discourse filler 'like' from normal verb/comparison use."""
    before = text_lower[:start]
    after = text_lower[end:]
    # Punctuation-bounded ", like," or ", like " strongly signals a filler
    if before.rstrip().endswith(",") or after.lstrip().startswith(","):
        return True
    prev_tokens = _WORD_RE.findall(before)
    prev_word = prev_tokens[-1] if prev_tokens else ""
    if prev_word in _LIKE_VERB_PREDECESSORS:
        return False
    # Common filler anchors: "was like", "is like", "um like", "uh like", "mean like"
    if prev_word in {"um", "uh", "umm", "uhh", "er", "ah", "was", "were", "is", "are", "been", "so", "and", "but", "well", "mean", "know"}:
        return True
    # Otherwise avoid over-flagging ordinary English uses like "roles like backend"
    return False


def _detect_fillers(text: str) -> tuple[list[FillerWordOccurrence], int]:
    """Detect filler phrases in ``text`` without double-counting overlaps."""
    text_lower = text.lower()
    occupied_spans: list[tuple[int, int]] = []
    # Map word index approximately by counting words before span start
    occurrences: list[FillerWordOccurrence] = []
    total_count = 0

    for phrase in FILLER_PHRASES:
        pattern = re.compile(rf"\b{re.escape(phrase)}\b")
        indices: list[int] = []
        for match in pattern.finditer(text_lower):
            span = (match.start(), match.end())
            if any(not (span[1] <= s or span[0] >= e) for s, e in occupied_spans):
                continue
            if phrase == "like" and not _is_filler_like(text_lower, span[0], span[1]):
                continue
            occupied_spans.append(span)
            word_idx = len(_WORD_RE.findall(text_lower[: match.start()]))
            indices.append(word_idx)
        if indices:
            occurrences.append(
                FillerWordOccurrence(
                    phrase=phrase,
                    count=len(indices),
                    indices=sorted(indices),
                )
            )
            total_count += len(indices)

    occurrences.sort(key=lambda f: (-f.count, f.phrase))
    return occurrences, total_count


def _detect_immediate_repetitions(words: list[str]) -> list[str]:
    """Detect consecutive identical words (stutter/restart repetitions)."""
    repeats: list[str] = []
    for i in range(1, len(words)):
        prev_w = words[i - 1].lower()
        curr_w = words[i].lower()
        if curr_w == prev_w and len(curr_w) >= 1:
            repeats.append(f"{prev_w} {curr_w}")
    return repeats


def _detect_pauses(word_timestamps: list[WordTimestamp]) -> list[PauseEvent]:
    """Identify meaningful silence gaps between consecutive word timestamps."""
    pauses: list[PauseEvent] = []
    if len(word_timestamps) < 2:
        return pauses

    sorted_words = sorted(word_timestamps, key=lambda w: w.start)
    for prev_w, curr_w in zip(sorted_words, sorted_words[1:]):
        gap = round(curr_w.start - prev_w.end, 3)
        if gap < SHORT_PAUSE_MIN_SEC:
            continue
        if gap >= LONG_PAUSE_MIN_SEC:
            classification = "long"
        elif gap >= NOTABLE_PAUSE_MIN_SEC:
            classification = "notable"
        else:
            classification = "short"
        pauses.append(
            PauseEvent(
                start=round(prev_w.end, 3),
                end=round(curr_w.start, 3),
                duration_seconds=gap,
                classification=classification,
                after_word=prev_w.word,
                before_word=curr_w.word,
            )
        )
    return pauses


def _classify_pacing(wpm: float | None) -> str:
    if wpm is None:
        return "unknown"
    if wpm < PACING_SLOW_MAX:
        return "slow"
    if wpm > PACING_FAST_MIN:
        return "fast"
    return "conversational"


def _compute_sentence_continuity(text: str) -> tuple[int, float, float]:
    """Return ``(sentence_count, avg_sentence_length_words, continuity_ratio)``."""
    parts = [p.strip() for p in _SENTENCE_SPLIT_RE.split(text.strip()) if p.strip()]
    if not parts:
        return 0, 0.0, 0.0

    lengths = [len(_WORD_RE.findall(part)) for part in parts]
    avg_len = sum(lengths) / len(lengths)
    if len(parts) == 1 and lengths[0] >= 3:
        continuity_ratio = 1.0
    else:
        continuous = sum(1 for length in lengths if length >= 4)
        continuity_ratio = continuous / len(parts)
    return len(parts), round(avg_len, 1), round(continuity_ratio, 3)


def _compute_fluency_score(
    filler_ratio_percent: float,
    immediate_repeat_count: int,
    sentence_continuity_ratio: float,
    wpm: float | None,
    long_pause_count: int,
    pause_ratio_percent: float | None,
    has_timestamps: bool,
) -> float:
    """Compute a re-normalized fluency indicator score (0–100).

    See ``docs/SCORING_METHODOLOGY.md`` for exact formulas and caveats.
    """
    filler_sub = max(0.0, 100.0 - filler_ratio_percent * 8.0)
    repeat_sub = max(0.0, 100.0 - immediate_repeat_count * 15.0)
    continuity_sub = max(0.0, min(100.0, sentence_continuity_ratio * 100.0))

    weighted_sum = filler_sub * 0.35 + repeat_sub * 0.15 + continuity_sub * 0.20
    total_weight = 0.70

    if wpm is not None:
        if 105.0 <= wpm <= 155.0:
            pacing_sub = 100.0
        elif wpm < 105.0:
            pacing_sub = max(40.0, 100.0 - (105.0 - wpm) * 1.0)
        else:
            pacing_sub = max(40.0, 100.0 - (wpm - 155.0) * 1.0)
        weighted_sum += pacing_sub * 0.15
        total_weight += 0.15

    if has_timestamps and pause_ratio_percent is not None:
        excess_pause_ratio = max(0.0, pause_ratio_percent - 25.0)
        pause_sub = max(35.0, min(100.0, 100.0 - long_pause_count * 10.0 - excess_pause_ratio * 1.5))
        weighted_sum += pause_sub * 0.15
        total_weight += 0.15

    return round(max(0.0, min(100.0, weighted_sum / total_weight)), 1)


class FluencyAnalysisService:
    """Evaluates speaking pacing, fillers, pauses, repetitions, and continuity."""

    def analyze_transcription(self, transcription: TranscriptionResult) -> FluencyAnalysisResult:
        """Convenience method consuming a Phase 1 ``TranscriptionResult`` directly."""
        if not transcription or transcription.is_empty or not transcription.text.strip():
            raise InvalidInputError("Transcription is empty; cannot analyze fluency.")
        return self.analyze(
            text=transcription.text,
            duration_seconds=transcription.duration_seconds or None,
            word_timestamps=transcription.words or None,
        )

    def analyze(
        self,
        text: str,
        duration_seconds: float | None = None,
        word_timestamps: list[WordTimestamp] | None = None,
    ) -> FluencyAnalysisResult:
        """Analyze fluency from transcript text and optional audio timing metadata."""
        if not isinstance(text, str):
            raise InvalidInputError("Input text must be a string.")
        cleaned = text.strip()
        if not cleaned:
            raise InvalidInputError("Input text cannot be empty for fluency analysis.")

        if duration_seconds is not None and duration_seconds < 0:
            raise InvalidInputError("duration_seconds cannot be negative.")

        words = _WORD_RE.findall(cleaned)
        word_count = len(words)
        if word_count == 0:
            raise InvalidInputError("Input text contains no analyzable words.")

        # Speaking speed (only when audio duration is positive)
        valid_duration = duration_seconds if (duration_seconds and duration_seconds > 0) else None
        wpm = round((word_count / valid_duration) * 60.0, 1) if valid_duration else None
        pacing_label = _classify_pacing(wpm)

        # Filler words
        fillers, filler_count = _detect_fillers(cleaned)
        filler_ratio = round((filler_count / word_count) * 100.0, 2)

        # Immediate repetitions
        immediate_repeats = _detect_immediate_repetitions(words)

        # Speech pauses (requires word-level timestamps)
        has_timestamps = bool(word_timestamps and len(word_timestamps) >= 2)
        pauses = _detect_pauses(word_timestamps) if has_timestamps else []
        pause_count = len(pauses)
        long_pause_count = sum(1 for p in pauses if p.classification == "long")
        total_pause_sec = round(sum(p.duration_seconds for p in pauses), 3)
        pause_ratio = (
            round(min(100.0, (total_pause_sec / valid_duration) * 100.0), 1)
            if (has_timestamps and valid_duration)
            else None
        )

        # Sentence continuity
        sentence_count, avg_sent_len, continuity_ratio = _compute_sentence_continuity(cleaned)

        if has_timestamps and valid_duration:
            data_completeness = "full"
        elif valid_duration:
            data_completeness = "duration_only"
        else:
            data_completeness = "text_only"

        fluency_score = _compute_fluency_score(
            filler_ratio_percent=filler_ratio,
            immediate_repeat_count=len(immediate_repeats),
            sentence_continuity_ratio=continuity_ratio,
            wpm=wpm,
            long_pause_count=long_pause_count,
            pause_ratio_percent=pause_ratio,
            has_timestamps=has_timestamps,
        )

        return FluencyAnalysisResult(
            word_count=word_count,
            duration_seconds=round(valid_duration, 3) if valid_duration else None,
            speaking_speed_wpm=wpm,
            pacing_label=pacing_label,
            filler_word_count=filler_count,
            filler_ratio_percent=filler_ratio,
            filler_words=fillers,
            pause_count=pause_count,
            long_pause_count=long_pause_count,
            total_pause_duration_seconds=total_pause_sec,
            pause_ratio_percent=pause_ratio,
            pauses=pauses,
            immediate_word_repetitions=immediate_repeats,
            sentence_count=sentence_count,
            average_sentence_length_words=avg_sent_len,
            sentence_continuity_ratio=continuity_ratio,
            fluency_score=fluency_score,
            data_completeness=data_completeness,
        )
