"""Password hashing and JSON Web Tokens."""
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings


def hash_password(password: str) -> str:
    # bcrypt is deliberately slow and salts every hash.
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    raw = password.encode()
    if len(raw) > 72:  # bcrypt's limit; signup rejects these too
        return False
    return bcrypt.checkpw(raw, hashed.encode())


def create_token(user_id: uuid.UUID) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=settings.jwt_expire_minutes)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def read_token(token: str) -> uuid.UUID:
    """Raises jwt.InvalidTokenError or ValueError if the token is bad or expired."""
    payload = jwt.decode(
        token, get_settings().jwt_secret, algorithms=["HS256"], options={"require": ["exp", "sub"]}
    )
    return uuid.UUID(payload["sub"])
