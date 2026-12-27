"""Messages that every instance must deliver: through Redis if set, otherwise locally.

Balls are not sent through Redis. Each instance reads them from PostgreSQL, so a lost Redis
message can never lose a ball; Redis only wakes the other instances up sooner.
"""
import asyncio
import json
import logging
from functools import lru_cache

import redis
import redis.asyncio

from app.core.config import get_settings
from app.websocket.hub import hub

log = logging.getLogger(__name__)
CHANNEL = "krikbuzz:events"


@lru_cache
def client() -> redis.Redis | None:
    url = get_settings().redis_url
    return redis.Redis.from_url(url, socket_timeout=2, socket_connect_timeout=2) if url else None


def _send(event: dict) -> bool:
    connection = client()
    if connection is None:
        return False
    try:
        connection.publish(CHANNEL, json.dumps(event))
        return True
    except redis.RedisError as error:
        log.warning("redis publish failed: %s", error)
        return False


def publish(match_id: str, message: dict) -> None:
    """Chat, commentary and summary messages. Safe to call from any thread."""
    if not _send({"match_id": match_id, "message": message}):
        hub.publish_threadsafe(match_id, message)


def wake() -> None:
    """A ball was committed."""
    hub.notify()
    _send({"wake": True})


def deliver(event: dict) -> None:
    if event.get("wake"):
        if hub.wake:
            hub.wake.set()
    else:
        hub.publish(event["match_id"], event["message"])


async def listen() -> None:
    url = get_settings().redis_url
    while True:
        connection = redis.asyncio.Redis.from_url(url)
        try:
            async with connection.pubsub() as pubsub:
                await pubsub.subscribe(CHANNEL)
                async for item in pubsub.listen():
                    if item["type"] == "message":
                        deliver(json.loads(item["data"]))
        except (redis.RedisError, OSError, ValueError, KeyError) as error:
            log.warning("redis subscriber restarting: %s", error)
            await asyncio.sleep(2)
        finally:
            await connection.aclose()
