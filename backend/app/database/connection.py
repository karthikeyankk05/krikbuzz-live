"""Engine and session handling.

Synchronous SQLAlchemy is used on purpose: it is easier to follow, and FastAPI runs
normal `def` routes in a thread pool, so they do not block the event loop.
"""
from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if not url:
        raise RuntimeError("Set DATABASE_URL (see backend/.env.example)")
    # pool_pre_ping replaces connections that Neon closed while idle.
    return create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=10)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(get_engine(), expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed."""
    with get_session_factory()() as session:
        yield session
