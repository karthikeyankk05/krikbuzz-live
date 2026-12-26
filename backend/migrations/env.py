"""Alembic reads this file to connect and to compare models with the database."""
from alembic import context
from sqlalchemy import create_engine, pool

from app import models  # noqa: F401  (registers the tables)
from app.core.config import get_settings
from app.database.base import Base

# Tests pass a URL explicitly; normal runs use the environment.
url = context.config.attributes.get("url") or get_settings().migration_url

engine = create_engine(url, poolclass=pool.NullPool)
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
