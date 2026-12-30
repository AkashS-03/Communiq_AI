"""Safe container entrypoint for CommuniqAI FastAPI backend.

Responsibilities:
1. Build DATABASE_URL safely using SQLAlchemy's URL.create() so special
   characters in PostgreSQL credentials are percent-encoded properly.
2. Never print credentials or full connection strings to logs.
3. Handle Alembic conservatively:
   - Completely empty DB -> run `alembic upgrade head`.
   - DB with `alembic_version` -> run `alembic upgrade head`.
   - DB with user tables and NO `alembic_version` -> inspect and report ONLY
     (never blindly stamp, drop, or overwrite existing data).
4. Exec uvicorn cleanly so container signals propagate to the server.
"""

from __future__ import annotations

import os
import subprocess
import sys

from sqlalchemy import create_engine, inspect, pool
from sqlalchemy.engine import URL

EXPECTED_TABLES = {
    "users",
    "practice_sessions",
    "feedback",
    "revoked_tokens",
    "exercises",
}


def _configure_database_url() -> str | None:
    explicit = os.getenv("DATABASE_URL", "").strip()
    if explicit:
        return explicit

    host = os.getenv("POSTGRES_HOST", "").strip()
    database = os.getenv("POSTGRES_DB", "").strip()
    user = os.getenv("POSTGRES_USER", "").strip()
    password = os.getenv("POSTGRES_PASSWORD", "")
    port_raw = os.getenv("POSTGRES_PORT", "5432").strip()

    if not (host and database and user):
        return None

    port = int(port_raw) if port_raw.isdigit() else 5432
    url = URL.create(
        drivername="postgresql+psycopg",
        username=user,
        password=password,
        host=host,
        port=port,
        database=database,
    )
    rendered = url.render_as_string(hide_password=False)
    os.environ["DATABASE_URL"] = rendered
    return rendered


def _handle_migrations(database_url: str) -> None:
    engine = create_engine(database_url, poolclass=pool.NullPool)
    try:
        with engine.connect() as conn:
            tables = set(inspect(conn).get_table_names())
    finally:
        engine.dispose()

    has_alembic = "alembic_version" in tables
    user_tables = tables - {"alembic_version"}

    if not user_tables:
        print("[entrypoint] Database is empty; running 'alembic upgrade head'...", flush=True)
        subprocess.run(["alembic", "upgrade", "head"], check=True)
        return

    if has_alembic:
        print("[entrypoint] Found alembic_version; running 'alembic upgrade head'...", flush=True)
        subprocess.run(["alembic", "upgrade", "head"], check=True)
        return

    # Tables exist without alembic_version: NEVER blindly stamp or overwrite.
    missing = sorted(EXPECTED_TABLES - user_tables)
    extra = sorted(user_tables - EXPECTED_TABLES)
    print(
        "[entrypoint] Existing tables found WITHOUT 'alembic_version'. "
        "Skipping automatic migration and NOT stamping automatically.",
        flush=True,
    )
    print(f"[entrypoint] Detected tables: {sorted(user_tables)}", flush=True)
    if missing:
        print(
            f"[entrypoint] ERROR: Schema mismatch — missing expected tables: {missing}. "
            f"Unexpected tables: {extra}. Inspect your database volume manually before proceeding.",
            file=sys.stderr,
            flush=True,
        )
        sys.exit(1)

    if extra:
        print(
            f"[entrypoint] WARNING: Additional non-baseline tables detected: {extra}. "
            "Verify schema parity before manually running 'alembic stamp 0001_initial_schema'.",
            flush=True,
        )
    else:
        print(
            "[entrypoint] All 5 baseline tables match expected names. "
            "After verifying columns/constraints, you may manually run "
            "'alembic stamp 0001_initial_schema' to baseline Alembic tracking.",
            flush=True,
        )


def main() -> None:
    database_url = _configure_database_url()
    if database_url:
        _handle_migrations(database_url)
    else:
        print("[entrypoint] No DATABASE_URL/POSTGRES_* configured; starting in in-memory mode.", flush=True)

    port = os.getenv("PORT", "8000").strip() or "8000"
    os.execvp(
        "uvicorn",
        ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", port],
    )


if __name__ == "__main__":
    main()

