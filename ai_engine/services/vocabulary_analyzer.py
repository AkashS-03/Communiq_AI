"""Vocabulary Analysis service for CommuniqAI (Phase 3).

Analyzes word diversity, lexical density, content-word repetition, and
opportunities to replace vague, informal, or repetitive phrases with stronger
context-appropriate alternatives for interviews and professional English.

Scoring methodology (documented in ``docs/SCORING_METHODOLOGY.md``):
- Diversity (40 pts): content-word unique ratio relative to a 0.78 target.
- Richness (25 pts): proportion of advanced/professional words (curated lexicon
  or words of length >= 7 letters) relative to a 0.30 target.
- Repetition control (20 pts): penalizes excess occurrences of repeated content
  words beyond twice per response (scaled lightly by length).
- Word-choice precision (15 pts): penalizes high rates of vague/weak words.
"""

from __future__ import annotations

import re
from collections import Counter

from ai_engine.exceptions import InvalidInputError
from ai_engine.schemas import (
    RepeatedWordItem,
    VocabularyAnalysisResult,
    WordSuggestion,
)

# Common English function words excluded from repetition and content-word counts
STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "the", "and", "or", "but", "if", "while", "as", "because",
        "of", "in", "on", "at", "to", "for", "from", "with", "by", "about",
        "into", "through", "over", "after", "before", "between", "out", "up",
        "down", "is", "am", "are", "was", "were", "be", "been", "being", "have",
        "has", "had", "do", "does", "did", "will", "would", "shall", "should",
        "can", "could", "may", "might", "must", "i", "me", "my", "mine", "we",
        "us", "our", "ours", "you", "your", "yours", "he", "him", "his", "she",
        "her", "hers", "it", "its", "they", "them", "their", "theirs", "this",
        "that", "these", "those", "who", "whom", "which", "what", "when",
        "where", "why", "how", "not", "no", "so", "than", "then", "also",
        "just", "very", "too", "only", "own", "same", "such", "more", "most",
        "some", "any", "each", "all", "both", "there", "here", "one", "two",
    }
)

# Representative professional & interview-ready vocabulary cues
PROFESSIONAL_WORDS: frozenset[str] = frozenset(
    {
        "accomplished", "achieve", "achieved", "adaptable", "analyze", "analyzed",
        "approach", "architect", "architected", "articulate", "assess", "automate",
        "automated", "collaborate", "collaborated", "collaboration", "communicate",
        "comprehensive", "confident", "consistent", "contribute", "contributed",
        "coordinate", "coordinated", "critical", "debugged", "deliver", "delivered",
        "demonstrate", "demonstrated", "deploy", "deployed", "design", "designed",
        "diagnose", "efficient", "enhance", "enhanced", "evaluate", "execute",
        "facilitate", "framework", "impact", "implement", "implemented", "improve",
        "improved", "initiative", "innovative", "insight", "integrate", "integrated",
        "iterate", "leadership", "maintainable", "measurable", "mentor", "mentored",
        "methodology", "migrate", "mitigate", "modular", "negotiate", "objective",
        "optimize", "optimized", "orchestrate", "outcome", "ownership", "prioritize",
        "proactive", "proficient", "quantify", "refactor", "reliable", "resilient",
        "resolve", "resolved", "responsibility", "robust", "scalable", "simplify",
        "solution", "stakeholder", "strategy", "streamline", "structured",
        "systematic", "troubleshoot", "validate", "validated", "versatile",
    }
)

# Ordered from multi-word phrases to single words so longer phrases match cleanly
_UPGRADE_RULES: list[tuple[str, list[str], str, str]] = [
    (
        "very good",
        ["excellent", "outstanding", "strong", "effective"],
        "Replace 'very good' with a more specific and impactful adjective.",
        "interview",
    ),
    (
        "very bad",
        ["poor", "suboptimal", "ineffective", "critical"],
        "A precise adjective conveys the severity more professionally.",
        "interview",
    ),
    (
        "very big",
        ["substantial", "significant", "large-scale", "major"],
        "Stronger adjectives communicate scale more clearly.",
        "general",
    ),
    (
        "very important",
        ["crucial", "essential", "critical", "vital"],
        "Single strong adjectives sound more confident and concise.",
        "interview",
    ),
    (
        "very fast",
        ["rapid", "swift", "responsive", "high-speed"],
        "Use a sharper adjective to describe speed or performance.",
        "general",
    ),
    (
        "very hard",
        ["challenging", "demanding", "complex", "rigorous"],
        "In interviews, 'challenging' sounds more constructive than 'very hard'.",
        "interview",
    ),
    (
        "a lot of",
        ["numerous", "several", "extensive", "a wide range of"],
        "Quantifiers like 'several' or 'extensive' sound more polished than 'a lot of'.",
        "academic",
    ),
    (
        "kind of",
        ["somewhat", "partially", "relatively"],
        "Replacing 'kind of' removes hedging and strengthens your statement.",
        "general",
    ),
    (
        "sort of",
        ["somewhat", "largely", "in part"],
        "Replacing 'sort of' makes your explanation sound more assured.",
        "general",
    ),
    (
        "things",
        ["aspects", "tasks", "features", "components", "factors"],
        "'Things' is vague; name the exact noun (e.g., features, responsibilities).",
        "interview",
    ),
    (
        "stuff",
        ["tasks", "materials", "details", "deliverables", "concepts"],
        "'Stuff' is informal for placement interviews; use a specific noun.",
        "interview",
    ),
    (
        "good",
        ["strong", "proficient", "capable", "effective", "solid"],
        "Where appropriate, choose a word that highlights *how* something was good.",
        "general",
    ),
    (
        "nice",
        ["pleasant", "effective", "well-structured", "valuable", "positive"],
        "'Nice' is overly generic in professional or interview answers.",
        "general",
    ),
    (
        "big",
        ["significant", "major", "substantial", "large-scale"],
        "More precise modifiers make impact statements stronger.",
        "general",
    ),
    (
        "got",
        ["received", "earned", "obtained", "achieved", "gained"],
        "Replace 'got' with a stronger action verb showing how you acquired it.",
        "interview",
    ),
    (
        "fix",
        ["resolve", "troubleshoot", "debug", "remediate", "address"],
        "Stronger technical/professional verbs better describe problem solving.",
        "interview",
    ),
    (
        "helped",
        ["supported", "collaborated with", "assisted", "contributed to", "enabled"],
        "Specific action verbs clarify your individual contribution on a team.",
        "interview",
    ),
    (
        "maybe",
        ["potentially", "possibly", "likely", "perhaps"],
        "Slightly more formal alternatives fit interview discussions better.",
        "general",
    ),
    (
        "really",
        ["genuinely", "significantly", "particularly", "strongly"],
        "Frequent use of 'really' weakens emphasis; vary your intensifiers.",
        "general",
    ),
]

_TOKEN_RE = re.compile(r"[a-zA-Z]+(?:'[a-zA-Z]+)?")


def _tokenize(text: str) -> list[str]:
    return [tok.lower() for tok in _TOKEN_RE.findall(text)]


def _find_word_suggestions(text_lower: str) -> tuple[list[WordSuggestion], int]:
    """Identify weak/informal phrases without double-counting nested matches."""
    occupied_spans: list[tuple[int, int]] = []
    suggestions: list[WordSuggestion] = []
    total_hits = 0

    for phrase, alternatives, reason, category in _UPGRADE_RULES:
        pattern = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
        matches = []
        for match in pattern.finditer(text_lower):
            span = (match.start(), match.end())
            if any(not (span[1] <= s or span[0] >= e) for s, e in occupied_spans):
                continue
            occupied_spans.append(span)
            matches.append(match)
        if matches:
            count = len(matches)
            total_hits += count
            suggestions.append(
                WordSuggestion(
                    original=phrase,
                    occurrences=count,
                    alternatives=list(alternatives),
                    reason=reason,
                    context_category=category,
                )
            )
    return suggestions, total_hits


def _find_repeated_words(content_tokens: list[str]) -> list[RepeatedWordItem]:
    if not content_tokens:
        return []
    counts = Counter(content_tokens)
    total = len(content_tokens)
    repeated: list[RepeatedWordItem] = []

    for word, count in counts.most_common():
        ratio = (count / total) * 100.0
        # Flag words used 3+ times, or 2+ times when dominating a short answer (>= 12 words)
        if count >= 3 or (total >= 12 and count >= 2 and ratio >= 15.0):
            repeated.append(
                RepeatedWordItem(
                    word=word,
                    count=count,
                    ratio_percent=round(ratio, 1),
                )
            )
    return repeated


def _compute_vocabulary_score(
    content_tokens: list[str],
    unique_content_count: int,
    advanced_count: int,
    repeated_items: list[RepeatedWordItem],
    weak_hits: int,
) -> float:
    content_total = len(content_tokens)
    if content_total == 0:
        return 0.0

    # 1. Lexical diversity (40 pts)
    content_ttr = unique_content_count / content_total
    diversity_pts = min(1.0, content_ttr / 0.78) * 40.0

    # 2. Richness / professional vocabulary (25 pts)
    advanced_ratio = advanced_count / content_total
    richness_pts = min(1.0, advanced_ratio / 0.30) * 25.0

    # 3. Repetition control (20 pts)
    excess_repeats = sum(max(0, item.count - 2) for item in repeated_items)
    repeat_penalty = min(20.0, (excess_repeats / max(content_total / 15.0, 1.0)) * 4.0)
    repetition_pts = max(0.0, 20.0 - repeat_penalty)

    # 4. Word-choice precision (15 pts)
    weak_penalty = min(15.0, (weak_hits / max(content_total, 10)) * 45.0)
    precision_pts = max(0.0, 15.0 - weak_penalty)

    total_score = diversity_pts + richness_pts + repetition_pts + precision_pts
    return round(max(0.0, min(100.0, total_score)), 1)


class VocabularyAnalysisService:
    """Evaluates vocabulary richness, repetition, and contextual upgrade options."""

    def analyze(self, text: str) -> VocabularyAnalysisResult:
        """Analyze vocabulary usage in ``text`` and return structured insights."""
        if not isinstance(text, str):
            raise InvalidInputError("Input text must be a string.")
        cleaned = text.strip()
        if not cleaned:
            raise InvalidInputError("Input text cannot be empty for vocabulary analysis.")

        tokens = _tokenize(cleaned)
        if not tokens:
            raise InvalidInputError("Input text contains no analyzable words.")

        total_words = len(tokens)
        unique_words = len(set(tokens))
        content_tokens = [tok for tok in tokens if tok not in STOPWORDS and len(tok) > 1]
        unique_content_words = len(set(content_tokens))

        ttr = unique_words / total_words
        lexical_density = len(content_tokens) / total_words
        avg_word_length = sum(len(tok) for tok in tokens) / total_words

        advanced_tokens = [
            tok for tok in content_tokens if tok in PROFESSIONAL_WORDS or len(tok) >= 7
        ]
        advanced_count = len(advanced_tokens)

        repeated_items = _find_repeated_words(content_tokens)
        suggestions, weak_hits = _find_word_suggestions(cleaned.lower())
        vocab_score = _compute_vocabulary_score(
            content_tokens=content_tokens,
            unique_content_count=unique_content_words,
            advanced_count=advanced_count,
            repeated_items=repeated_items,
            weak_hits=weak_hits,
        )

        notes: list[str] = []
        if total_words < 10:
            notes.append(
                "Short response detected; speaking 2–3 complete sentences enables a "
                "more reliable vocabulary diversity assessment."
            )
        if repeated_items:
            top_words = ", ".join(f"'{r.word}' ({r.count}x)" for r in repeated_items[:3])
            notes.append(f"Frequently repeated content words: {top_words}.")
        if suggestions:
            notes.append(
                f"Found {len(suggestions)} word-choice upgrade opportunity/opportunities "
                "for stronger professional clarity."
            )
        if not repeated_items and not suggestions and len(content_tokens) >= 6:
            notes.append("Strong variety with minimal repetition and clear word choice.")

        return VocabularyAnalysisResult(
            total_words=total_words,
            unique_words=unique_words,
            content_words=len(content_tokens),
            unique_content_words=unique_content_words,
            type_token_ratio=round(ttr, 3),
            lexical_density=round(lexical_density, 3),
            average_word_length=round(avg_word_length, 2),
            advanced_word_count=advanced_count,
            vocabulary_score=vocab_score,
            repeated_words=repeated_items,
            word_suggestions=suggestions,
            notes=notes,
        )

