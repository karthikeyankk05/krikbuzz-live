from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import create_token, hash_password, verify_password
from app.models import User

# Checked when the email is unknown, so response time does not reveal which emails exist.
DUMMY_HASH = hash_password("not-a-real-password")


def public_user(user: User) -> dict:
    return {"id": str(user.id), "email": user.email, "name": user.name, "role": user.role}


def session_for(user: User) -> dict:
    return {"token": create_token(user.id), "user": public_user(user)}


def signup(db: Session, email: str, password: str, name: str) -> dict:
    user = User(email=email, name=name, password_hash=hash_password(password), role="fan")
    db.add(user)
    try:
        db.commit()  # the unique constraint decides, even for simultaneous requests
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")
    return session_for(user)


def login(db: Session, email: str, password: str) -> dict:
    user = db.scalar(select(User).where(User.email == email))
    if not verify_password(password, user.password_hash if user else DUMMY_HASH) or user is None:
        raise HTTPException(401, "Invalid email or password")
    return session_for(user)


def bootstrap_admin(db: Session, settings: Settings) -> None:
    """Create the first admin from ADMIN_EMAIL / ADMIN_PASSWORD."""
    email, password = settings.admin_email.strip().lower(), settings.admin_password
    if not email or not password:
        return
    if not 12 <= len(password.encode()) <= 72:
        raise RuntimeError("ADMIN_PASSWORD must be 12 to 72 bytes")
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        # Never promote silently: someone may have signed up with this address first.
        if existing.role != "admin":
            raise RuntimeError("ADMIN_EMAIL belongs to a fan account; choose another address")
        return
    db.add(User(email=email, name="Admin", password_hash=hash_password(password), role="admin"))
    db.commit()
