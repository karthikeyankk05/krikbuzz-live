"""Application entry point: routes and background tasks."""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai import commentary, summary
from app.core.config import Settings, get_settings
from app.database.connection import get_session_factory
from app.models import Match
from app.routers import auth, matches, push, ws
from app.services.auth import bootstrap_admin
from app.services.scoring import game_innings, lock_match
from app.simulator import runner
from app.websocket import broadcaster, bus
from app.websocket.hub import hub


def prepare(settings: Settings) -> None:
    with get_session_factory()() as db:
        bootstrap_admin(db, settings)
        for match_id in [m.id for m in db.query(Match)]:
            game_innings(db, lock_match(db, match_id))
            db.commit()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. Tests can pass their own settings."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if len(settings.jwt_secret) < 32:
            raise RuntimeError("JWT_SECRET must be at least 32 characters")
        await asyncio.to_thread(prepare, settings)
        hub.start()
        cursors = await asyncio.to_thread(broadcaster.initial_cursors)
        tasks = [asyncio.create_task(broadcaster.run(cursors))]
        if settings.redis_url:
            tasks.append(asyncio.create_task(bus.listen()))
        if settings.simulator_enabled:
            tasks += [asyncio.create_task(runner.run(settings)),
                      asyncio.create_task(commentary.run()),
                      asyncio.create_task(summary.run())]
        yield
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    app = FastAPI(title="Krikbuzz Live API", lifespan=lifespan)

    # CORS: browsers only let these frontend origins read our responses.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origin_list,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    for module in (auth, matches, push, ws):
        app.include_router(module.router)
    return app


app = create_app()
