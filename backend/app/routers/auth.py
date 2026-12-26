from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.ratelimit import limit
from app.database.connection import get_db
from app.models import User
from app.routers.deps import current_user
from app.schemas.api import LoginIn, SignupIn
from app.services import auth

router = APIRouter(prefix="/api/auth")


def throttle(request: Request) -> None:
    """Slows down password guessing."""
    limit(f"auth:{request.client.host if request.client else '?'}", 20, 60)


@router.post("/signup", dependencies=[Depends(throttle)])
def signup(body: SignupIn, db: Session = Depends(get_db)):
    return auth.signup(db, body.email, body.password, body.name)


@router.post("/login", dependencies=[Depends(throttle)])
def login(body: LoginIn, db: Session = Depends(get_db)):
    # Per account too: behind a proxy the client address can be spoofed.
    limit(f"login:{body.email}", 10, 60)
    return auth.login(db, body.email, body.password)


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"user": auth.public_user(user)}
