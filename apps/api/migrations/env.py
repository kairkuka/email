from logging.config import fileConfig

from sqlalchemy import create_engine, pool

from alembic import context

# -- App wiring ----------------------------------------------------------------
# Import Base and all models so that autogenerate can see every table.
from app.core.config import settings
from app.db.base import Base
import app.models  # noqa: F401 — registers all ORM classes with Base.metadata

# -- Alembic config ------------------------------------------------------------
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Override the URL from our app config so a single source of truth is used.
config.set_main_option("sqlalchemy.url", settings.database_url)

target_metadata = Base.metadata


# ------------------------------------------------------------------------------

def _prepare_sqlite(url: str) -> dict:
    if not url.startswith("sqlite"):
        return {}
    # Ensure the parent directory for file-based SQLite DBs exists.
    if "///" in url and not url.endswith(":memory:"):
        from pathlib import Path

        db_path = Path(url.split("///", 1)[-1])
        db_path.parent.mkdir(parents=True, exist_ok=True)
    return {"connect_args": {"check_same_thread": False}}


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=url.startswith("sqlite"),  # required for SQLite ALTER support
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    url = config.get_main_option("sqlalchemy.url")
    connectable = create_engine(url, poolclass=pool.NullPool, **_prepare_sqlite(url))

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=url.startswith("sqlite"),  # required for SQLite ALTER support
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
