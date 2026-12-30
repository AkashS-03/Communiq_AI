# Scoring Methodology

All automated scores produced by `ai_engine` lie in the range `[0.0, 100.0]` and are calculated deterministically from documented formulas. Automated scores are **coaching indicators** to help students track practice progress — never definitive judgments of communication ability.

---

## 1. Grammar Score (`GrammarAnalysisService`)

**Severity weights:**
- `low`: `0.75` (capitalization, minor redundancy, article sound mismatch, adjacent duplicate)
- `medium`: `1.50` (modal + `of`, preposition errors, uncountable plurals, interview phrasing)
- `high`: `2.50` (subject-verb agreement, tense auxiliary errors, double negatives)

**Formula:**
```text
weighted_penalty = sum(severity_weight for each non-overlapping issue)
effective_words  = max(word_count, 15)
grammar_score    = clamp(100 - (weighted_penalty / effective_words) * 100, 0, 100)
```

`effective_words` uses a floor of `15` so a single minor issue in a very short sentence does not unfairly collapse the score.

Also reported: `error_density_per_100_words = (issue_count / word_count) * 100`.

---

## 2. Vocabulary Score (`VocabularyAnalysisService`)

Composed of four weighted components totaling `100` points:

| Component | Max Points | Formula |
| :--- | :---: | :--- |
| **Lexical Diversity** | 40 | `min(1.0, (unique_content_words / content_words) / 0.78) * 40` |
| **Richness / Professional Terms** | 25 | `min(1.0, (advanced_words / content_words) / 0.30) * 25` |
| **Repetition Control** | 20 | `max(0.0, 20.0 - min(20.0, (excess_repeats / max(content_words / 15, 1)) * 4.0))` |
| **Word-Choice Precision** | 15 | `max(0.0, 15.0 - min(15.0, (weak_phrase_hits / max(content_words, 10)) * 45.0))` |

- `content_words` exclude common English stopwords and 1-letter tokens.
- `advanced_words` are content words found in the curated professional/interview lexicon or with length `>= 7` characters.
- `excess_repeats` counts occurrences beyond 2 for any flagged repeated content word.

---

## 3. Fluency Score (`FluencyAnalysisService`)

Fluency is calculated as a **re-normalized weighted average** of only the signals actually available:

| Signal | Weight (Full) | Formula |
| :--- | :---: | :--- |
| **Filler Word Control** | 35% | `max(0, 100 - filler_ratio_percent * 8)` |
| **Sentence Continuity** | 20% | `sentence_continuity_ratio * 100` (ratio of sentences with >= 4 words) |
| **Immediate Repetition Control** | 15% | `max(0, 100 - immediate_repeat_count * 15)` |
| **Pacing Indicator** *(if duration known)* | 15% | `100` inside `105–155 WPM`; `-1.0` per WPM outside (floor `40`) |
| **Pause Flow Indicator** *(if word timestamps known)* | 15% | `clamp(100 - long_pause_count * 10 - max(0, pause_ratio_percent - 25) * 1.5, 35, 100)` |

- **Data completeness modes:**
  - `full`: transcript + duration + word-level timestamps (all 5 signals).
  - `duration_only`: transcript + duration (first 4 signals re-normalized over `0.85`).
  - `text_only`: transcript only (first 3 signals re-normalized over `0.70`; `speaking_speed_wpm` and pause ratios are `null`, never fabricated).
- **Important nuance:** Pauses and speaking speed vary naturally across accents, thoughtfulness, and context. They are **not** standalone measures of communication ability. Pause classification thresholds:
  - `short`: `0.35s – 0.79s`
  - `notable`: `0.80s – 1.49s`
  - `long`: `>= 1.50s`

---

## 4. Overall Score (`FeedbackGeneratorService`)

```text
overall_score = 0.35 * grammar_score
              + 0.30 * vocabulary_score
              + 0.35 * fluency_score
```

If `fluency_score` is `null`, weights re-normalize over `grammar` (`0.35`) and `vocabulary` (`0.30`).

