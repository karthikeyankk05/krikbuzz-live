from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.ratelimit import limit
from app.database.connection import get_db
from app.models import User
from app.routers.deps import current_user
from app.services import push

router = APIRouter(prefix="/api/push")


class Keys(BaseModel):
    p256dh: str = Field(min_length=1, max_length=200)
    auth: str = Field(min_length=1, max_length=100)


class SubscriptionIn(BaseModel):
    endpoint: str = Field(min_length=1, max_length=1000)
    keys: Keys


class UnsubscribeIn(BaseModel):
    endpoint: str = Field(min_length=1, max_length=1000)


@router.get("/key")
def key():
    return {"key": get_settings().vapid_public_key if push.enabled() else None}


@router.post("/subscribe", status_code=201)
def subscribe(body: SubscriptionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    limit(f"push:{user.id}", 10, 60)
    push.subscribe(db, user.id, body.endpoint, body.keys.p256dh, body.keys.auth)
    return {"status": "subscribed"}


@router.post("/unsubscribe")
def unsubscribe(body: UnsubscribeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    push.unsubscribe(db, user.id, body.endpoint)
    return {"status": "unsubscribed"}
