from alembic import context
from sqlalchemy import create_engine, pool
from app.config import get_settings
from app.models import Base

config = context.config
target_metadata = Base.metadata


def _get_database_url() -> str:
    configured = config.get_main_option("sqlalchemy.url")
    if configured:
        return configured
    env_url = get_settings().database_url
    if not env_url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set DATABASE_URL in the environment/.env "
            "or pass sqlalchemy.url in alembic.ini before running migrations."
        )
    return env_url


def run_migrations_offline() -> None:
    """Emit SQL statements without opening a live database connection."""
    url = _get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live database connection."""
    engine = create_engine(_get_database_url(), poolclass=pool.NullPool)
    with engine.connect() as conn:
        context.configure(
            connection=conn,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
