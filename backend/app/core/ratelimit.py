"""In-memory sliding window limiter. Per process: move to Redis before adding instances."""
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException

_hits: dict[str, deque[float]] = defaultdict(deque)
_lock = threading.Lock()


def limit(key: str, max_hits: int, window: float) -> None:
    now = time.monotonic()
    with _lock:
        hits = _hits[key]
        while hits and hits[0] <= now - window:
            hits.popleft()
        if len(hits) >= max_hits:
            wait = int(hits[0] + window - now) + 1
            raise HTTPException(429, "Too many requests", headers={"Retry-After": str(wait)})
        hits.append(now)


def reset() -> None:
    with _lock:
        _hits.clear()
