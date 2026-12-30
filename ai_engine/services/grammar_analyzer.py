"""Grammar Analysis service for CommuniqAI (Phase 2).

Supports two backends selected via ``GrammarConfig.backend``:
- ``rule_based``: Zero-dependency deterministic analyzer covering common student
  and interview English mistakes (subject-verb agreement, tense auxiliaries,
  articles, redundancies, double negatives, capitalization, punctuation, and
  sentence-structure checks). Always available offline.
- ``languagetool``: Optional integration with ``language-tool-python`` when
  installed in Docker/local environments.
- ``auto`` (default): Uses ``languagetool`` if installed, otherwise cleanly
  uses ``rule_based``.

Scoring methodology (documented in ``docs/SCORING_METHODOLOGY.md``):
- Severity weights: ``low = 0.75``, ``medium = 1.5``, ``high = 2.5``.
- ``weighted_penalty = sum(weight for each issue)``
- ``effective_words = max(word_count, 15)``
- ``grammar_score = clamp(100 - (weighted_penalty / effective_words) * 100, 0, 100)``
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from ai_engine.config import GrammarConfig
from ai_engine.exceptions import InvalidInputError, ProviderUnavailableError
from ai_engine.schemas import GrammarAnalysisResult, GrammarIssue

SEVERITY_WEIGHTS: dict[str, float] = {
    "low": 0.75,
    "medium": 1.5,
    "high": 2.5,
}

# Words that start with a vowel letter but a consonant sound ("a university")
_CONSONANT_SOUND_VOWEL_PREFIXES = (
    "uni", "use", "usu", "eur", "one", "once", "util", "ubiqu",
)
# Common words that start with silent 'h' ("an hour")
_SILENT_H_WORDS = {"hour", "hours", "honest", "honor", "honour", "heir", "herb"}

_IRREGULAR_AFTER_DID = {
    "went": "go",
    "came": "come",
    "saw": "see",
    "did": "do",
    "ate": "eat",
    "gave": "give",
    "took": "take",
    "made": "make",
    "knew": "know",
    "wrote": "write",
    "spoke": "speak",
    "broke": "break",
    "ran": "run",
    "got": "get",
    "had": "have",
    "was": "be",
    "were": "be",
    "told": "tell",
    "said": "say",
    "thought": "think",
    "bought": "buy",
    "brought": "bring",
    "found": "find",
    "left": "leave",
    "felt": "feel",
}

_PAST_PARTICIPLE_FIXES = {
    "went": "gone",
    "saw": "seen",
    "did": "done",
    "ate": "eaten",
    "wrote": "written",
    "spoke": "spoken",
    "broke": "broken",
    "took": "taken",
    "gave": "given",
    "knew": "known",
    "came": "come",
    "ran": "run",
    "drank": "drunk",
    "began": "begun",
}


@dataclass(frozen=True)
class _RegexRule:
    rule_id: str
    category: str
    pattern: re.Pattern[str]
    replacement: str | Callable[[re.Match[str]], str]
    message: str
    explanation: str
    severity: str = "medium"


def _match_case(original: str, replacement: str) -> str:
    if not original or not replacement:
        return replacement
    if original.isupper() and len(original) > 1:
        return replacement.upper()
    if original[0].isupper():
        return replacement[0].upper() + replacement[1:]
    return replacement


def _fix_did_verb(match: re.Match[str]) -> str:
    prefix = match.group(1)
    verb = match.group(2).lower()
    return f"{prefix} {_IRREGULAR_AFTER_DID.get(verb, verb)}"


def _fix_have_participle(match: re.Match[str]) -> str:
    aux = match.group(1)
    verb = match.group(2).lower()
    return f"{aux} {_PAST_PARTICIPLE_FIXES.get(verb, verb)}"


def _fix_a_an(match: re.Match[str]) -> str:
    article = match.group(1)
    word = match.group(2)
    lower = word.lower()
    needs_an = (
        (lower[0] in "aeiou" and not lower.startswith(_CONSONANT_SOUND_VOWEL_PREFIXES))
        or lower in _SILENT_H_WORDS
    )
    desired = "an" if needs_an else "a"
    return f"{_match_case(article, desired)} {word}"


def _build_rules() -> list[_RegexRule]:
    did_verbs = "|".join(_IRREGULAR_AFTER_DID.keys())
    pp_verbs = "|".join(_PAST_PARTICIPLE_FIXES.keys())
    return [
        # --- Subject-Verb Agreement ---
        _RegexRule(
            rule_id="SVA_HE_SHE_IT_DONT",
            category="subject_verb_agreement",
            pattern=re.compile(r"\b(he|she|it)\s+(don't|do not)\b", re.IGNORECASE),
            replacement=lambda m: f"{m.group(1)} {'doesn\'t' if '\'' in m.group(2) else 'does not'}",
            message="Subject-verb agreement error with third-person singular subject.",
            explanation="Use 'doesn't' or 'does not' with singular subjects like 'he', 'she', or 'it'.",
            severity="high",
        ),
        _RegexRule(
            rule_id="SVA_SINGULAR_HAVE",
            category="subject_verb_agreement",
            pattern=re.compile(r"\b(he|she|it|everyone|everybody|someone|nobody)\s+have\b", re.IGNORECASE),
            replacement=lambda m: f"{m.group(1)} has",
            message="Use 'has' instead of 'have' with a singular subject.",
            explanation="Third-person singular pronouns and indefinite pronouns take the singular verb 'has'.",
            severity="high",
        ),
        _RegexRule(
            rule_id="SVA_PLURAL_IS",
            category="subject_verb_agreement",
            pattern=re.compile(r"\b(they|we|you)\s+is\b", re.IGNORECASE),
            replacement=lambda m: f"{m.group(1)} are",
            message="Use 'are' instead of 'is' with plural/second-person subjects.",
            explanation="The subjects 'they', 'we', and 'you' always pair with 'are', not 'is'.",
            severity="high",
        ),
        _RegexRule(
            rule_id="SVA_PLURAL_WAS",
            category="subject_verb_agreement",
            pattern=re.compile(r"\b(they|we|you)\s+was\b", re.IGNORECASE),
            replacement=lambda m: f"{m.group(1)} were",
            message="Use 'were' instead of 'was' with plural/second-person subjects.",
            explanation="In past tense, use 'were' with 'they', 'we', and 'you'.",
            severity="high",
        ),
        _RegexRule(
            rule_id="SVA_I_AM_AGREE",
            category="verb_form",
            pattern=re.compile(r"\b(i am|i'm)\s+agree\b", re.IGNORECASE),
            replacement=lambda m: _match_case(m.group(1), "I agree"),
            message="Unnecessary auxiliary verb before 'agree'.",
            explanation="'Agree' is already a verb, so say 'I agree' rather than 'I am agree'.",
            severity="medium",
        ),
        # --- Tense & Auxiliary Verbs ---
        _RegexRule(
            rule_id="TENSE_DID_PAST",
            category="tense",
            pattern=re.compile(rf"\b(did|didn't|did not)\s+({did_verbs})\b", re.IGNORECASE),
            replacement=_fix_did_verb,
            message="Use the base form of the verb after 'did'/'didn't'.",
            explanation="Because 'did' already marks the past tense, the following main verb stays in its base form (e.g., 'didn't go', not 'didn't went').",
            severity="high",
        ),
        _RegexRule(
            rule_id="TENSE_HAVE_PAST",
            category="tense",
            pattern=re.compile(rf"\b(has|have|had)\s+({pp_verbs})\b", re.IGNORECASE),
            replacement=_fix_have_participle,
            message="Use the past participle form after 'has'/'have'/'had'.",
            explanation="Perfect tenses require the past participle (e.g., 'have gone', 'has written'), not the simple past form.",
            severity="high",
        ),
        _RegexRule(
            rule_id="MODAL_COULD_OF",
            category="verb_form",
            pattern=re.compile(r"\b(could|would|should|must|might)\s+of\b", re.IGNORECASE),
            replacement=lambda m: f"{m.group(1)} have",
            message="Replace 'of' with 'have' after modal verbs.",
            explanation="The spoken contraction 'could've' sounds like 'could of', but the correct written form is 'could have'.",
            severity="medium",
        ),
        # --- Interview & Student Common Errors ---
        _RegexRule(
            rule_id="INTRO_MYSELF",
            category="sentence_structure",
            pattern=re.compile(r"\b[Mm]yself\s+([A-Z][a-z]+)\b"),
            replacement=lambda m: f"My name is {m.group(1)}",
            message="Avoid introducing yourself with 'Myself <Name>'.",
            explanation="In formal interviews, introduce yourself with 'My name is ...' or 'I am ...' because 'myself' is a reflexive pronoun.",
            severity="medium",
        ),
        _RegexRule(
            rule_id="REDUNDANT_REVERT_BACK",
            category="redundancy",
            pattern=re.compile(r"\brevert\s+back\b", re.IGNORECASE),
            replacement=lambda m: _match_case(m.group(0), "reply"),
            message="Redundant phrase 'revert back'.",
            explanation="'Revert' already implies returning; prefer 'reply', 'respond', or 'get back' in professional English.",
            severity="low",
        ),
        _RegexRule(
            rule_id="REDUNDANT_RETURN_BACK",
            category="redundancy",
            pattern=re.compile(r"\breturn\s+back\b", re.IGNORECASE),
            replacement=lambda m: _match_case(m.group(0), "return"),
            message="Redundant word 'back' after 'return'.",
            explanation="'Return' already means 'go back', so 'back' is unnecessary.",
            severity="low",
        ),
        _RegexRule(
            rule_id="REDUNDANT_DISCUSS_ABOUT",
            category="preposition",
            pattern=re.compile(r"\b(discuss|discussed|discussing)\s+about\b", re.IGNORECASE),
            replacement=lambda m: m.group(1),
            message="Unnecessary preposition 'about' after 'discuss'.",
            explanation="'Discuss' is a transitive verb; say 'discuss the project' rather than 'discuss about the project'.",
            severity="medium",
        ),
        _RegexRule(
            rule_id="DOUBLE_COMPARATIVE",
            category="comparative",
            pattern=re.compile(r"\bmore\s+(better|worse|easier|faster|stronger|bigger|smarter)\b", re.IGNORECASE),
            replacement=lambda m: _match_case(m.group(0), m.group(1).lower()),
            message="Avoid double comparatives like 'more better'.",
            explanation="Words ending in '-er' (and 'better'/'worse') already express comparison, so do not add 'more'.",
            severity="medium",
        ),
        _RegexRule(
            rule_id="PREPOSITION_LOOKING_FORWARD",
            category="preposition",
            pattern=re.compile(r"\blooking\s+forward\s+to\s+hear\b", re.IGNORECASE),
            replacement=lambda m: _match_case(m.group(0), "looking forward to hearing"),
            message="Use gerund (-ing) form after 'looking forward to'.",
            explanation="Here 'to' is a preposition, so it must be followed by a verb ending in '-ing' ('hearing', 'working', 'meeting').",
            severity="medium",
        ),
        _RegexRule(
            rule_id="PREP_GOOD_IN",
            category="preposition",
            pattern=re.compile(r"\bgood\s+in\s+(coding|programming|communication|python|java|math|english|problem[\s-]solving)\b", re.IGNORECASE),
            replacement=lambda m: f"{_match_case(m.group(0).split()[0], 'good')} at {m.group(1)}",
            message="Use 'good at' rather than 'good in' for skills.",
            explanation="When talking about abilities or skills, standard English uses the preposition 'at' (e.g., 'good at Python').",
            severity="low",
        ),
        _RegexRule(
            rule_id="COUNTABLE_INFORMATIONS",
            category="noun_countability",
            pattern=re.compile(r"\b(informations|advices|feedbacks|knowledges|equipments)\b", re.IGNORECASE),
            replacement=lambda m: _match_case(m.group(1), m.group(1).lower()[:-1]),
            message="Uncountable noun should not be pluralized.",
            explanation="Words such as 'information', 'advice', 'feedback', 'knowledge', and 'equipment' are uncountable in standard English.",
            severity="medium",
        ),
        # --- Double Negatives & Contractions ---
        _RegexRule(
            rule_id="DOUBLE_NEGATIVE_NO",
            category="negation",
            pattern=re.compile(r"\b(don't|doesn't|didn't|can't|won't)\s+have\s+no\b", re.IGNORECASE),
            replacement=lambda m: f"{m.group(1)} have any",
            message="Double negative detected.",
            explanation="In standard professional English, avoid combining two negatives; use 'any' after 'don't have' / 'didn't have'.",
            severity="high",
        ),
        _RegexRule(
            rule_id="LOWERCASE_PRONOUN_I",
            category="capitalization",
            pattern=re.compile(r"(?<![A-Za-z])i(?=\s|$|[.,!?;:])"),
            replacement="I",
            message="Capitalize the pronoun 'I'.",
            explanation="The first-person singular pronoun 'I' is always capitalized in English.",
            severity="low",
        ),
        # --- Repeated Adjacent Word ---
        _RegexRule(
            rule_id="ADJACENT_DUPLICATE",
            category="repetition",
            pattern=re.compile(r"\b([a-zA-Z]{2,})\s+\1\b", re.IGNORECASE),
            replacement=lambda m: m.group(1),
            message="Accidental repeated adjacent word.",
            explanation="The same word appears twice in a row. Remove the duplicate for cleaner phrasing.",
            severity="low",
        ),
    ]


_RULES = _build_rules()
_ARTICLE_PATTERN = re.compile(r"\b(a|an)\s+([a-zA-Z]+)\b", re.IGNORECASE)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _split_sentences(text: str) -> list[str]:
    cleaned = text.strip()
    if not cleaned:
        return []
    parts = [p.strip() for p in _SENTENCE_SPLIT.split(cleaned) if p.strip()]
    return parts


def _count_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?", text))


def _check_article_mismatch(text: str) -> list[GrammarIssue]:
    issues: list[GrammarIssue] = []
    for match in _ARTICLE_PATTERN.finditer(text):
        original = match.group(0)
        fixed = _fix_a_an(match)
        if fixed.lower() != original.lower():
            article_orig = match.group(1).lower()
            word = match.group(2)
            expected = fixed.split()[0].lower()
            issues.append(
                GrammarIssue(
                    category="articles",
                    message=f"Use '{expected}' before '{word}'.",
                    explanation=(
                        f"Choose 'a' or 'an' based on the opening sound of '{word}', "
                        f"not just its spelling."
                    ),
                    original_text=original,
                    suggestion=fixed,
                    start_offset=match.start(),
                    end_offset=match.end(),
                    severity="low",
                    rule_id="ARTICLE_SOUND_MISMATCH",
                    source="rule_based",
                )
            )
    return issues


def _check_sentence_structure(text: str) -> tuple[list[GrammarIssue], list[str]]:
    issues: list[GrammarIssue] = []
    notes: list[str] = []
    sentences = _split_sentences(text)

    offset_cursor = 0
    for idx, sent in enumerate(sentences, start=1):
        start_pos = text.find(sent, offset_cursor)
        if start_pos == -1:
            start_pos = offset_cursor
        offset_cursor = start_pos + len(sent)

        words = _count_words(sent)
        if words > 35:
            notes.append(
                f"Sentence {idx} is quite long ({words} words) and may be a run-on. "
                "Consider splitting it into two shorter, clearer sentences."
            )
        elif words <= 2 and sent.endswith(".") and idx == 1 and len(sentences) > 1:
            notes.append(
                f"Sentence {idx} ('{sent}') is very brief; expanding it slightly can add clarity."
            )

        # Missing initial capitalization
        if sent and sent[0].islower():
            issues.append(
                GrammarIssue(
                    category="capitalization",
                    message="Start the sentence with a capital letter.",
                    explanation="Standard English sentences begin with an uppercase letter.",
                    original_text=sent[0],
                    suggestion=sent[0].upper(),
                    start_offset=start_pos,
                    end_offset=start_pos + 1,
                    severity="low",
                    rule_id="SENTENCE_START_CAPS",
                    source="rule_based",
                )
            )

    stripped = text.rstrip()
    if stripped and stripped[-1] not in ".!?":
        notes.append(
            "Consider ending your response with terminal punctuation ('.', '?', or '!') "
            "to clarify sentence boundaries."
        )

    return issues, notes


def _deduplicate_non_overlapping(issues: list[GrammarIssue]) -> list[GrammarIssue]:
    """Keep highest-severity issues when spans overlap, sorted by offset."""
    priority = {"high": 3, "medium": 2, "low": 1}
    ranked = sorted(
        issues,
        key=lambda i: (-priority.get(i.severity, 1), i.start_offset, -(i.end_offset - i.start_offset)),
    )
    accepted: list[GrammarIssue] = []
    for issue in ranked:
        if any(not (issue.end_offset <= a.start_offset or issue.start_offset >= a.end_offset) for a in accepted):
            continue
        accepted.append(issue)
    accepted.sort(key=lambda i: i.start_offset)
    return accepted


def _apply_corrections(text: str, issues: list[GrammarIssue]) -> str:
    corrected = text
    for issue in sorted(issues, key=lambda i: i.start_offset, reverse=True):
        if 0 <= issue.start_offset < issue.end_offset <= len(corrected):
            corrected = corrected[: issue.start_offset] + issue.suggestion + corrected[issue.end_offset :]
    return corrected


def _compute_grammar_score(issues: list[GrammarIssue], word_count: int) -> tuple[float, float]:
    """Return ``(grammar_score, error_density_per_100_words)`` using documented formula."""
    if word_count <= 0:
        return 0.0, 0.0
    raw_penalty = sum(SEVERITY_WEIGHTS.get(issue.severity, 1.5) for issue in issues)
    effective_words = max(word_count, 15)
    score = max(0.0, min(100.0, 100.0 - (raw_penalty / effective_words) * 100.0))
    error_density = (len(issues) / word_count) * 100.0
    return round(score, 1), round(error_density, 2)


class GrammarAnalysisService:
    """Modular grammar & sentence-structure analyzer for spoken English transcripts."""

    def __init__(self, config: GrammarConfig | None = None) -> None:
        self.config = config or GrammarConfig.from_env()
        self._lt_tool: object | None = None

    def _get_languagetool(self) -> object | None:
        if self._lt_tool is not None:
            return self._lt_tool
        try:
            import language_tool_python  # type: ignore import-not-found
        except ImportError:
            if self.config.backend == "languagetool":
                raise ProviderUnavailableError(
                    "language-tool-python is not installed. Install it via "
                    "`pip install language-tool-python` or use GRAMMAR_BACKEND=rule_based."
                )
            return None
        self._lt_tool = language_tool_python.LanguageTool(self.config.language)
        return self._lt_tool

    def analyze(self, text: str) -> GrammarAnalysisResult:
        """Analyze ``text`` for grammatical issues, structure, and suggested corrections."""
        if not isinstance(text, str):
            raise InvalidInputError("Input text must be a string.")
        cleaned = text.strip()
        if not cleaned:
            raise InvalidInputError("Input text cannot be empty for grammar analysis.")

        use_lt = self.config.backend in ("languagetool", "auto")
        lt_tool = self._get_languagetool() if use_lt else None

        if lt_tool is not None:
            return self._analyze_with_languagetool(cleaned, lt_tool)
        return self._analyze_rule_based(cleaned)

    def _analyze_rule_based(self, text: str) -> GrammarAnalysisResult:
        issues: list[GrammarIssue] = []

        for rule in _RULES:
            for match in rule.pattern.finditer(text):
                original = match.group(0)
                suggestion = (
                    rule.replacement(match)
                    if callable(rule.replacement)
                    else rule.replacement
                )
                if suggestion != original:
                    issues.append(
                        GrammarIssue(
                            category=rule.category,
                            message=rule.message,
                            explanation=rule.explanation,
                            original_text=original,
                            suggestion=suggestion,
                            start_offset=match.start(),
                            end_offset=match.end(),
                            severity=rule.severity,
                            rule_id=rule.rule_id,
                            source="rule_based",
                        )
                    )

        issues.extend(_check_article_mismatch(text))
        struct_issues, structure_notes = _check_sentence_structure(text)
        issues.extend(struct_issues)

        accepted = _deduplicate_non_overlapping(issues)
        corrected = _apply_corrections(text, accepted)
        if corrected and corrected[-1] not in ".!?":
            corrected = f"{corrected}."

        word_count = _count_words(text)
        sentence_count = max(1, len(_split_sentences(text)))
        score, density = _compute_grammar_score(accepted, word_count)

        return GrammarAnalysisResult(
            original_text=text,
            corrected_text=corrected,
            issue_count=len(accepted),
            word_count=word_count,
            sentence_count=sentence_count,
            grammar_score=score,
            error_density_per_100_words=density,
            issues=accepted,
            structure_notes=structure_notes,
            analyzer_backend="rule_based",
        )

    def _analyze_with_languagetool(self, text: str, tool: object) -> GrammarAnalysisResult:
        matches = tool.check(text)  # type: ignore attr-defined
        issues: list[GrammarIssue] = []
        for m in matches:
            replacements = getattr(m, "replacements", []) or []
            suggestion = replacements[0] if replacements else text[m.offset : m.offset + m.errorLength]
            issues.append(
                GrammarIssue(
                    category=str(getattr(m, "category", "grammar")).lower(),
                    message=str(getattr(m, "message", "Grammar issue detected.")),
                    explanation=str(getattr(m, "message", "Review this phrase for standard English usage.")),
                    original_text=text[m.offset : m.offset + m.errorLength],
                    suggestion=suggestion,
                    start_offset=int(m.offset),
                    end_offset=int(m.offset + m.errorLength),
                    severity="medium",
                    rule_id=str(getattr(m, "ruleId", "")),
                    source="languagetool",
                )
            )
        accepted = _deduplicate_non_overlapping(issues)
        _, structure_notes = _check_sentence_structure(text)
        corrected = _apply_corrections(text, accepted)
        word_count = _count_words(text)
        sentence_count = max(1, len(_split_sentences(text)))
        score, density = _compute_grammar_score(accepted, word_count)

        return GrammarAnalysisResult(
            original_text=text,
            corrected_text=corrected,
            issue_count=len(accepted),
            word_count=word_count,
            sentence_count=sentence_count,
            grammar_score=score,
            error_density_per_100_words=density,
            issues=accepted,
            structure_notes=structure_notes,
            analyzer_backend="languagetool",
        )
