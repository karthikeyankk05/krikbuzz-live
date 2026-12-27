"""Sliding window limiter: shared through Redis when configured, else per process."""
import logging
import threading
import time
import uuid
from collections import defaultdict, deque

import redis
from fastapi import HTTPException

from app.websocket import bus

log = logging.getLogger(__name__)
_hits: dict[str, deque[float]] = defaultdict(deque)
_lock = threading.Lock()

# Runs inside Redis as one step, so two instances cannot both take the last slot.
SCRIPT = """
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[1] - ARGV[2])
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[3]) then
  local first = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')
  return math.ceil(first[2] + ARGV[2] - ARGV[1])
end
redis.call('ZADD', KEYS[1], ARGV[1], ARGV[4])
redis.call('EXPIRE', KEYS[1], math.ceil(ARGV[2]))
return 0
"""


def _refuse(wait: int) -> None:
    raise HTTPException(429, "Too many requests", headers={"Retry-After": str(max(1, wait))})


def limit(key: str, max_hits: int, window: float) -> None:
    connection = bus.client()
    if connection is not None:
        try:
            wait = connection.eval(SCRIPT, 1, f"krikbuzz:limit:{key}", time.time(), window,
                                   max_hits, uuid.uuid4().hex)
            if wait:
                _refuse(int(wait))
            return
        except redis.RedisError as error:
            log.warning("redis limiter unavailable, using local memory: %s", error)
    now = time.monotonic()
    with _lock:
        hits = _hits[key]
        while hits and hits[0] <= now - window:
            hits.popleft()
        if len(hits) >= max_hits:
            _refuse(int(hits[0] + window - now) + 1)
        hits.append(now)


def reset() -> None:
    with _lock:
        _hits.clear()
