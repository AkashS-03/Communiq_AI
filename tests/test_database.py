"""Database schema, constraint, cascade, seed compatibility, and parity tests.

Tests are split cleanly so:
- Schema-level SQLite tests run directly whenever Python stdlib `sqlite3` is present
  (validating actual DDL execution of 001_schema.sql logic, 002_seed.sql compatibility,
  foreign key ON DELETE CASCADE, CHECK constraints, UNIQUE constraints, and indexes).
- SQLAlchemy / Alembic / SqlRepo tests run automatically when those packages are installed.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INIT_SCHEMA_SQL = ROOT / "database" / "init" / "001_schema.sql"
SEED_SQL = ROOT / "database" / "init" / "002_seed.sql"
DEFERRED_SCHEMA_SQL = ROOT / "database" / "deferred" / "001_normalized_schema_draft.sql"
MIGRATION_0001 = ROOT / "migrations" / "versions" / "0001_initial_schema.py"

EXPECTED_TABLES = {
    "users",
    "practice_sessions",
    "feedback",
    "revoked_tokens",
    "exercises",
}

# Planned schema-only tables preserved from remote commit 0170ce6 in database/init/001_schema.sql
PLANNED_SCHEMA_ONLY_TABLES = {
    "transcriptions",
    "communication_scores",
    "user_progress",
}


def _adapt_postgres_sql_to_sqlite(sql_text: str) -> str:
    """Translate PostgreSQL-only syntax in 001_schema.sql so SQLite can execute it for DDL tests."""
    adapted = sql_text
    adapted = adapted.replace("TIMESTAMPTZ", "TEXT")
    adapted = adapted.replace("DEFAULT gen_random_uuid()::text", "")
    adapted = adapted.replace("DEFAULT now()", "DEFAULT CURRENT_TIMESTAMP")
    adapted = adapted.replace("DEFAULT TRUE", "DEFAULT 1")
    adapted = adapted.replace("WHERE is_active IS TRUE", "WHERE is_active = 1")
    return adapted


def _sqlite_schema_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    schema_sql = _adapt_postgres_sql_to_sqlite(INIT_SCHEMA_SQL.read_text(encoding="utf-8"))
    conn.executescript(schema_sql)
    return conn


def _parse_seed_inserts(sql_text: str) -> list[tuple[str, ...]]:
    """Extract tuple rows from database/init/002_seed.sql."""
    return re.findall(
        r"\(\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)'\s*\)",
        sql_text,
    )


def test_deferred_draft_and_seed_files_preserved() -> None:
    assert DEFERRED_SCHEMA_SQL.exists(), "Deferred normalized schema draft must be preserved"
    deferred_text = DEFERRED_SCHEMA_SQL.read_text(encoding="utf-8")
    for table in ("app_users", "conversation_sessions", "transcriptions", "communication_scores", "user_progress"):
        assert f"CREATE TABLE {table}" in deferred_text
    assert SEED_SQL.exists()
    rows = _parse_seed_inserts(SEED_SQL.read_text(encoding="utf-8"))
    assert len(rows) == 3


def test_init_schema_executes_and_matches_expected_tables_and_indexes() -> None:
    conn = _sqlite_schema_conn()
    try:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
            ).fetchall()
        }
        assert EXPECTED_TABLES.issubset(tables)
        assert tables == EXPECTED_TABLES | PLANNED_SCHEMA_ONLY_TABLES

        indexes = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%';"
            ).fetchall()
        }
        for idx in (
            "uq_users_email_lower",
            "ix_practice_sessions_user_id",
            "ix_practice_sessions_user_created",
            "ix_revoked_tokens_expires_at",
            "ix_exercises_active_category",
        ):
            assert idx in indexes
    finally:
        conn.close()


def test_constraints_and_on_delete_cascade_against_init_sql() -> None:
    conn = _sqlite_schema_conn()
    try:
        conn.execute(
            "INSERT INTO users (id, email, name, password_hash, created_at) "
            "VALUES ('u1', 'Student@Example.com', 'Student', 'hash', '2026-12-30T00:00:00Z')"
        )
        # Case-insensitive email uniqueness enforced by uq_users_email_lower
        try:
            conn.execute(
                "INSERT INTO users (id, email, name, password_hash, created_at) "
                "VALUES ('u2', 'student@example.com', 'Other', 'hash', '2026-12-30T00:00:00Z')"
            )
            raise AssertionError("Expected IntegrityError for case-insensitive duplicate email")
        except sqlite3.IntegrityError:
            pass

        # Valid session + feedback
        conn.execute(
            "INSERT INTO practice_sessions (id, user_id, title, status, created_at) "
            "VALUES ('s1', 'u1', 'Mock HR', 'created', '2026-12-30T00:01:00Z')"
        )
        conn.execute(
            "INSERT INTO feedback (session_id, data, created_at) "
            "VALUES ('s1', '{\"overall_score\": 82}', '2026-12-30T00:02:00Z')"
        )

        # Invalid status rejected by CHECK constraint
        try:
            conn.execute(
                "INSERT INTO practice_sessions (id, user_id, title, status, created_at) "
                "VALUES ('s2', 'u1', 'Bad Status', 'active', '2026-12-30T00:03:00Z')"
            )
            raise AssertionError("Expected IntegrityError for unsupported status")
        except sqlite3.IntegrityError:
            pass

        # ON DELETE CASCADE removes practice_sessions and feedback when user is deleted
        conn.execute("DELETE FROM users WHERE id = 'u1'")
        assert conn.execute("SELECT COUNT(*) FROM practice_sessions").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 0

        # revoked_tokens PK uniqueness
        conn.execute(
            "INSERT INTO revoked_tokens (jti, expires_at) VALUES ('j1', '2026-12-31T00:00:00Z')"
        )
        try:
            conn.execute(
                "INSERT INTO revoked_tokens (jti, expires_at) VALUES ('j1', '2026-12-31T00:00:00Z')"
            )
            raise AssertionError("Expected IntegrityError for duplicate jti")
        except sqlite3.IntegrityError:
            pass
    finally:
        conn.close()


def test_seed_exercises_fit_init_schema_constraints() -> None:
    conn = _sqlite_schema_conn()
    try:
        rows = _parse_seed_inserts(SEED_SQL.read_text(encoding="utf-8"))
        for i, row in enumerate(rows, start=1):
            slug, title, description, category, difficulty, instructions = row
            conn.execute(
                "INSERT INTO exercises (id, slug, title, description, category, difficulty, instructions) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"ex-{i}", slug, title, description, category, difficulty, instructions),
            )
        assert conn.execute("SELECT COUNT(*) FROM exercises").fetchone()[0] == 3

        # Duplicate slug rejected
        try:
            conn.execute(
                "INSERT INTO exercises (id, slug, title, description, category, difficulty, instructions) "
                "VALUES ('ex-dup', 'daily-introduction', 'Dup', 'D', 'speaking', 'beginner', 'I')"
            )
            raise AssertionError("Expected IntegrityError for duplicate exercise slug")
        except sqlite3.IntegrityError:
            pass

        # Invalid difficulty rejected
        try:
            conn.execute(
                "INSERT INTO exercises (id, slug, title, description, category, difficulty, instructions) "
                "VALUES ('ex-bad', 'bad-slug', 'Bad', 'D', 'speaking', 'expert', 'I')"
            )
            raise AssertionError("Expected IntegrityError for invalid difficulty")
        except sqlite3.IntegrityError:
            pass
    finally:
        conn.close()


def test_migration_0001_declares_all_expected_tables_and_indexes() -> None:
    migration_text = MIGRATION_0001.read_text(encoding="utf-8")
    for table in EXPECTED_TABLES:
        assert f'"{table}"' in migration_text
    for idx in (
        "uq_users_email_lower",
        "ix_practice_sessions_user_id",
        "ix_practice_sessions_user_created",
        "ix_revoked_tokens_expires_at",
        "ix_exercises_active_category",
    ):
        assert f'"{idx}"' in migration_text
    assert 'ondelete="CASCADE"' in migration_text
    assert "def upgrade()" in migration_text
    assert "def downgrade()" in migration_text


def test_sqlalchemy_models_and_sqlrepo_parity() -> None:
    """Actual SQLAlchemy metadata + SqlRepo lifecycle + cascade test (requires sqlalchemy)."""
    import pytest

    sqlalchemy = pytest.importorskip("sqlalchemy")
    from sqlalchemy import create_engine, event, inspect
    from sqlalchemy.orm import Session
    from sqlalchemy.pool import StaticPool
    from app.models import Base, Exercise, Feedback, PracticeSession, User, new_id, now
    from app.repositories import SqlRepo

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    # Verify table parity between SQLAlchemy metadata and 001_schema.sql
    inspector = inspect(engine)
    assert set(inspector.get_table_names()) == EXPECTED_TABLES

    with Session(engine, expire_on_commit=False) as session:
        repo = SqlRepo(session)
        user = repo.add(
            User(
                id=new_id(),
                email="parity@example.com",
                name="Parity User",
                password_hash="hashed",
                created_at=now(),
            )
        )
        ps = repo.add(
            PracticeSession(
                id=new_id(),
                user_id=user.id,
                title="Session 1",
                status="created",
                created_at=now(),
            )
        )
        assert repo.claim(ps.id) is True
        assert repo.claim(ps.id) is False
        repo.set_status(ps.id, "failed")
        assert repo.claim(ps.id) is True
        repo.save_result(
            Feedback(session_id=ps.id, data={"overall_score": 88.5}, created_at=now())
        )
        assert repo.get(PracticeSession, ps.id).status == "completed"

        # Verify Exercise model accepts 002_seed.sql columns with defaults
        for slug, title, description, category, difficulty, instructions in _parse_seed_inserts(
            SEED_SQL.read_text(encoding="utf-8")
        ):
            session.add(
                Exercise(
                    slug=slug,
                    title=title,
                    description=description,
                    category=category,
                    difficulty=difficulty,
                    instructions=instructions,
                )
            )
        session.commit()
        assert session.query(Exercise).count() == 3

        # Cascade delete via SQL foreign keys
        session.delete(user)
        session.commit()
        assert session.query(PracticeSession).count() == 0
        assert session.query(Feedback).count() == 0

    _ = sqlalchemy  # silence unused lint warning

