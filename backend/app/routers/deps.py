"""Shared route dependencies: who is calling, and are they allowed."""
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import read_token
from app.database.connection import get_db
from app.models import Match, User

bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)
) -> User:
    error = HTTPException(401, "Not authenticated", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise error
    try:
        user_id = read_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError):
        raise error
    user = db.get(User, user_id)  # role always comes from the database, not the token
    if user is None:
        raise error
    return user


def require_admin(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admin only")
    return user


def existing_match(id: str, db: Session = Depends(get_db)) -> Match:
    match = db.get(Match, id)
    if match is None:
        raise HTTPException(404, "Match not found")
    return match
