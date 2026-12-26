"""Publishes committed balls in sequence order.

Balls are read back from the database, so nothing unsaved is ever sent, order is always
right, and every app instance can serve its own sockets without sending a ball twice.
"""
import asyncio
import logging

from sqlalchemy import select

from app.database.connection import get_session_factory
from app.models import Match
from app.services.matches import balls_since
from app.websocket.hub import hub

log = logging.getLogger(__name__)
POLL_SECONDS = 0.5  # only matters for balls written by another process


def _latest() -> dict[str, int]:
    with get_session_factory()() as db:
        return dict(db.execute(select(Match.id, Match.last_seq)).all())


def _fetch(match_id: str, since: int) -> list[dict]:
    with get_session_factory()() as db:
        return balls_since(db, match_id, since, limit=100)


def ball_message(ball: dict) -> dict:
    return {"type": "ball", "seq": ball["seq"], "ball": ball}


async def run(cursors: dict[str, int]) -> None:
    while True:
        try:
            await asyncio.wait_for(hub.wake.wait(), POLL_SECONDS)
        except TimeoutError:
            pass
        hub.wake.clear()
        try:
            for match_id, last in (await asyncio.to_thread(_latest)).items():
                while cursors.get(match_id, 0) < last:
                    balls = await asyncio.to_thread(_fetch, match_id, cursors.get(match_id, 0))
                    for ball in balls:
                        hub.publish(match_id, ball_message(ball))
                        cursors[match_id] = ball["seq"]
        except Exception:
            log.exception("broadcast failed; retrying")


def initial_cursors() -> dict[str, int]:
    return _latest()
