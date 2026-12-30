# Speech-to-Text (STT) Model Research & Selection

**Module:** CommuniqAI AI/ML Engine (`feature/ai-engine`)
**Phase:** Phase 1 – Speech-to-Text

## 1. Requirements for CommuniqAI

Our English communication coach needs an STT engine that:
- Accurately transcribes Indian & international student English accents.
- Provides **word-level timestamps** (essential for Phase 4 pause & speaking-speed analysis).
- Runs reliably inside **Docker** (CPU-friendly for local development without requiring GPUs).
- Supports standard browser/mobile audio formats (`.wav`, `.mp3`, `.m4a`, `.flac`, `.ogg`, `.webm`).
- Avoids hardcoding secrets and allows swapping between local/offline and cloud providers.

## 2. Candidate Comparison

| Criterion | `faster-whisper` (CTranslate2) | `openai-whisper` (PyTorch) | `Vosk` (Kaldi) | Deepgram Nova-3 API | OpenAI Whisper API |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hosting** | Self-hosted / Docker | Self-hosted / Docker | Self-hosted / Docker | Cloud API | Cloud API |
| **English Accuracy** | High (matches Whisper) | High | Moderate (weaker on varied accents/vocab) | Very High | High |
| **Word Timestamps** | Native (`word_timestamps=True`) | Native | Native | Native | Native (`verbose_json`) |
| **CPU Speed** | ~4x faster than PyTorch Whisper (`int8`) | Slow | Very fast | ~100ms–1s cloud latency | Cloud latency |
| **Docker Image Size** | Moderate (no full PyTorch stack) | Heavy (PyTorch + deps) | Small | Tiny (HTTP only) | Tiny (HTTP only) |
| **Cost / Privacy** | Free & audio stays local | Free & local | Free & local | Pay-per-minute, external | Pay-per-minute, external |
| **API Key Needed** | No | No | No | Yes (`DEEPGRAM_API_KEY`) | Yes (`OPENAI_API_KEY`) |

## 3. Recommended Decision

1. **Primary Docker / Local Default:** `faster-whisper` (`base` model with `device="cpu"`, `compute_type="int8"`).
   - Best balance of accuracy, CPU performance, word-level timestamps, zero recurring cost, and data privacy for student recordings.
   - Use `small` or `distil-medium.en` when more CPU/GPU headroom is available (`WHISPER_MODEL_SIZE` env var).
2. **Optional Cloud Alternatives (pluggable via `STT_PROVIDER`):**
   - `openai` — OpenAI Audio Transcriptions API (`OPENAI_API_KEY`) for lightweight containers without local model downloads.
   - `deepgram` — Deepgram Nova-3 REST API (`DEEPGRAM_API_KEY`) for very low latency and strong English accuracy.
3. **Why not `openai-whisper`?** Heavy PyTorch Docker footprint and significantly slower CPU inference compared to `faster-whisper` for identical model weights.
4. **Why not `Vosk` as primary?** Lower conversational accuracy and punctuation quality, which would degrade downstream Phase 2 (Grammar) and Phase 3 (Vocabulary) analyses.

## 4. Python Version Note for Docker

As of local inspection, the workstation has Python 3.15.2. For Docker containers running `faster-whisper` / `ctranslate2`, pin **`python:3.11-slim`** or **`python:3.12-slim`** along with system packages `ffmpeg` and `libsndfile1` so prebuilt wheels install reliably.

