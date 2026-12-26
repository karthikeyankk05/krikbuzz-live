import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_neon_url_uses_psycopg_driver():
    settings = Settings(database_url="postgresql://u:p@host/db?sslmode=require")
    assert settings.database_url == "postgresql+psycopg://u:p@host/db?sslmode=require"


def test_direct_url_is_preferred_for_migrations():
    settings = Settings(database_url="postgres://u:p@pooled/db", direct_database_url="postgres://u:p@direct/db")
    assert "@direct/" in settings.migration_url


@pytest.mark.parametrize("bad", [{"database_url": "sqlite:///x.db"}, {"allowed_origins": "*"}])
def test_unsafe_settings_are_rejected(bad):
    with pytest.raises(ValidationError):
        Settings(**bad)
