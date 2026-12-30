# CommuniqAI – AI/ML Engine (`feature/ai-engine`)

Independent, modular Python speech-processing and English communication analysis engine built by **Member 3 (AI/ML Developer)**.

> This module intentionally does **not** include a FastAPI backend, frontend, authentication, or PostgreSQL database logic. Backend (Member 2) imports these services using the contracts documented in [`docs/INTEGRATION_CONTRACT.md`](docs/INTEGRATION_CONTRACT.md).

## Module Structure

| File | Responsibility |
| :--- | :--- |
| `services/speech_to_text.py` | **Phase 1:** Audio validation, WAV silence/header inspection, pluggable STT (`faster_whisper`, `openai`, `deepgram`, `MockSTTProvider`). |
| `services/grammar_analyzer.py` | **Phase 2:** Grammar & sentence-structure checks, corrections, explanations (`rule_based` + optional `language-tool-python`). |
| `services/vocabulary_analyzer.py` | **Phase 3:** Lexical diversity, repeated words, contextual word-choice upgrades. |
| `services/fluency_analyzer.py` | **Phase 4:** WPM, context-aware filler detection, pause classification from word timestamps, immediate repetitions, sentence continuity. |
| `services/conversation_service.py` | **Phase 5:** Stateless context-aware practice & mock interview engine (`general`, `hr_interview`, `technical_interview`) with pluggable LLM client (`openai`, `gemini`, `ollama`, `fallback`). |
| `services/feedback_generator.py` | **Phase 6:** Personalized coaching summary, strengths, improvements, and exercises. |
| `services/pipeline.py` | **Phase 7:** Unified `CommunicationAnalysisPipeline` orchestrating audio/text analysis. |
| `llm/client.py` | Env-configured HTTP adapters for OpenAI-compatible APIs, Google Gemini, and Ollama. |
| `schemas.py` | Framework-agnostic dataclass I/O contracts with `.to_dict()` JSON serialization. |
| `config.py` / `exceptions.py` | Environment configuration & typed exception hierarchy. |

## Documentation

- [`docs/STT_RESEARCH.md`](docs/STT_RESEARCH.md) – Speech-to-text model comparison and recommendation.
- [`docs/SCORING_METHODOLOGY.md`](docs/SCORING_METHODOLOGY.md) – Exact scoring formulas, weights, and caveats.
- [`docs/INTEGRATION_CONTRACT.md`](docs/INTEGRATION_CONTRACT.md) – JSON schemas, exceptions, audio rules, and Backend usage example.

## Running Tests

Core services and unit tests run with Python standard library + `requests`:

```bash
python -m unittest discover -s ai_engine/tests -v
```

## Docker Compatibility Notes

- Recommended base image when enabling `faster-whisper`: **`python:3.11-slim`** or **`python:3.12-slim`**.
- Install OS packages `ffmpeg` and `libsndfile1` for decoding non-WAV formats (`.mp3`, `.m4a`, `.webm`, `.ogg`).
- Copy variables from `.env.example` into Docker Compose environment configuration — never hardcode secrets.
- For `language-tool-python`, ensure a Java runtime is installed or keep `GRAMMAR_BACKEND=rule_based`.

