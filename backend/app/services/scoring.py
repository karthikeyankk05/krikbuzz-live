"""Writes one delivery to the database in a single transaction."""
import random
from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.commentary import template
from app.models import AICommentary, Ball, Innings, Match
from app.services.predictions import score_over
from app.simulator import engine


def lock_match(db: Session, match_id: str) -> Match:
    """SELECT ... FOR UPDATE: other writers wait here until we commit."""
    return db.execute(
        select(Match).where(Match.id == match_id).with_for_update()
        # Overwrite any copy already in the session: it may be older than the locked row.
        .execution_options(populate_existing=True)
    ).scalar_one()


def game_innings(db: Session, match: Match) -> list[Innings]:
    """Both innings rows of the current game, created together so fans can predict ahead."""
    query = (select(Innings)
             .where(Innings.match_id == match.id, Innings.game_no == match.current_game)
             .order_by(Innings.innings_no)
             .execution_options(populate_existing=True))
    rows = list(db.scalars(query))
    if rows:
        return rows
    teams = [match.team_a, match.team_b]
    if match.current_game % 2 == 0:
        teams.reverse()
    for number, (batting, bowling) in enumerate([teams, teams[::-1]], start=1):
        state = engine.new_innings(batting, bowling)
        rows.append(Innings(
            match_id=match.id, game_no=match.current_game, innings_no=number,
            batting_team=batting, bowling_team=bowling, striker=state.striker,
            non_striker=state.non_striker, bowler=state.bowler,
            status="live" if number == 1 else "upcoming",
            runs=0, wickets=0, legal_balls=0, free_hit=False,
        ))
    db.add_all(rows)
    db.flush()
    return rows


def state_of(row: Innings) -> engine.State:
    return engine.State(
        row.batting_team, row.bowling_team, row.striker, row.non_striker, row.bowler,
        row.runs, row.wickets, row.legal_balls, row.target, row.free_hit,
    )


def play_ball(db: Session, match_id: str, outcome: engine.Outcome | None = None,
              rng: random.Random | None = None) -> Ball:
    match = lock_match(db, match_id)
    first, second = game_innings(db, match)
    innings = first if first.status == "live" else second
    before = state_of(innings)
    outcome = outcome or engine.random_outcome(rng or random.Random(), before.free_hit)
    after = engine.apply(before, outcome)
    legal = engine.is_legal(outcome)
    over_no = before.legal_balls // 6 + 1

    match.last_seq += 1
    ball = Ball(
        match_id=match.id, innings_id=innings.id, seq=match.last_seq, over_no=over_no,
        ball_in_over=(after.legal_balls - 1) % 6 + 1 if legal else before.legal_balls % 6,
        is_legal=legal, batter=before.striker, non_striker=before.non_striker,
        bowler=before.bowler, dismissed=before.striker if outcome.wicket_type else None,
        score_runs=after.runs, score_wickets=after.wickets,
        legal_balls_after=after.legal_balls, **asdict(outcome),
    )
    db.add(ball)
    db.flush()
    db.add(AICommentary(ball_id=ball.id, text=template(ball), source="template"))

    for field in ("runs", "wickets", "legal_balls", "striker", "non_striker", "bowler", "free_hit"):
        setattr(innings, field, getattr(after, field))

    complete = engine.is_complete(after)
    if complete or (legal and after.legal_balls % 6 == 0):
        score_over(db, innings.id, over_no)
    if complete:
        innings.status = "complete"
        if innings.innings_no == 1:
            second.status = "live"
            second.target = after.runs + 1
        else:
            match.current_game += 1
            db.flush()
            game_innings(db, match)
    db.commit()  # the ball is durable before anyone is told about it
    return ball
