# Database structure

PostgreSQL stores account and practice-session data for the current FastAPI backend. The schema also includes the planned transcript, scoring, exercise, and progress entities. Names use lowercase `snake_case`; application IDs are UUID strings stored as `VARCHAR(36)` to match the current SQLAlchemy models.

## Tables and relationships

| Table | Purpose | Important relationships |
| --- | --- | --- |
| `users` | Account identity, unique case-insensitive email, and password hash | One user has many practice sessions and progress records |
| `practice_sessions` | Practice/interview session lifecycle | Belongs to one user; has transcript turns and at most one feedback report |
| `feedback` | Serialized analysis report for a session | One-to-one with a practice session, matching the backend model |
| `revoked_tokens` | JWT IDs invalidated at logout | Keyed by token `jti`; expires independently of the user row |
| `transcriptions` | Ordered user/assistant turns, with optional audio URI | Belongs to one practice session; can have one score |
| `communication_scores` | Overall and dimension scores for a transcript turn | One-to-one with a transcript |
| `exercises` | Reusable exercise catalog | Has many user progress records |
| `user_progress` | A user's status, attempts, and best score for an exercise | Joins one user to one exercise; unique per pair |

`feedback` stores a complete JSON analysis report and is one-per-session because that is the current backend contract. The other entities remain available for the planned turn-level transcript and exercise features; the current API does not yet write those tables.

## ER diagram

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

## Constraints and indexes

- `users.email` has both the exact unique constraint expected by SQLAlchemy and a case-insensitive unique index. The backend normalizes email to lowercase.
- Session types are `practice` or `interview`; session states are `created`, `processing`, `failed`, or `completed`, matching backend transitions.
- Transcript sequence numbers are positive and unique within a session; speaker values are constrained to `user` or `assistant`.
- Communication scores and progress best scores are in the inclusive `0..100` range. Progress is unique for each `(user_id, exercise_id)` pair.
- User/session/transcript foreign keys cascade on deletion. Feedback is at most one report per session.
- Indexes support user session history, ordered transcript retrieval, exercise browsing, and progress lookup.

## Initialization and local connection

`database/init/001_schema.sql` creates the schema and `002_seed.sql` inserts sample exercises. The official PostgreSQL image runs these scripts only when it initializes an empty data directory. They are bootstrap scripts, not a migration system; use versioned migrations for future changes.

For local Docker use, copy `.env.example` to `.env`, set `JWT_SECRET` to a random value of at least 32 characters and set `POSTGRES_PASSWORD`. Neither value should be committed. Then run:

```powershell
docker compose config
docker compose up --build -d
docker compose ps
```

The database is published on `localhost:5432` by default. From the host, use `postgresql+psycopg://communiqai:<password>@localhost:5432/communiqai`; from another Compose service, use host `db` and port `5432`. The named `postgres_data` volume preserves data across container restarts. Initialization scripts are not replayed for an existing volume.

## Backend integration

The SQLAlchemy tables `users`, `practice_sessions`, `feedback`, and `revoked_tokens` match the current backend models. Remaining analysis and exercise tables are schema-only until backend persistence for those features is implemented. The frontend currently defaults to its mock adapter because the frontend API contract is not yet populated with backend endpoint paths.
