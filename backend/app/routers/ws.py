"""/ws?matchId=demo&since=123 — replay missed balls, then stream live ones."""
import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import get_settings
from app.database.connection import get_session_factory
from app.models import Match
from app.services.matches import balls_since
from app.websocket.broadcaster import ball_message
from app.websocket.hub import MAX_CLIENTS, Client, hub

router = APIRouter()
log = logging.getLogger(__name__)
PAGE = 500
PING_SECONDS = 15
SEND_TIMEOUT = 10


def _last_seq(match_id: str) -> int | None:
    with get_session_factory()() as db:
        match = db.get(Match, match_id)
        return match.last_seq if match else None


def _page(match_id: str, since: int) -> list[dict]:
    with get_session_factory()() as db:
        return balls_since(db, match_id, since, limit=PAGE)


async def _send(ws: WebSocket, message: dict) -> None:
    await asyncio.wait_for(ws.send_json(message), SEND_TIMEOUT)


async def _replay(ws: WebSocket, match_id: str, after: int) -> int:
    while True:
        balls = await asyncio.to_thread(_page, match_id, after)
        for ball in balls:
            await _send(ws, ball_message(ball))
            after = ball["seq"]
        if len(balls) < PAGE:
            return after


async def _stream(ws: WebSocket, client: Client, last_sent: int) -> None:
    last_sent = await _replay(ws, client.match_id, last_sent)
    while not client.overflowed:
        try:
            message = await asyncio.wait_for(client.queue.get(), PING_SECONDS)
        except TimeoutError:
            await _send(ws, {"type": "ping"})
            continue
        if message["type"] == "ball":
            if message["seq"] <= last_sent:
                continue  # already sent during replay
            if message["seq"] > last_sent + 1:  # hole: fill it from the database
                last_sent = await _replay(ws, client.match_id, last_sent)
                continue
            last_sent = message["seq"]
        await _send(ws, message)
    await ws.close(code=1013)


async def _drain_incoming(ws: WebSocket) -> None:
    """Clients send nothing we act on; reading is how we notice they left."""
    while (await ws.receive())["type"] != "websocket.disconnect":
        pass


@router.websocket("/ws")
async def live_feed(ws: WebSocket, matchId: str = "", since: str | None = None):
    await ws.accept()
    origin = ws.headers.get("origin")
    if origin and origin not in get_settings().origin_list:
        return await ws.close(code=1008, reason="origin not allowed")
    if since is not None and not (since.isdigit() and len(since) <= 18):
        return await ws.close(code=1008, reason="invalid since")
    if len(hub.clients) >= MAX_CLIENTS:
        return await ws.close(code=1013, reason="server busy")

    # Register BEFORE reading history, so balls committed meanwhile are queued, not lost.
    client = hub.register(matchId)
    try:
        last_seq = await asyncio.to_thread(_last_seq, matchId)
        if last_seq is None:
            return await ws.close(code=1008, reason="unknown match")
        start = last_seq if since is None else int(since)
        tasks = [asyncio.create_task(_stream(ws, client, start)),
                 asyncio.create_task(_drain_incoming(ws))]
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:  # also runs if this handler is cancelled (for example on shutdown)
            for task in tasks:
                task.cancel()
            # wait(), not gather(): it keeps an outer cancellation intact.
            await asyncio.wait(tasks)
            for task in tasks:
                if not task.cancelled() and task.exception():
                    log.info("websocket closed: %r", task.exception())
    except WebSocketDisconnect:
        pass
    finally:
        hub.unregister(client)
