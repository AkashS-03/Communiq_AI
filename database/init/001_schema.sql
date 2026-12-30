CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(320) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT users_email_nonempty CHECK (btrim(email) <> ''),
    CONSTRAINT users_name_nonempty CHECK (btrim(name) <> ''),
    CONSTRAINT users_password_hash_nonempty CHECK (btrim(password_hash) <> '')
);

CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email));

CREATE TABLE practice_sessions (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    session_type TEXT NOT NULL DEFAULT 'practice',
    status VARCHAR(20) NOT NULL DEFAULT 'created',
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT practice_sessions_type_check
        CHECK (session_type IN ('practice', 'interview')),
    CONSTRAINT practice_sessions_status_check
        CHECK (status IN ('created', 'processing', 'failed', 'completed')),
    CONSTRAINT practice_sessions_title_nonempty CHECK (btrim(title) <> '')
);

CREATE INDEX ix_practice_sessions_user_created
    ON practice_sessions (user_id, created_at DESC);

CREATE TABLE transcriptions (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    session_id VARCHAR(36) NOT NULL
        REFERENCES practice_sessions(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    speaker TEXT NOT NULL,
    text TEXT NOT NULL,
    language_code TEXT NOT NULL DEFAULT 'en',
    audio_uri TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT transcriptions_sequence_positive CHECK (sequence_no > 0),
    CONSTRAINT transcriptions_speaker_check CHECK (speaker IN ('user', 'assistant')),
    CONSTRAINT transcriptions_text_nonempty CHECK (btrim(text) <> ''),
    CONSTRAINT transcriptions_language_nonempty CHECK (btrim(language_code) <> ''),
    CONSTRAINT transcriptions_session_sequence_unique UNIQUE (session_id, sequence_no),
    CONSTRAINT transcriptions_id_session_unique UNIQUE (id, session_id)
);

CREATE INDEX ix_transcriptions_session_created
    ON transcriptions (session_id, created_at);

CREATE TABLE feedback (
    session_id VARCHAR(36) PRIMARY KEY
        REFERENCES practice_sessions(id) ON DELETE CASCADE,
    data JSON NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE revoked_tokens (
    jti VARCHAR(36) PRIMARY KEY,
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE communication_scores (
    transcription_id VARCHAR(36) PRIMARY KEY
        REFERENCES transcriptions(id) ON DELETE CASCADE,
    overall_score NUMERIC(5, 2) NOT NULL,
    grammar_score NUMERIC(5, 2),
    vocabulary_score NUMERIC(5, 2),
    fluency_score NUMERIC(5, 2),
    filler_word_score NUMERIC(5, 2),
    scored_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT communication_scores_overall_range
        CHECK (overall_score BETWEEN 0 AND 100),
    CONSTRAINT communication_scores_grammar_range
        CHECK (grammar_score IS NULL OR grammar_score BETWEEN 0 AND 100),
    CONSTRAINT communication_scores_vocabulary_range
        CHECK (vocabulary_score IS NULL OR vocabulary_score BETWEEN 0 AND 100),
    CONSTRAINT communication_scores_fluency_range
        CHECK (fluency_score IS NULL OR fluency_score BETWEEN 0 AND 100),
    CONSTRAINT communication_scores_filler_range
        CHECK (filler_word_score IS NULL OR filler_word_score BETWEEN 0 AND 100)
);

CREATE TABLE exercises (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    instructions TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT exercises_slug_nonempty CHECK (btrim(slug) <> ''),
    CONSTRAINT exercises_title_nonempty CHECK (btrim(title) <> ''),
    CONSTRAINT exercises_category_nonempty CHECK (btrim(category) <> ''),
    CONSTRAINT exercises_difficulty_check
        CHECK (difficulty IN ('beginner', 'intermediate', 'advanced'))
);

CREATE INDEX ix_exercises_active_category
    ON exercises (category, difficulty)
    WHERE is_active;

CREATE TABLE user_progress (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exercise_id VARCHAR(36) NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'not_started',
    total_attempts INTEGER NOT NULL DEFAULT 0,
    best_score NUMERIC(5, 2),
    last_attempted_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT user_progress_status_check
        CHECK (status IN ('not_started', 'in_progress', 'completed')),
    CONSTRAINT user_progress_attempts_nonnegative CHECK (total_attempts >= 0),
    CONSTRAINT user_progress_best_score_range
        CHECK (best_score IS NULL OR best_score BETWEEN 0 AND 100),
    CONSTRAINT user_progress_user_exercise_unique UNIQUE (user_id, exercise_id)
);

CREATE INDEX ix_user_progress_user_status
    ON user_progress (user_id, status);
