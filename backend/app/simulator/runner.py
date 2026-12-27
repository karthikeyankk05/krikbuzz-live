"""Background task: exactly one process (the lock holder) plays balls."""
import asyncio
import logging

from sqlalchemy import create_engine, pool, text

from app.core.config import Settings
from app.database.connection import get_session_factory
from app.services import push
from app.services.scoring import play_ball
from app.websocket import bus

log = logging.getLogger(__name__)
LOCK_KEY = 728_311


def _tick() -> None:
    with get_session_factory()() as db:
        ball = play_ball(db, "demo")
    bus.wake()
    push.notify_wicket(ball)


async def run(settings: Settings) -> None:
    # A session-level advisory lock lives as long as this dedicated, unpooled connection.
    engine = create_engine(settings.migration_url, poolclass=pool.NullPool, isolation_level="AUTOCOMMIT")
    connection = None
    loop = asyncio.get_running_loop()
    try:
        while True:
            started = loop.time()
            try:
                if connection is None:
                    candidate = await asyncio.to_thread(engine.connect)
                    if candidate.scalar(text("SELECT pg_try_advisory_lock(:k)"), {"k": LOCK_KEY}):
                        connection = candidate
                    else:
                        candidate.close()  # another process is the simulator
                if connection is not None:
                    await asyncio.to_thread(connection.execute, text("SELECT 1"))  # still the leader?
                    await asyncio.to_thread(_tick)
            except Exception:
                log.exception("simulator tick failed; retrying")
                if connection is not None:
                    connection.invalidate()
                    connection.close()
                    connection = None
            await asyncio.sleep(max(0, settings.tick_seconds - (loop.time() - started)))
    finally:
        if connection is not None:
            connection.close()
        engine.dispose()
