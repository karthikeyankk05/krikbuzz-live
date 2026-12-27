"""Database fixtures. They need a real PostgreSQL given in TEST_DATABASE_URL."""
import os

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import Settings


@pytest.fixture(scope="session")
def database_url() -> str:
    raw = os.environ.get("TEST_DATABASE_URL")
    if not raw:
        pytest.skip("TEST_DATABASE_URL is not set")
    url = Settings(database_url=raw).database_url
    # These tests drop every table, so refuse anything that is not clearly a test database.
    if not make_url(url).database.endswith("_test"):
        pytest.exit("TEST_DATABASE_URL must name a database ending in _test", returncode=2)
    return url


@pytest.fixture(scope="session")
def alembic_config(database_url: str) -> Config:
    config = Config("alembic.ini")
    config.attributes["url"] = database_url
    return config


@pytest.fixture(scope="session")
def engine(database_url: str, alembic_config: Config):
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
    engine = create_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    """A session whose changes are rolled back after each test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def app_env(engine, database_url, monkeypatch):
    """A clean database and settings for tests that go through the real API."""
    from sqlalchemy import text

    from app.core import ratelimit
    from app.core.config import get_settings
    from app.database import connection
    from app.websocket import bus

    def clean():
        with engine.begin() as c:
            c.execute(text("TRUNCATE users, matches CASCADE"))
            c.execute(text("INSERT INTO matches (id, team_a, team_b) "
                           "VALUES ('demo', 'Madurai Meteors', 'Coastal Kings')"))

    for name, value in {
        "DATABASE_URL": database_url, "DIRECT_DATABASE_URL": database_url,
        "JWT_SECRET": "test-secret-" * 4, "ADMIN_EMAIL": "admin@example.com",
        "ADMIN_PASSWORD": "admin-password-123", "SIMULATOR_ENABLED": "false", "GEMINI_API_KEY": "", "REDIS_URL": "",
        "VAPID_PUBLIC_KEY": "", "VAPID_PRIVATE_KEY": "",
    }.items():
        monkeypatch.setenv(name, value)
    for cached in (get_settings, connection.get_engine, connection.get_session_factory):
        cached.cache_clear()
    ratelimit.reset()
    bus.client.cache_clear()
    clean()
    yield
    connection.get_engine().dispose()
    clean()
    for cached in (get_settings, connection.get_engine, connection.get_session_factory):
        cached.cache_clear()


@pytest.fixture
def client(app_env):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture
def fan(client):
    body = {"email": "fan@example.com", "password": "securepassword", "name": "Fan"}
    token = client.post("/api/auth/signup", json=body).json()["token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin(client):
    body = {"email": "admin@example.com", "password": "admin-password-123"}
    token = client.post("/api/auth/login", json=body).json()["token"]
    return {"Authorization": f"Bearer {token}"}
