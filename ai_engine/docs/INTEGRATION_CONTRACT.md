# Integration Contract (Member 2 Backend & Member 4 Database/DevOps)

The `ai_engine` package exposes **independent, stateless Python services** with no FastAPI routes, authentication logic, or database dependencies. Member 2's FastAPI backend imports and invokes these services directly (or wraps them in request handlers).

> **Note:** The top-level summary fields below align with the project's illustrative schema. Confirm any final field names or nesting changes with the Backend developer before freezing REST API contracts.

---

## 1. Quick Backend Usage Example

```python
from ai_engine import (
    AIEngineConfig,
    AudioValidationError,
    CommunicationAnalysisPipeline,
    ConversationService,
    InvalidInputError,
)
from ai_engine.schemas import ConversationContext, ConversationMessage

config = AIEngineConfig.from_env()
pipeline = CommunicationAnalysisPipeline(config=config)

# Option A: Analyze uploaded audio bytes (from FastAPI UploadFile)
try:
    report = pipeline.analyze_audio_bytes(
        audio_bytes=await file.read(),
        filename=file.filename or "recording.wav",
    )
    return report.to_dict()
except (AudioValidationError, InvalidInputError) as exc:
    raise HTTPException(status_code=400, detail=str(exc))

# Option B: Multi-turn AI conversation / mock interview
conversation = ConversationService(config=config.llm)
ctx = ConversationContext(
    mode="technical_interview",  # "general" | "hr_interview" | "technical_interview"
    target_role="Backend Engineer",
    history=[ConversationMessage(role="assistant", content="Tell me about your project.")],
)
turn = conversation.respond("I built a FastAPI backend with PostgreSQL and Docker.", ctx)
# Persist turn.updated_history in PostgreSQL; return turn.to_dict() to Frontend
```

---

## 2. Unified Analysis Output Schema (`CommunicationAnalysisReport.to_dict()`)

```json
{
  "transcription": "I am interested in this position",
  "grammar_score": 100.0,
  "vocabulary_score": 68.5,
  "fluency_score": 95.0,
  "overall_score": 88.8,
  "filler_words": 0,
  "speaking_speed": 120.0,
  "feedback": "Strong communication performance. Key strength: ...",
  "transcription_details": {
    "text": "I am interested in this position",
    "language": "en",
    "duration_seconds": 3.0,
    "word_count": 6,
    "provider": "faster_whisper",
    "audio_format": "wav",
    "is_empty": false,
    "language_probability": 0.99,
    "segments": [{"start": 0.0, "end": 3.0, "text": "...", "avg_logprob": -0.12}],
    "words": [{"word": "I", "start": 0.0, "end": 0.2, "probability": 0.98}],
    "warnings": [],
    "metadata": {}
  },
  "grammar_details": {
    "original_text": "...",
    "corrected_text": "...",
    "issue_count": 0,
    "word_count": 6,
    "sentence_count": 1,
    "grammar_score": 100.0,
    "error_density_per_100_words": 0.0,
    "issues": [],
    "structure_notes": [],
    "analyzer_backend": "rule_based"
  },
  "vocabulary_details": {
    "total_words": 6,
    "unique_words": 6,
    "content_words": 2,
    "unique_content_words": 2,
    "type_token_ratio": 1.0,
    "lexical_density": 0.333,
    "average_word_length": 4.5,
    "advanced_word_count": 1,
    "vocabulary_score": 68.5,
    "repeated_words": [],
    "word_suggestions": [],
    "notes": []
  },
  "fluency_details": {
    "word_count": 6,
    "duration_seconds": 3.0,
    "speaking_speed_wpm": 120.0,
    "pacing_label": "conversational",
    "filler_word_count": 0,
    "filler_ratio_percent": 0.0,
    "filler_words": [],
    "pause_count": 0,
    "long_pause_count": 0,
    "total_pause_duration_seconds": 0.0,
    "pause_ratio_percent": 0.0,
    "pauses": [],
    "immediate_word_repetitions": [],
    "sentence_count": 1,
    "average_sentence_length_words": 6.0,
    "sentence_continuity_ratio": 1.0,
    "fluency_score": 95.0,
    "data_completeness": "full",
    "caveat": "Speaking speed and pauses vary naturally..."
  },
  "feedback_details": {
    "summary": "...",
    "overall_score": 88.8,
    "grammar_feedback": "...",
    "vocabulary_feedback": "...",
    "fluency_feedback": "...",
    "strengths": ["..."],
    "areas_for_improvement": ["..."],
    "recommended_exercises": [
      {
        "area": "vocabulary",
        "title": "...",
        "description": "...",
        "estimated_minutes": 7,
        "priority": "medium"
      }
    ]
  }
}
```

---

## 3. Conversation Output Schema (`ConversationResponse.to_dict()`)

```json
{
  "reply": "Containerization shows strong practical awareness.",
  "follow_up_question": "How did you handle environment variables, networking, or persistent data inside your containers?",
  "mode": "technical_interview",
  "turn_number": 1,
  "provider": "fallback",
  "model": "rule-based-v1",
  "updated_history": [
    {"role": "user", "content": "...", "timestamp": null},
    {"role": "assistant", "content": "...", "timestamp": null}
  ],
  "coach_hint": "Mention your design choice, one trade-off, and how you tested or validated it.",
  "used_fallback": true
}
```

---

## 4. Exceptions for Backend HTTP Mapping

| Exception Class | Recommended HTTP Status | Cause |
| :--- | :---: | :--- |
| `AudioValidationError` | `400 Bad Request` / `415 Unsupported Media Type` | Missing, empty, corrupt, oversized, or unsupported audio |
| `InvalidInputError` | `400 Bad Request` | Empty text, negative duration, invalid conversation mode |
| `ConfigurationError` | `500 Internal Server Error` | Missing API key or unknown provider env var |
| `ProviderUnavailableError` | `503 Service Unavailable` | Optional dependency (`faster-whisper`, `language-tool-python`) not installed |
| `TranscriptionError` | `502 Bad Gateway` | External STT API or inference runtime failure |
| `LLMServiceError` | `502 Bad Gateway` | External LLM API failure (when fallback disabled) |

---

## 5. Agreed Audio Input Constraints

- **Allowed formats:** `wav`, `mp3`, `m4a`, `flac`, `ogg`, `webm` (configurable via `STT_ALLOWED_FORMATS`)
- **Max size:** `25 MB` (`STT_MAX_AUDIO_SIZE_MB`)
- **Max duration:** `600s` (`STT_MAX_AUDIO_DURATION_SECONDS`)
- **Recommended browser recording format:** 16 kHz mono WAV (`.wav`) or WebM/Opus (`.webm`).

---

## 6. Environment Variables (No Hardcoded Secrets)

See [`.env.example`](../.env.example) for the complete list of supported variables (`STT_PROVIDER`, `WHISPER_MODEL_SIZE`, `OPENAI_API_KEY`, `DEEPGRAM_API_KEY`, `LLM_PROVIDER`, `LLM_API_KEY`, `GEMINI_API_KEY`, `LLM_BASE_URL`, `GRAMMAR_BACKEND`).

