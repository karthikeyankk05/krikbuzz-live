"""Read models: everything is computed from stored balls."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AICommentary, Ball, Innings, InningsSummary, Match
from app.simulator.engine import overs_text, run_rate

BALL_FIELDS = (
    "seq", "over_no", "ball_in_over", "is_legal", "batter", "non_striker", "bowler",
    "runs_bat", "runs_extra", "extra_type", "wicket_type", "dismissed",
    "score_runs", "score_wickets",
)


def _ball_query(match_id: str):
    return (select(Ball, Innings.game_no, Innings.innings_no, AICommentary.text, AICommentary.source)
            .join(Innings, Innings.id == Ball.innings_id)
            .outerjoin(AICommentary, AICommentary.ball_id == Ball.id)
            .where(Ball.match_id == match_id))


def _serialize(ball: Ball, game: int, innings: int, text: str | None, source: str | None) -> dict:
    data = {name: getattr(ball, name) for name in BALL_FIELDS}
    data.update(id=str(ball.id), game=game, innings=innings,
                overs=overs_text(ball.legal_balls_after), commentary=text,
                commentary_source=source, created_at=ball.created_at.isoformat())
    return data


def balls_since(db: Session, match_id: str, since: int, limit: int | None = None) -> list[dict]:
    query = _ball_query(match_id).where(Ball.seq > since).order_by(Ball.seq)
    if limit:
        query = query.limit(limit)
    return [_serialize(*row) for row in db.execute(query)]


def recent_balls(db: Session, match_id: str, count: int) -> list[dict]:
    query = _ball_query(match_id).order_by(Ball.seq.desc()).limit(count)
    return [_serialize(*row) for row in db.execute(query)][::-1]


def innings_card(db: Session, innings: Innings) -> dict:
    balls = db.scalars(select(Ball).where(Ball.innings_id == innings.id).order_by(Ball.seq)).all()
    batters: dict[str, dict] = {}
    bowlers: dict[str, dict] = {}

    def batter(name: str) -> dict:
        return batters.setdefault(name, {"name": name, "runs": 0, "balls": 0, "fours": 0,
                                         "sixes": 0, "out": None})

    for b in balls:
        row = batter(b.batter)
        batter(b.non_striker)
        row["runs"] += b.runs_bat
        row["balls"] += b.extra_type != "wide"
        row["fours"] += b.runs_bat == 4
        row["sixes"] += b.runs_bat == 6
        if b.dismissed:
            batter(b.dismissed)["out"] = b.wicket_type
        bowl = bowlers.setdefault(b.bowler, {"name": b.bowler, "balls": 0, "runs": 0, "wickets": 0})
        bowl["balls"] += b.is_legal
        # Byes and leg byes are not charged to the bowler; run outs are not credited.
        bowl["runs"] += b.runs_bat + (b.runs_extra if b.extra_type in ("wide", "no_ball") else 0)
        bowl["wickets"] += b.wicket_type not in (None, "run_out")
    for bowl in bowlers.values():
        bowl["overs"] = overs_text(bowl["balls"])

    return {
        "innings": innings.innings_no, "batting_team": innings.batting_team,
        "bowling_team": innings.bowling_team, "status": innings.status, "runs": innings.runs,
        "wickets": innings.wickets, "overs": overs_text(innings.legal_balls),
        "legal_balls": innings.legal_balls, "run_rate": run_rate(innings.runs, innings.legal_balls),
        "target": innings.target, "striker": innings.striker, "non_striker": innings.non_striker,
        "bowler": innings.bowler, "free_hit": innings.free_hit,
        "batters": list(batters.values()), "bowlers": list(bowlers.values()),
    }


def _result(db: Session, match: Match) -> str | None:
    rows = db.scalars(select(Innings).where(
        Innings.match_id == match.id, Innings.game_no == match.current_game - 1
    ).order_by(Innings.innings_no)).all()
    if len(rows) != 2:
        return None
    first, second = rows
    if second.runs > first.runs:
        return f"{second.batting_team} won by {10 - second.wickets} wickets"
    if second.runs < first.runs:
        return f"{first.batting_team} won by {first.runs - second.runs} runs"
    return "Previous game tied"


def snapshot(db: Session, match: Match) -> dict:
    rows = db.scalars(select(Innings).where(
        Innings.match_id == match.id, Innings.game_no == match.current_game
    ).order_by(Innings.innings_no)).all()
    cards = [innings_card(db, row) for row in rows]
    current = next((c for c in cards if c["status"] == "live"), cards[0] if cards else None)
    return {
        "id": match.id, "team_a": match.team_a, "team_b": match.team_b, "status": match.status,
        "game": match.current_game, "last_seq": match.last_seq, "current": current,
        "innings": cards, "previous_result": _result(db, match),
        "recent_balls": recent_balls(db, match.id, 30),
    }


def summaries(db: Session, match_id: str) -> list[dict]:
    rows = db.execute(
        select(InningsSummary, Innings).join(Innings, Innings.id == InningsSummary.innings_id)
        .where(Innings.match_id == match_id)
        .order_by(Innings.game_no.desc(), Innings.innings_no.desc()).limit(2)
    ).all()
    return [{"game": i.game_no, "innings": i.innings_no, "batting_team": i.batting_team,
             "runs": i.runs, "wickets": i.wickets, "overs": overs_text(i.legal_balls),
             "highlights": s.highlights, "source": s.source} for s, i in rows]
