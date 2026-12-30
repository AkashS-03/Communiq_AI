CREATE TABLE app_users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT app_users_email_nonempty CHECK (btrim(email) <> ''),
    CONSTRAINT app_users_password_hash_nonempty CHECK (btrim(password_hash) <> ''),
    CONSTRAINT app_users_display_name_nonempty CHECK (btrim(display_name) <> '')
);

CREATE UNIQUE INDEX uq_app_users_email_lower ON app_users (lower(email));

CREATE TABLE conversation_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
    session_type TEXT NOT NULL,
    title TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    ended_at TIMESTAMPTZ,
    CONSTRAINT conversation_sessions_type_check
        CHECK (session_type IN ('practice', 'interview')),
    CONSTRAINT conversation_sessions_status_check
        CHECK (status IN ('active', 'completed', 'abandoned')),
    CONSTRAINT conversation_sessions_time_check
        CHECK (ended_at IS NULL OR ended_at >= started_at),
    CONSTRAINT conversation_sessions_status_time_check
        CHECK (
            (status = 'active' AND ended_at IS NULL)
            OR (status IN ('completed', 'abandoned') AND ended_at IS NOT NULL)
        )
);

CREATE INDEX ix_conversation_sessions_user_started
    ON conversation_sessions (user_id, started_at DESC);

CREATE TABLE transcriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL
        REFERENCES conversation_sessions(id) ON DELETE CASCADE,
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
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL
        REFERENCES conversation_sessions(id) ON DELETE CASCADE,
    transcription_id UUID,
    category TEXT NOT NULL,
    content TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT feedback_transcription_session_fk
        FOREIGN KEY (transcription_id, session_id)
        REFERENCES transcriptions(id, session_id) ON DELETE CASCADE,
    CONSTRAINT feedback_category_nonempty CHECK (btrim(category) <> ''),
    CONSTRAINT feedback_content_nonempty CHECK (btrim(content) <> '')
);

CREATE INDEX ix_feedback_session_created
    ON feedback (session_id, created_at DESC);

CREATE INDEX ix_feedback_transcription
    ON feedback (transcription_id)
    WHERE transcription_id IS NOT NULL;

CREATE TABLE communication_scores (
    transcription_id UUID PRIMARY KEY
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
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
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
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
    exercise_id UUID NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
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
