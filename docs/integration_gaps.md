# Deferred Integration Features & Known Gaps

This document records features that are **intentionally deferred** because the current database schema, storage layer, or external ML dependencies do not support them yet. None of these are faked or silently mocked in live API mode.

## 1. Extended User Profile Fields
- **Status:** Partially implemented.
- **Working now:** Display name updates (`PATCH /api/users/me`) and password changes (`POST /api/users/me/password`, verifying current password via Argon2 and revoking the current JWT).
- **Deferred:** `targetRole`, `proficiencyLevel`, `weeklyGoalSessions`, `bio`, and `preferences` are not columns in the active `users` table (`app/models.py`). Persisting them requires an incremental Alembic migration.
- **Live behavior:** `communiqApi.ts` maps `UserOut` cleanly with neutral defaults for display-only UI fields; changes to those extra fields are not stored in PostgreSQL yet.

## 2. Multi-Device Token Revocation After Password Change
- **Status:** Current-session revocation implemented; multi-device revocation deferred.
- **Working now:** `POST /api/users/me/password` immediately adds the caller's JWT `jti` to `revoked_tokens`, forcing re-authentication on that token.
- **Deferred:** Invalidating *other* active sessions across devices requires adding a `token_version` or `password_changed_at` column to `users` in a future Alembic migration.

## 3. Durable Audio Playback Storage
- **Status:** Deferred.
- **Working now:** Recorded audio plays back during the active browser session via temporary Blob URLs.
- **Deferred:** No object storage or authenticated audio-streaming route exists yet; `audioUrl` is not persisted across page reloads.

## 4. Interview Answer Re-Recording / Replacement
- **Status:** Locked after submission by design in Phase 4.
- **Working now:** Duplicate submissions for the same interview question are rejected with `409 Conflict`, and the UI prevents accidental resubmission.
- **Deferred:** Adding an explicit answer-replacement workflow can be done later as an intentional `PUT` endpoint once scoring history is modeled.

## 5. Live STT & LLM Provider Configuration
- **Status:** Wired via environment variables; requires Phase 5 Docker / API keys.
- **STT:** `faster-whisper` requires a `python:3.11-slim` / `3.12-slim` container with `ffmpeg` and `libsndfile1` (or `OPENAI_API_KEY` / `DEEPGRAM_API_KEY`).
- **Conversation LLM:** `ConversationService` calls `openai`, `gemini`, or `ollama` when `LLM_PROVIDER` is configured; otherwise it transparently runs its offline keyword-aware fallback (`used_fallback=True`).

## 6. Normalized Multi-Turn Database Schema
- **Status:** Archived at [`database/deferred/001_normalized_schema_draft.sql`](../database/deferred/001_normalized_schema_draft.sql).
- Active backend currently stores conversation/interview state and reports inside `feedback.data` (`JSON`). Moving to dedicated `transcriptions`, `communication_scores`, and `user_progress` tables is deferred to future incremental Alembic migrations.

