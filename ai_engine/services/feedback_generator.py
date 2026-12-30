"""Personalized Feedback generation service for CommuniqAI (Phase 6).

Synthesizes structured outputs from Grammar, Vocabulary, and Fluency services
into actionable, encouraging, evidence-based coaching feedback and exercises.

Overall score formula (documented in ``docs/SCORING_METHODOLOGY.md``):
- Grammar: 35%
- Vocabulary: 30%
- Fluency: 35% (re-normalized if fluency_score is unavailable)
"""

from __future__ import annotations

from collections import Counter

from ai_engine.exceptions import InvalidInputError
from ai_engine.schemas import (
    FluencyAnalysisResult,
    GrammarAnalysisResult,
    PersonalizedFeedbackResult,
    RecommendedExercise,
    VocabularyAnalysisResult,
)

OVERALL_WEIGHTS: dict[str, float] = {
    "grammar": 0.35,
    "vocabulary": 0.30,
    "fluency": 0.35,
}


def _compute_overall_score(
    grammar_score: float,
    vocabulary_score: float,
    fluency_score: float | None,
) -> float:
    weighted = grammar_score * OVERALL_WEIGHTS["grammar"] + vocabulary_score * OVERALL_WEIGHTS["vocabulary"]
    total_w = OVERALL_WEIGHTS["grammar"] + OVERALL_WEIGHTS["vocabulary"]
    if fluency_score is not None:
        weighted += fluency_score * OVERALL_WEIGHTS["fluency"]
        total_w += OVERALL_WEIGHTS["fluency"]
    return round(max(0.0, min(100.0, weighted / total_w)), 1)


def _build_grammar_feedback(grammar: GrammarAnalysisResult) -> str:
    if grammar.issue_count == 0:
        base = "No grammatical errors were detected in this response — clear and accurate structure."
    else:
        cats = Counter(i.category.replace("_", " ") for i in grammar.issues)
        top_cats = ", ".join(name for name, _ in cats.most_common(2))
        sample = grammar.issues[0]
        base = (
            f"Detected {grammar.issue_count} grammar issue(s), primarily in {top_cats}. "
            f"For example, consider changing '{sample.original_text}' to '{sample.suggestion}'."
        )
    if grammar.structure_notes:
        base = f"{base} Structure note: {grammar.structure_notes[0]}"
    return base


def _build_vocabulary_feedback(vocab: VocabularyAnalysisResult) -> str:
    parts = [
        f"You used {vocab.unique_words} unique words out of {vocab.total_words} total "
        f"(type-token ratio: {vocab.type_token_ratio:.2f})."
    ]
    if vocab.repeated_words:
        rep = ", ".join(f"'{r.word}' ({r.count}x)" for r in vocab.repeated_words[:2])
        parts.append(f"Repeated content words to vary: {rep}.")
    if vocab.word_suggestions:
        s = vocab.word_suggestions[0]
        alts = ", ".join(s.alternatives[:3])
        parts.append(f"Try upgrading '{s.original}' with options like {alts}.")
    elif vocab.advanced_word_count >= 3:
        parts.append("Good use of specific, professional terminology.")
    return " ".join(parts)


def _build_fluency_feedback(fluency: FluencyAnalysisResult) -> str:
    parts: list[str] = []
    if fluency.filler_word_count == 0:
        parts.append("No filler words were detected — strong composure.")
    else:
        top_fillers = ", ".join(f"'{f.phrase}' ({f.count}x)" for f in fluency.filler_words[:3])
        parts.append(
            f"Detected {fluency.filler_word_count} filler word(s) "
            f"({fluency.filler_ratio_percent:.1f}% of words): {top_fillers}."
        )

    if fluency.speaking_speed_wpm is not None:
        if fluency.pacing_label == "conversational":
            parts.append(
                f"Your speaking pace ({fluency.speaking_speed_wpm:.0f} WPM) sits in a "
                "comfortable conversational range."
            )
        elif fluency.pacing_label == "slow":
            parts.append(
                f"Your speaking pace ({fluency.speaking_speed_wpm:.0f} WPM) was measured and "
                "deliberate; gentle speed variation can keep longer answers engaging."
            )
        else:
            parts.append(
                f"Your speaking pace ({fluency.speaking_speed_wpm:.0f} WPM) was brisk; adding "
                "brief natural pauses after key points can help listeners absorb details."
            )
    else:
        parts.append("Audio duration was not provided, so speaking pace and pauses were not evaluated.")

    if fluency.long_pause_count > 0:
        parts.append(
            f"Noted {fluency.long_pause_count} longer pause(s) (>= 1.5s); pausing briefly to "
            "think is normal, and outlining key points beforehand can smooth transitions."
        )
    if fluency.immediate_word_repetitions:
        sample = ", ".join(fluency.immediate_word_repetitions[:2])
        parts.append(f"Immediate word restarts observed ({sample}).")
    return " ".join(parts)


def _build_strengths(
    grammar: GrammarAnalysisResult,
    vocab: VocabularyAnalysisResult,
    fluency: FluencyAnalysisResult,
) -> list[str]:
    strengths: list[str] = []
    if grammar.grammar_score >= 88.0:
        strengths.append("Strong grammatical accuracy and sentence control.")
    if vocab.advanced_word_count >= 3:
        strengths.append("Good use of specific, professional vocabulary.")
    if vocab.type_token_ratio >= 0.72 and vocab.total_words >= 10:
        strengths.append("Healthy word variety across your response.")
    if fluency.filler_word_count == 0:
        strengths.append("Clear delivery without filler words.")
    if fluency.pacing_label == "conversational":
        strengths.append(f"Well-balanced conversational pace ({fluency.speaking_speed_wpm:.0f} WPM).")
    if fluency.sentence_continuity_ratio >= 0.85:
        strengths.append("Cohesive, complete sentences throughout the answer.")
    if not strengths:
        strengths.append("Willingness to express complete ideas — a solid base to build on.")
    return strengths


def _build_improvements(
    grammar: GrammarAnalysisResult,
    vocab: VocabularyAnalysisResult,
    fluency: FluencyAnalysisResult,
) -> list[str]:
    improvements: list[str] = []
    if grammar.issue_count > 0:
        cats = Counter(i.category.replace("_", " ") for i in grammar.issues)
        top_cat = cats.most_common(1)[0][0]
        improvements.append(f"Review grammar accuracy, especially {top_cat}.")
    if grammar.structure_notes:
        improvements.append("Break overly long sentences into shorter, clearer statements.")
    if vocab.repeated_words:
        improvements.append(
            f"Vary repeated words such as '{vocab.repeated_words[0].word}' using synonyms."
        )
    if vocab.word_suggestions:
        s = vocab.word_suggestions[0]
        improvements.append(
            f"Replace vague phrasing like '{s.original}' with sharper alternatives "
            f"(e.g., {', '.join(s.alternatives[:2])})."
        )
    if fluency.filler_ratio_percent >= 4.0:
        improvements.append(
            "Reduce filler words by substituting a calm one-second silent pause."
        )
    if fluency.immediate_word_repetitions:
        improvements.append("Slow down slightly at sentence openings to avoid restarting words.")
    if fluency.pacing_label == "fast":
        improvements.append("Pause briefly between key points to give listeners time to process.")
    if fluency.long_pause_count >= 2:
        improvements.append("Outline 2–3 bullet points mentally before speaking to keep transitions steady.")
    if not improvements:
        improvements.append("Challenge yourself with longer, more detailed interview answers.")
    return improvements


def _build_exercises(
    grammar: GrammarAnalysisResult,
    vocab: VocabularyAnalysisResult,
    fluency: FluencyAnalysisResult,
) -> list[RecommendedExercise]:
    exercises: list[RecommendedExercise] = []

    if grammar.issue_count > 0:
        sample = grammar.issues[0]
        exercises.append(
            RecommendedExercise(
                area="grammar",
                title="Corrected Sentence Shadowing",
                description=(
                    f"Say your corrected answer aloud 3 times, focusing on changing "
                    f"'{sample.original_text}' to '{sample.suggestion}'."
                ),
                estimated_minutes=5,
                priority="high" if grammar.grammar_score < 80.0 else "medium",
            )
        )

    if vocab.word_suggestions or vocab.repeated_words:
        target = (
            vocab.word_suggestions[0].original
            if vocab.word_suggestions
            else vocab.repeated_words[0].word
        )
        exercises.append(
            RecommendedExercise(
                area="vocabulary",
                title="Precision Synonym Swap",
                description=(
                    f"Rewrite and speak two variations of your response without using '{target}', "
                    "choosing stronger, role-specific words."
                ),
                estimated_minutes=7,
                priority="high" if vocab.vocabulary_score < 75.0 else "medium",
            )
        )

    if fluency.filler_word_count >= 2 or fluency.immediate_word_repetitions:
        exercises.append(
            RecommendedExercise(
                area="fluency",
                title="60-Second Silent-Pause Drill",
                description=(
                    "Answer the same prompt for 60 seconds. Whenever you feel an 'um', 'uh', "
                    "or 'like' coming, close your mouth for one full second before continuing."
                ),
                estimated_minutes=5,
                priority="high" if fluency.filler_ratio_percent >= 5.0 else "medium",
            )
        )

    if fluency.pacing_label == "fast" or fluency.long_pause_count >= 2:
        exercises.append(
            RecommendedExercise(
                area="fluency",
                title="Bullet-Point Pacing Practice",
                description=(
                    "Jot down 3 keyword bullets before speaking, then deliver one idea per breath "
                    "with a deliberate 0.5-second pause between points."
                ),
                estimated_minutes=6,
                priority="medium",
            )
        )

    if grammar.structure_notes or not exercises:
        exercises.append(
            RecommendedExercise(
                area="structure",
                title="STAR Story Compression",
                description=(
                    "Practice summarizing one project experience in 4 concise sentences: "
                    "Situation, Task, Action, and Result."
                ),
                estimated_minutes=8,
                priority="low" if exercises else "medium",
            )
        )

    return exercises


def _build_summary(
    overall_score: float,
    strengths: list[str],
    improvements: list[str],
) -> str:
    if overall_score >= 88.0:
        lead = "Strong communication performance."
    elif overall_score >= 75.0:
        lead = "Solid communication with a few targeted opportunities to polish."
    elif overall_score >= 60.0:
        lead = "Good foundation — focused practice on a couple of habits will raise clarity quickly."
    else:
        lead = "Encouraging start — review the highlighted corrections and practice them aloud."
    top_strength = strengths[0] if strengths else ""
    top_focus = improvements[0] if improvements else ""
    return f"{lead} Key strength: {top_strength} Next focus: {top_focus}".strip()


class FeedbackGeneratorService:
    """Combines grammar, vocabulary, and fluency outputs into personalized coaching."""

    def generate(
        self,
        grammar: GrammarAnalysisResult,
        vocabulary: VocabularyAnalysisResult,
        fluency: FluencyAnalysisResult,
    ) -> PersonalizedFeedbackResult:
        """Generate a structured ``PersonalizedFeedbackResult`` from phase outputs."""
        if grammar is None or vocabulary is None or fluency is None:
            raise InvalidInputError(
                "Grammar, vocabulary, and fluency analysis results are all required."
            )

        overall_score = _compute_overall_score(
            grammar_score=grammar.grammar_score,
            vocabulary_score=vocabulary.vocabulary_score,
            fluency_score=fluency.fluency_score,
        )
        grammar_fb = _build_grammar_feedback(grammar)
        vocab_fb = _build_vocabulary_feedback(vocabulary)
        fluency_fb = _build_fluency_feedback(fluency)
        strengths = _build_strengths(grammar, vocabulary, fluency)
        improvements = _build_improvements(grammar, vocabulary, fluency)
        exercises = _build_exercises(grammar, vocabulary, fluency)
        summary = _build_summary(overall_score, strengths, improvements)

        return PersonalizedFeedbackResult(
            summary=summary,
            overall_score=overall_score,
            grammar_feedback=grammar_fb,
            vocabulary_feedback=vocab_fb,
            fluency_feedback=fluency_fb,
            strengths=strengths,
            areas_for_improvement=improvements,
            recommended_exercises=exercises,
        )

