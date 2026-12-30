# Database Structure & Migration Guide

PostgreSQL 16 is the production database for CommuniqAI. Names use lowercase `snake_case`, and primary keys use `VARCHAR(36)` UUID strings matching SQLAlchemy (`app/models.py`).

## Tables & Relationships

### Active ORM & Alembic Baseline Tables (`app/models.py`, `migrations/versions/0001_initial_schema.py`)

| Table | Purpose | Key Constraints & Indexes |
| :--- | :--- | :--- |
| `users` | Account identity and Argon2 password hash | `id` PK (`VARCHAR(36)`), `email` unique + `uq_users_email_lower` on `lower(email)`, non-empty checks |
| `practice_sessions` | Practice/interview sessions and processing lifecycle | `id` PK, `user_id` FK → `users.id` (`ON DELETE CASCADE`), `status IN ('created','processing','completed','failed')`, `ix_practice_sessions_user_id`, `ix_practice_sessions_user_created` *(bootstrap SQL also includes compatible `session_type TEXT DEFAULT 'practice'`)* |
| `feedback` | Serialized AI/mock analysis JSON payload for a session | `session_id` PK & FK → `practice_sessions.id` (`ON DELETE CASCADE`), `data JSON NOT NULL` |
| `revoked_tokens` | Logged-out / revoked JWT IDs (`jti`) until expiry | `jti` PK, `ix_revoked_tokens_expires_at` |
| `exercises` | Reusable speaking/interview exercise catalog (seeded by `002_seed.sql`) | `id` PK (`DEFAULT gen_random_uuid()::text` on PostgreSQL), `slug` unique, `difficulty IN ('beginner','intermediate','advanced')`, partial index `ix_exercises_active_category` |

### Planned Schema-Only Tables (Preserved in `database/init/001_schema.sql`, Not Yet Written by API)

| Table | Purpose | Key Relationships |
| :--- | :--- | :--- |
| `transcriptions` | Ordered per-turn `user`/`assistant` transcripts with optional audio URI | FK → `practice_sessions(id)` (`ON DELETE CASCADE`), unique `(session_id, sequence_no)` |
| `communication_scores` | Numeric turn-level scores (`0..100`) for SQL analytics | 1:1 FK → `transcriptions(id)` (`ON DELETE CASCADE`) |
| `user_progress` | Per-user exercise status, attempts, and best score | Unique `(user_id, exercise_id)`, cascading FKs |

Because `transcriptions`, `communication_scores`, and `user_progress` are not referenced by the active ORM tables and `practice_sessions.session_type` defaults to `'practice'`, the backend runs cleanly against both the 5-table Alembic schema and the 8-table Docker bootstrap schema.

*(The earlier normalized draft schema with `app_users`/`conversation_sessions` is also preserved verbatim at [`database/deferred/001_normalized_schema_draft.sql`](../database/deferred/001_normalized_schema_draft.sql).)*

## ER Diagram

```mermaid
erDiagram
    users ||--o{ practice_sessions : starts
    practice_sessions ||--o| feedback : receives
    practice_sessions ||--o{ transcriptions : contains
    transcriptions ||--o| communication_scores : is_scored_by
    users ||--o{ user_progress : tracks
    exercises ||--o{ user_progress : is_practiced_in

    users {
        varchar id PK
        varchar email UK
        varchar name
        varchar password_hash
        timestamptz created_at
    }
    practice_sessions {
        varchar id PK
        varchar user_id FK
        varchar title
        text session_type
        varchar status
        timestamptz created_at
    }
    feedback {
        varchar session_id PK, FK
        json data
        timestamptz created_at
    }
    revoked_tokens {
        varchar jti PK
        timestamptz expires_at
    }
    transcriptions {
        varchar id PK
        varchar session_id FK
        int sequence_no
        text speaker
        text text
        text language_code
        text audio_uri
        timestamptz created_at
    }
    communication_scores {
        varchar transcription_id PK, FK
        numeric overall_score
        numeric grammar_score
        numeric vocabulary_score
        numeric fluency_score
        numeric filler_word_score
    }
    exercises {
        varchar id PK
        text slug UK
        text title
        text category
        text difficulty
        boolean is_active
    }
    user_progress {
        varchar id PK
        varchar user_id FK
        varchar exercise_id FK
        text status
        int total_attempts
        numeric best_score
    }
```

## Constraints & Indexes

- `users.email` has both the exact unique constraint expected by SQLAlchemy and a case-insensitive unique index `uq_users_email_lower`. Backend normalizes emails to lowercase.
- `practice_sessions.status` is constrained to `created`, `processing`, `completed`, or `failed`; `session_type` (when present in bootstrap SQL) defaults to `'practice'` and allows `practice` or `interview`.
- Non-empty string checks use `length(trim(col)) > 0` for compatibility across PostgreSQL and SQLite DDL tests.
- All user/session/transcript foreign keys cascade on deletion.
- Indexes support user session history, expired token cleanup, exercise browsing, ordered transcript retrieval, and progress lookup.

## Initialization & Alembic Workflows

> **Important safeguard:** `alembic stamp` **only records a revision ID in `alembic_version` — it does NOT create, alter, or verify any tables.** Never run `alembic stamp` blindly.

### Scenario A: Fresh PostgreSQL Database via Docker Compose

`database/init/001_schema.sql` and `002_seed.sql` execute **only** when initializing an empty `postgres_data` volume. On startup, `docker/backend_entrypoint.py`:
- Encodes `DATABASE_URL` safely via `sqlalchemy.engine.URL.create()` (safe with special characters in credentials).
- Checks existing tables without blindly stamping or overwriting data.

```powershell
Copy-Item .env.example .env
# Set POSTGRES_PASSWORD and JWT_SECRET (>= 32 chars) in .env
docker compose config
docker compose up --build -d
docker compose ps
```

Verify tables and seed rows:

```powershell
docker compose exec db psql -U communiqai -d communiqai -c "\dt"
docker compose exec db psql -U communiqai -d communiqai -c "SELECT slug, difficulty FROM exercises;"
```

Only after confirming the 5 baseline tables match `0001_initial_schema`, optionally baseline Alembic tracking:

```powershell
docker compose exec backend alembic stamp 0001_initial_schema
```

### Scenario B: Completely Empty Database (Without Init Scripts)

```bash
export DATABASE_URL="postgresql+psycopg://communiqai:<password>@localhost:5432/communiqai"
alembic upgrade head
psql "$DATABASE_URL" -f database/init/002_seed.sql   # optional idempotent seed
```

### Scenario C: Existing PostgreSQL Volume

`database/init/*.sql` files are **never** replayed on existing volumes. Back up first (`pg_dump`), inspect existing tables (`\dt`, `\d <table>`), and apply targeted incremental Alembic migrations instead of dropping volumes blindly.

### Offline SQL Preview

```bash
alembic upgrade head --sql
```
