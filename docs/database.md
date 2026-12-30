# Database structure

PostgreSQL is the source of truth for user accounts, practice sessions, transcript turns, generated feedback, communication scores, exercise definitions, and per-user exercise progress. Names use lowercase `snake_case`; UUID primary keys and standard PostgreSQL types are compatible with SQLAlchemy.

## Tables and relationships

| Table | Purpose | Important relationships |
| --- | --- | --- |
| `app_users` | Account identity, unique case-insensitive email, and password hash | One user has many sessions and progress records |
| `conversation_sessions` | A practice or interview session and its lifecycle | Belongs to one user; has many transcript turns and feedback records |
| `transcriptions` | Ordered user/assistant turns, with optional audio URI | Belongs to one session; can have feedback and one score |
| `feedback` | Session-level or turn-specific feedback, with optional structured JSON details | Belongs to one session; optional transcript must belong to that same session |
| `communication_scores` | Overall and dimension scores for a transcript turn | One-to-one with a transcript |
| `exercises` | Reusable exercise catalog | Has many user progress records |
| `user_progress` | A user's status, attempts, and best score for an exercise | Joins one user to one exercise; unique per pair |

`communication_scores` is separate from transcripts because analysis is generated independently and may be absent until processing finishes. `feedback` is separate because a session can have multiple feedback items and feedback can apply either to the whole session or a specific turn. `user_progress` is separate because it represents a many-to-many relationship with state, rather than a property of either a user or an exercise.

## ER diagram

```mermaid
erDiagram
    app_users ||--o{ conversation_sessions : starts
    conversation_sessions ||--o{ transcriptions : contains
    conversation_sessions ||--o{ feedback : receives
    transcriptions o|--o{ feedback : explains
    transcriptions ||--o| communication_scores : is_scored_by
    app_users ||--o{ user_progress : tracks
    exercises ||--o{ user_progress : is_practiced_in

    app_users {
        uuid id PK
        text email UK
        text password_hash
        text display_name
        timestamptz created_at
        timestamptz updated_at
    }
    conversation_sessions {
        uuid id PK
        uuid user_id FK
        text session_type
        text status
        timestamptz started_at
        timestamptz ended_at
    }
    transcriptions {
        uuid id PK
        uuid session_id FK
        int sequence_no
        text speaker
        text text
        text language_code
        text audio_uri
        timestamptz created_at
    }
    feedback {
        uuid id PK
        uuid session_id FK
        uuid transcription_id FK
        text category
        text content
        jsonb details
        timestamptz created_at
    }
    communication_scores {
        uuid transcription_id PK, FK
        numeric overall_score
        numeric grammar_score
        numeric vocabulary_score
        numeric fluency_score
        numeric filler_word_score
    }
    exercises {
        uuid id PK
        text slug UK
        text title
        text category
        text difficulty
        boolean is_active
    }
    user_progress {
        uuid id PK
        uuid user_id FK
        uuid exercise_id FK
        text status
        int total_attempts
        numeric best_score
    }
```

`feedback.transcription_id` is nullable for session-level feedback. When present, a composite foreign key ensures it references a transcript in the same session.

## Constraints and indexes

- Case-insensitive unique index on `lower(app_users.email)`; account code should trim and normalize email input consistently.
- Session type/status, transcript speaker/sequence, exercise difficulty, and progress status are constrained to supported values.
- Scores are in the inclusive `0..100` range. Progress is unique for each `(user_id, exercise_id)` pair.
- Ended sessions require an end timestamp; active sessions must not have one. End time cannot precede start time.
- Foreign keys cascade when a user, session, or transcript is deleted; exercise deletion removes its progress records.
- Indexes support user session history, ordered session transcript retrieval, session feedback retrieval, exercise browsing, and progress lookup.

## Initialization and local connection

`database/init/001_schema.sql` creates the schema and `002_seed.sql` inserts sample exercises. The official PostgreSQL image runs these scripts only when it initializes an empty data directory. They are bootstrap scripts, not a migration system; use versioned migrations for future changes after application development begins.

Set a local password in the current PowerShell session (do not commit it), then start PostgreSQL:

```powershell
$env:POSTGRES_PASSWORD = Read-Host "Local PostgreSQL password"
docker compose up -d db
docker compose ps
```

The database is published on `localhost:5432` by default. From the host, use `postgresql+psycopg://communiqai:<password>@localhost:5432/communiqai`; from a future Compose service, use host `db` and port `5432`. `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PORT` can be overridden by environment variables. `POSTGRES_PASSWORD` is required.

The named `postgres_data` volume preserves database files across container recreation. To apply bootstrap SQL to an existing volume, use a real migration or explicitly recreate the local development volume; initialization files are not replayed automatically.

## Application integration status

The current branch has no backend or frontend source, dependency manifests, or agreed API/model contract. The names above are a proposed shared database contract for backend review. Backend SQLAlchemy models and migrations should align with it before application integration; frontend/backend Dockerfiles and full-stack Compose health dependencies remain deferred until their app contexts and startup commands are available.
