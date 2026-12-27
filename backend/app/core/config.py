"""Settings read from environment variables (or backend/.env locally)."""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    allowed_origins: str = "http://localhost:5173"
    database_url: str | None = None          # app connection (Neon pooled is fine)
    direct_database_url: str | None = None   # migrations and simulator lock (unpooled)

    jwt_secret: str = ""
    jwt_expire_minutes: int = 60 * 24
    admin_email: str = ""
    admin_password: str = ""

    simulator_enabled: bool = True
    tick_seconds: float = 2.5

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    # Gemini requests per day. They are spread evenly, so AI text lasts the whole day.
    ai_daily_commentary_budget: int = 300
    ai_daily_summary_budget: int = 100

    redis_url: str = ""  # optional: needed only when running two or more instances
    vapid_public_key: str = ""   # both VAPID keys enable wicket notifications
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:admin@example.com"

    @field_validator("database_url", "direct_database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str | None) -> str | None:
        """Neon gives postgresql:// URLs; tell SQLAlchemy to use the psycopg 3 driver."""
        if not url:
            return None
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        if not url.startswith("postgresql+psycopg://"):
            raise ValueError("database URL must be a PostgreSQL URL")
        return url

    @field_validator("allowed_origins")
    @classmethod
    def no_wildcard_origin(cls, value: str) -> str:
        if "*" in value:
            raise ValueError("list exact origins; wildcards are not allowed")
        return value

    @field_validator("tick_seconds")
    @classmethod
    def tick_within_contract(cls, value: float) -> float:
        if not 0 < value <= 3:
            raise ValueError("a delivery is required at least every 3 seconds")
        return value

    @property
    def origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def migration_url(self) -> str:
        url = self.direct_database_url or self.database_url
        if not url:
            raise RuntimeError("Set DATABASE_URL (see backend/.env.example)")
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
