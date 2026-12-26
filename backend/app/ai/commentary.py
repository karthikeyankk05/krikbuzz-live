"""Writes commentary after the ball is saved; it never delays scoring or broadcasting."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.ai import gemini
from app.ai.grounding import numbers_are_grounded
from app.core.config import get_settings
from app.database.connection import get_session_factory
from app.models import AICommentary, Ball
from app.websocket.hub import hub

log = logging.getLogger(__name__)
BATCH = 12
MIN_BATCH = 6
MAX_WAIT = timedelta(seconds=20)
STALE = timedelta(minutes=2)
MAX_ATTEMPTS = 3

INSTRUCTION = (
    "Write one short, lively cricket commentary line (under 20 words) for each delivery in the "
    "JSON. Use only the fields given. Do not mention career records, milestones, partnerships, "
    "field positions, shot types or anything not in the data. "
    'Reply with a JSON array: [{"seq": number, "text": "..."}]'
)

_budget = {"day": None, "used": 0}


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


def _use_budget() -> bool:
    today = datetime.now(timezone.utc).date()
    if _budget["day"] != today:
        _budget.update(day=today, used=0)
    if _budget["used"] >= get_settings().ai_daily_commentary_budget:
        return False
    _budget["used"] += 1
    return True


def process_batch() -> list[dict]:
    """One round of work. Returns the messages to broadcast."""
    now = datetime.now(timezone.utc)
    done: list[tuple[AICommentary, Ball]] = []

    def finish(row: AICommentary, ball: Ball, text: str, source: str) -> None:
        row.text, row.source, row.status = text[:300], source, "done"
        done.append((row, ball))

    with get_session_factory()() as db:
        # Old backlog gets templates at once, so the queue never grows without limit.
        base = (select(AICommentary, Ball).join(Ball, Ball.id == AICommentary.ball_id)
                .where(AICommentary.status == "pending")
                .with_for_update(of=AICommentary, skip_locked=True))
        for row, ball in db.execute(base.where(AICommentary.created_at < now - STALE).limit(200)):
            finish(row, ball, template(ball), "template")

        rows = [r for r in db.execute(
            base.where(AICommentary.next_attempt_at <= func.now()).order_by(Ball.seq).limit(BATCH))
            if r[0].status == "pending"]
        ready = rows and (len(rows) >= MIN_BATCH or rows[0][0].created_at <= now - MAX_WAIT)
        if ready or (rows and not get_settings().gemini_api_key):
            lines, retry = {}, False
            if get_settings().gemini_api_key and _use_budget():
                try:
                    reply = gemini.generate_json(
                        INSTRUCTION, {"deliveries": [facts(b) for _, b in rows]}, timeout=20)
                    lines = {item["seq"]: item["text"] for item in reply}
                except gemini.AIError as error:
                    log.warning("commentary: %s", error)
                    retry = error.retryable
                except (KeyError, TypeError):
                    retry = True
            for row, ball in rows:
                text = lines.get(ball.seq)
                if isinstance(text, str) and text.strip() and numbers_are_grounded(text, facts(ball)):
                    finish(row, ball, text.strip(), "gemini")
                elif retry and row.attempts + 1 < MAX_ATTEMPTS:
                    row.attempts += 1
                    row.next_attempt_at = now + timedelta(seconds=10 * 2 ** row.attempts)
                else:
                    finish(row, ball, template(ball), "template")
        messages = [{"type": "commentary", "seq": b.seq, "text": r.text, "source": r.source,
                     "match_id": b.match_id} for r, b in done]
        db.commit()
    return messages


async def run() -> None:
    while True:
        try:
            for message in await asyncio.to_thread(process_batch):
                hub.publish(message.pop("match_id"), message)
        except Exception:
            log.exception("commentary worker failed; retrying")
        await asyncio.sleep(3)
