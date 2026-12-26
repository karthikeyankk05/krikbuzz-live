"""The database itself must reject invalid data, whatever the application does."""
import uuid

import pytest
from alembic import command
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import Ball, Innings, Match, Prediction, PredictionScore, User


def new_user(**overrides) -> User:
    values = {"email": f"{uuid.uuid4().hex}@example.com", "name": "Fan", "password_hash": "x"}
    return User(**{**values, **overrides})


def new_innings(db, match_id="demo", innings_no=1) -> Innings:
    innings = Innings(match_id=match_id, game_no=1, innings_no=innings_no, batting_team="A", bowling_team="B")
    db.add(innings)
    db.flush()
    return innings


def new_ball(innings: Innings, **overrides) -> Ball:
    values = {
        "match_id": innings.match_id, "innings_id": innings.id, "seq": 1, "over_no": 1,
        "ball_in_over": 1, "is_legal": True, "batter": "P1", "non_striker": "P2", "bowler": "P3",
        "score_runs": 0, "score_wickets": 0, "legal_balls_after": 1,
    }
    return Ball(**{**values, **overrides})


def rejected(db, row, constraint: str):
    db.add(row)
    with pytest.raises(IntegrityError) as error:
        db.flush()
    assert error.value.orig.diag.constraint_name == constraint


def test_demo_match_is_seeded(db):
    match = db.scalar(select(Match).where(Match.id == "demo"))
    assert (match.status, match.last_seq, match.current_game) == ("live", 0, 1)


def test_new_users_are_fans(db):
    user = new_user()
    db.add(user)
    db.flush()
    db.refresh(user)
    assert user.role == "fan" and user.created_at is not None


def test_duplicate_email_is_rejected(db):
    db.add(new_user(email="same@example.com"))
    db.flush()
    rejected(db, new_user(email="same@example.com"), "uq_users_email")


def test_uppercase_email_is_rejected(db):
    rejected(db, new_user(email="Fan@Example.com"), "ck_users_email_lowercase")


def test_unknown_role_is_rejected(db):
    rejected(db, new_user(role="root"), "ck_users_role")


def test_duplicate_sequence_number_is_rejected(db):
    innings = new_innings(db)
    db.add(new_ball(innings))
    db.flush()
    rejected(db, new_ball(innings), "uq_balls_match_id_seq")


def test_ball_cannot_use_another_matchs_innings(db):
    db.add(Match(id="other", team_a="A", team_b="B"))
    db.flush()
    innings = new_innings(db)
    rejected(db, new_ball(innings, match_id="other"), "fk_balls_innings_id_match_id")


def test_wide_cannot_be_a_legal_delivery(db):
    innings = new_innings(db)
    rejected(db, new_ball(innings, extra_type="wide", is_legal=True), "ck_balls_legality")


def test_eleventh_wicket_is_rejected(db):
    innings = new_innings(db)
    innings.wickets = 11
    with pytest.raises(IntegrityError):
        db.flush()


def test_one_prediction_per_user_per_over_and_valid_points(db):
    user = new_user()
    db.add(user)
    db.flush()
    innings = new_innings(db)
    first = Prediction(user_id=user.id, innings_id=innings.id, over_no=5, bucket="6-10")
    db.add(first)
    db.flush()
    savepoint = db.begin_nested()
    rejected(
        db, Prediction(user_id=user.id, innings_id=innings.id, over_no=5, bucket="11+"),
        "uq_predictions_user_id_innings_id_over_no",
    )
    savepoint.rollback()
    rejected(
        db, PredictionScore(prediction_id=first.id, actual_runs=7, actual_bucket="6-10", points=5),
        "ck_prediction_scores_points",
    )


def test_migration_matches_models_and_reverses(engine, alembic_config):
    command.check(alembic_config)  # fails if models and migration have drifted apart
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
