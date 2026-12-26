import uuid

from fastapi import HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Ball, Innings, Match, Prediction, PredictionScore, User

BUCKETS = ["0-5", "6-10", "11+"]


def bucket_for(runs: int) -> str:
    return "0-5" if runs <= 5 else "6-10" if runs <= 10 else "11+"


def points_for(predicted: str, actual: str) -> int:
    distance = abs(BUCKETS.index(predicted) - BUCKETS.index(actual))
    return {0: 10, 1: 3}.get(distance, 0)


def score_over(db: Session, innings_id: uuid.UUID, over_no: int) -> None:
    """Runs inside the transaction of the ball that ends the over."""
    runs = db.scalar(
        select(func.coalesce(func.sum(Ball.runs_bat + Ball.runs_extra), 0))
        .where(Ball.innings_id == innings_id, Ball.over_no == over_no)
    )
    actual = bucket_for(runs)
    pending = db.scalars(
        select(Prediction)
        .outerjoin(PredictionScore, PredictionScore.prediction_id == Prediction.id)
        .where(Prediction.innings_id == innings_id, Prediction.over_no == over_no,
               PredictionScore.id.is_(None))
    )
    for p in pending:
        db.add(PredictionScore(prediction_id=p.id, actual_runs=runs, actual_bucket=actual,
                               points=points_for(p.bucket, actual)))


def submit(db: Session, match_id: str, user: User, innings_no: int, over_no: int, bucket: str) -> dict:
    from app.services.scoring import game_innings, lock_match  # avoids a circular import

    # The same row lock the simulator takes, so the over cannot start while we check.
    match = lock_match(db, match_id)
    innings = game_innings(db, match)[innings_no - 1]
    started = db.scalar(
        select(Ball.id).where(Ball.innings_id == innings.id, Ball.over_no == over_no).limit(1)
    )
    if innings.status == "complete" or started:
        raise HTTPException(409, "Predictions for this over are locked")
    if db.scalar(select(Prediction.id).where(
            Prediction.user_id == user.id, Prediction.innings_id == innings.id,
            Prediction.over_no == over_no)):
        raise HTTPException(409, "You already predicted this over")
    prediction = Prediction(user_id=user.id, innings_id=innings.id, over_no=over_no, bucket=bucket)
    db.add(prediction)
    db.commit()
    return {"id": str(prediction.id), "innings": innings_no, "over": over_no, "bucket": bucket}


def leaderboard(db: Session, match_id: str) -> list[dict]:
    points = func.coalesce(func.sum(PredictionScore.points), 0)
    exact = func.count(case((PredictionScore.points == 10, 1)))
    adjacent = func.count(case((PredictionScore.points == 3, 1)))
    rows = db.execute(
        select(User.id, User.name, points.label("points"), exact.label("exact"),
               adjacent.label("adjacent"), func.count(Prediction.id).label("predictions"))
        .join(Prediction, Prediction.user_id == User.id)
        .join(Innings, Innings.id == Prediction.innings_id)
        .outerjoin(PredictionScore, PredictionScore.prediction_id == Prediction.id)
        .where(Innings.match_id == match_id)
        .group_by(User.id, User.name)
        .order_by(points.desc(), exact.desc(), User.name)
        .limit(100)
    ).all()
    table, rank, previous = [], 0, None
    for position, row in enumerate(rows, start=1):
        if row.points != previous:  # equal points share a rank: 1, 1, 3
            rank, previous = position, row.points
        table.append({"rank": rank, "user_id": str(row.id), "name": row.name, "points": row.points,
                      "exact": row.exact, "adjacent": row.adjacent, "predictions": row.predictions})
    return table


def history(db: Session, match: Match, user: User) -> list[dict]:
    rows = db.execute(
        select(Prediction, Innings, PredictionScore)
        .join(Innings, Innings.id == Prediction.innings_id)
        .outerjoin(PredictionScore, PredictionScore.prediction_id == Prediction.id)
        .where(Innings.match_id == match.id, Prediction.user_id == user.id)
        .order_by(Prediction.created_at.desc())
        .limit(50)
    ).all()
    return [{
        "id": str(p.id), "game": i.game_no, "innings": i.innings_no, "over": p.over_no,
        "bucket": p.bucket,
        "status": "scored" if s else ("void" if i.status == "complete" else "open"),
        "actual_runs": s.actual_runs if s else None, "points": s.points if s else None,
    } for p, i, s in rows]
