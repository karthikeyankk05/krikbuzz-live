"""Three highlights for each finished innings, built from stored balls."""
import asyncio
import logging
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.ai import gemini
from app.ai.grounding import numbers_are_grounded
from app.ai.pacer import Pacer
from app.core.config import get_settings
from app.database.connection import get_session_factory
from app.models import Ball, Innings, InningsSummary
from app.services.matches import innings_card
from app.websocket import bus

log = logging.getLogger(__name__)
pacer = Pacer()

INSTRUCTION = (
    "Write exactly 3 short highlights (under 25 words each) of this finished cricket innings, "
    "using ONLY the facts in the JSON. Do not add records, history or events. "
    'Reply with JSON: {"highlights": ["...", "...", "..."]}'
)


def facts_for(db, innings: Innings) -> dict:
    card = innings_card(db, innings)
    overs: dict[int, int] = defaultdict(int)
    for ball in db.scalars(select(Ball).where(Ball.innings_id == innings.id)):
        overs[ball.over_no] += ball.runs_bat + ball.runs_extra
    best_over = max(overs, key=overs.get)
    batter = max(card["batters"], key=lambda b: b["runs"])
    bowler = max(card["bowlers"], key=lambda b: (b["wickets"], -b["runs"]))
    return {
        "team": card["batting_team"], "runs": card["runs"], "wickets": card["wickets"],
        "overs": card["overs"],
        "top_batter": {k: batter[k] for k in ("name", "runs", "balls", "fours", "sixes")},
        "best_bowler": {k: bowler[k] for k in ("name", "wickets", "runs", "overs")},
        "biggest_over": {"over": best_over, "runs": overs[best_over]},
    }


def template(f: dict) -> list[str]:
    bat, bowl, over = f["top_batter"], f["best_bowler"], f["biggest_over"]
    return [
        f"{f['team']} finished on {f['runs']}/{f['wickets']} in {f['overs']} overs.",
        f"{bat['name']} top scored with {bat['runs']} from {bat['balls']} balls.",
        f"{bowl['name']} took {bowl['wickets']}/{bowl['runs']}; over {over['over']} went for {over['runs']}.",
    ]


def summarise_next() -> dict | None:
    """Summarise the newest finished innings that has no summary yet."""
    settings = get_settings()
    with get_session_factory()() as db:
        innings = db.scalar(
            select(Innings).outerjoin(InningsSummary, InningsSummary.innings_id == Innings.id)
            .where(Innings.status == "complete", InningsSummary.id.is_(None))
            .order_by(Innings.game_no.desc(), Innings.innings_no.desc()).limit(1))
        if innings is None:
            return None
        facts, match_id, innings_id = facts_for(db, innings), innings.match_id, innings.id
        db.rollback()  # no open transaction while waiting for the AI
        highlights, source = template(facts), "template"
        if settings.gemini_api_key and pacer.ready(settings.ai_daily_summary_budget):
            pacer.used()
            try:
                reply = gemini.generate_json(INSTRUCTION, facts, timeout=20)
                lines = reply.get("highlights") if isinstance(reply, dict) else None
                if (isinstance(lines, list) and len(lines) == 3
                        and all(isinstance(x, str) and x.strip() for x in lines)
                        and numbers_are_grounded(" ".join(lines), facts)):
                    highlights, source = [x.strip()[:300] for x in lines], "gemini"
            except gemini.AIError as error:
                log.warning("summary: %s", error)
        db.add(InningsSummary(innings_id=innings_id, highlights=highlights, source=source))
        try:
            db.commit()
        except IntegrityError:  # another instance wrote it first
            return None
    return {"match_id": match_id, "type": "summary"}


async def run() -> None:
    while True:
        try:
            message = await asyncio.to_thread(summarise_next)
            if message:
                await asyncio.to_thread(bus.publish, message.pop("match_id"), message)
        except Exception:
            log.exception("summary worker failed; retrying")
        await asyncio.sleep(5)
