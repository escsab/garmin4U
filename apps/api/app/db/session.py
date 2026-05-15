from pathlib import Path

from sqlalchemy import text
from sqlmodel import SQLModel, Session, create_engine

from app.core.config import get_settings

settings = get_settings()

if settings.database_url.startswith('sqlite:///'):
    db_file = settings.database_url.replace('sqlite:///', '', 1)
    Path(db_file).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(settings.database_url, echo=False)


def _run_compat_migrations() -> None:
    """
    Lightweight forward-compat migrations for local SQLite and Postgres usage.

    We keep this minimal to avoid manual breakages when models evolve without
    a full Alembic pipeline yet.
    """
    with engine.begin() as conn:
        # Backward compatibility: older versions used derived_metric.metadata,
        # newer versions use derived_metric.metric_meta.
        try:
            columns = conn.execute(text("PRAGMA table_info('derived_metric')")).fetchall()
        except Exception:  # noqa: BLE001
            return

        column_names = {str(row[1]) for row in columns}
        if not column_names:
            return

        if 'metric_meta' not in column_names:
            conn.execute(text("ALTER TABLE derived_metric ADD COLUMN metric_meta JSON"))
        if 'metadata' in column_names:
            conn.execute(
                text(
                    "UPDATE derived_metric "
                    "SET metric_meta = metadata "
                    "WHERE metric_meta IS NULL AND metadata IS NOT NULL"
                )
            )


def init_db() -> None:
    from app.models import entities  # noqa: F401

    SQLModel.metadata.create_all(engine)
    _run_compat_migrations()


def get_session() -> Session:
    with Session(engine) as session:
        yield session
