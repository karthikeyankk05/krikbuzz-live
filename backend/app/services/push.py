"""Wicket notifications (Web Push)."""
import json
import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from fastapi import HTTPException
from pywebpush import WebPushException, webpush
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.connection import get_session_factory
from app.models import Ball, PushSubscription

log = logging.getLogger(__name__)
# The server sends requests to these addresses, so only real browser push services are allowed.
HOSTS = ("fcm.googleapis.com", "push.services.mozilla.com", "notify.windows.com", "push.apple.com")
MIN_GAP = 60  # demo wickets fall often; do not flood phones
MAX_DEVICES = 5
_sender = ThreadPoolExecutor(max_workers=1)  # keeps slow push services off the ball clock
_last_sent = 0.0


def enabled() -> bool:
    s = get_settings()
    return bool(s.vapid_public_key and s.vapid_private_key)


def allowed_endpoint(url: str) -> bool:
    parts = urlsplit(url)
    host = parts.hostname or ""
    return parts.scheme == "https" and any(host == h or host.endswith("." + h) for h in HOSTS)


def subscribe(db: Session, user_id: uuid.UUID, endpoint: str, p256dh: str, auth: str) -> None:
    if not enabled():
        raise HTTPException(503, "Notifications are not configured")
    if not allowed_endpoint(endpoint):
        raise HTTPException(422, "Unsupported push service")
    db.execute(delete(PushSubscription).where(PushSubscription.endpoint == endpoint))
    mine = db.scalars(select(PushSubscription).where(PushSubscription.user_id == user_id)
                      .order_by(PushSubscription.created_at)).all()
    for old in mine[:max(0, len(mine) - MAX_DEVICES + 1)]:
        db.delete(old)
    db.add(PushSubscription(user_id=user_id, endpoint=endpoint, p256dh=p256dh, auth=auth))
    db.commit()


def unsubscribe(db: Session, user_id: uuid.UUID, endpoint: str) -> None:
    db.execute(delete(PushSubscription).where(
        PushSubscription.endpoint == endpoint, PushSubscription.user_id == user_id))
    db.commit()


def send_to_all(title: str, body: str) -> None:
    settings = get_settings()
    with get_session_factory()() as db:
        subs = db.scalars(select(PushSubscription).limit(1000)).all()
        for sub in subs:
            try:
                webpush({"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
                        data=json.dumps({"title": title, "body": body}),
                        vapid_private_key=settings.vapid_private_key,
                        vapid_claims={"sub": settings.vapid_subject}, ttl=60, timeout=5)
            except WebPushException as error:
                status = getattr(error.response, "status_code", None)
                if status in (404, 410):  # the browser unsubscribed
                    db.delete(sub)
                else:
                    log.warning("push failed with status %s", status)
            except Exception:
                log.warning("push failed", exc_info=True)
        db.commit()


def notify_wicket(ball: Ball) -> None:
    global _last_sent
    if not ball.wicket_type or not enabled() or time.monotonic() - _last_sent < MIN_GAP:
        return
    _last_sent = time.monotonic()
    body = (f"{ball.dismissed} out ({ball.wicket_type.replace('_', ' ')}), "
            f"bowler {ball.bowler}. {ball.score_runs}/{ball.score_wickets}")
    _sender.submit(send_to_all, "Wicket!", body)
