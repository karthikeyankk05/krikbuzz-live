"""Every ball gets a template line when it is saved; AI lines replace them in batches.

This runs after the ball is committed, so it never delays scoring or broadcasting.
"""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.ai import gemini
from app.ai.grounding import numbers_are_grounded
from app.ai.pacer import Pacer
from app.core.config import get_settings
from app.database.connection import get_session_factory
from app.models import AICommentary, Ball
from app.websocket import bus

log = logging.getLogger(__name__)
BATCH = 120
MIN_BATCH = 6
EXPIRE = timedelta(minutes=30)
MAX_ATTEMPTS = 3

INSTRUCTION = (
    "Write one short, lively cricket commentary line (under 20 words) for each delivery in the "
    "JSON. Use only the fields given. Do not mention career records, milestones, partnerships, "
    "field positions, shot types or anything not in the data. "
    'Reply with a JSON array: [{"seq": number, "text": "..."}]'
)

pacer = Pacer()


def facts(ball: Ball) -> dict:
    return {
        "seq": ball.seq, "over": ball.over_no, "batter": ball.batter, "bowler": ball.bowler,
        "runs_off_bat": ball.runs_bat, "extra": ball.extra_type, "extra_runs": ball.runs_extra,
        "wicket": ball.wicket_type, "dismissed": ball.dismissed,
        "team_score": ball.score_runs, "team_wickets": ball.score_wickets,
    }


def template(ball: Ball) -> str:
    if ball.wicket_type:
        return f"WICKET! {ball.dismissed} is out {ball.wicket_type.replace('_', ' ')}. Bowler: {ball.bowler}."
    if ball.extra_type:
        return f"{ball.extra_type.replace('_', '-').title()} from {ball.bowler}: {ball.runs_extra + ball.runs_bat} added."
    if ball.runs_bat in (4, 6):
        return f"{'SIX' if ball.runs_bat == 6 else 'FOUR'}! {ball.batter} finds the boundary off {ball.bowler}."
    if ball.runs_bat == 0:
        return f"Dot ball. {ball.bowler} to {ball.batter}, no run."
    return f"{ball.batter} takes {ball.runs_bat} off {ball.bowler}."


def _keep_template(row: AICommentary, ball: Ball) -> None:
    row.text, row.source, row.status = row.text or template(ball), "template", "done"


def process_batch() -> list[dict]:
    """One round of work. Returns the upgraded lines to broadcast."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    upgraded: list[tuple[AICommentary, Ball]] = []
    with get_session_factory()() as db:
        base = (select(AICommentary, Ball).join(Ball, Ball.id == AICommentary.ball_id)
                .where(AICommentary.status == "pending")
                .with_for_update(of=AICommentary, skip_locked=True))
        # Without a key, or when far behind, the template line is final.
        old = base if not settings.gemini_api_key else base.where(AICommentary.created_at < now - EXPIRE)
        for row, ball in db.execute(old.limit(500)):
            _keep_template(row, ball)
        db.flush()

        if settings.gemini_api_key and pacer.ready(settings.ai_daily_commentary_budget):
            rows = db.execute(base.where(AICommentary.next_attempt_at <= func.now())
                              .order_by(Ball.seq).limit(BATCH)).all()
            if len(rows) >= MIN_BATCH:
                pacer.used()
                lines, retry = {}, False
                try:
                    reply = gemini.generate_json(
                        INSTRUCTION, {"deliveries": [facts(b) for _, b in rows]}, timeout=60)
                    lines = {item["seq"]: item["text"] for item in reply}
                except gemini.AIError as error:
                    log.warning("commentary: %s", error)
                    retry = error.retryable
                except (KeyError, TypeError):
                    retry = True
                for row, ball in rows:
                    text = lines.get(ball.seq)
                    if isinstance(text, str) and text.strip() and numbers_are_grounded(text, facts(ball)):
                        row.text, row.source, row.status = text.strip()[:300], "gemini", "done"
                        upgraded.append((row, ball))
                    elif retry and row.attempts + 1 < MAX_ATTEMPTS:
                        row.attempts += 1
                        row.next_attempt_at = now + timedelta(seconds=10 * 2 ** row.attempts)
                    else:
                        _keep_template(row, ball)
        messages = [{"type": "commentary", "seq": b.seq, "text": r.text, "source": r.source,
                     "match_id": b.match_id} for r, b in upgraded]
        db.commit()
    return messages


async def run() -> None:
    while True:
        try:
            for message in await asyncio.to_thread(process_batch):
                await asyncio.to_thread(bus.publish, message.pop("match_id"), message)
        except Exception:
            log.exception("commentary worker failed; retrying")
        await asyncio.sleep(3)
