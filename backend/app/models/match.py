import uuid

from sqlalchemy import (
    BigInteger, Boolean, CheckConstraint, ForeignKey, ForeignKeyConstraint, Index,
    Integer, String, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, Timestamps, UUIDKey


class Match(Timestamps, Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("current_game >= 1", name="current_game"),
        CheckConstraint("last_seq >= 0", name="last_seq"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # "demo"
    team_a: Mapped[str] = mapped_column(String(60))
    team_b: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(20), server_default="live")
    current_game: Mapped[int] = mapped_column(Integer, server_default="1")
    # Highest ball sequence number used so far; only changed while the row is locked.
    last_seq: Mapped[int] = mapped_column(BigInteger, server_default="0")


class Innings(UUIDKey, Timestamps, Base):
    __tablename__ = "innings"
    __table_args__ = (
        UniqueConstraint("match_id", "game_no", "innings_no"),
        UniqueConstraint("id", "match_id"),  # target of the balls foreign key
        CheckConstraint("innings_no IN (1, 2)", name="innings_no"),
        CheckConstraint("runs >= 0", name="runs"),
        CheckConstraint("wickets BETWEEN 0 AND 10", name="wickets"),
        CheckConstraint("legal_balls BETWEEN 0 AND 120", name="legal_balls"),
    )

    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    game_no: Mapped[int] = mapped_column(Integer)
    innings_no: Mapped[int] = mapped_column(Integer)
    batting_team: Mapped[str] = mapped_column(String(60))
    bowling_team: Mapped[str] = mapped_column(String(60))
    runs: Mapped[int] = mapped_column(Integer, server_default="0")
    wickets: Mapped[int] = mapped_column(Integer, server_default="0")
    legal_balls: Mapped[int] = mapped_column(Integer, server_default="0")
    target: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), server_default="live")
    striker: Mapped[str | None] = mapped_column(String(60))
    non_striker: Mapped[str | None] = mapped_column(String(60))
    bowler: Mapped[str | None] = mapped_column(String(60))
    free_hit: Mapped[bool] = mapped_column(Boolean, server_default="false")


class Ball(UUIDKey, Timestamps, Base):
    __tablename__ = "balls"
    __table_args__ = (
        # The ball's innings must belong to the ball's match.
        ForeignKeyConstraint(
            ["innings_id", "match_id"], ["innings.id", "innings.match_id"], ondelete="CASCADE"
        ),
        UniqueConstraint("match_id", "seq"),
        Index(None, "innings_id", "over_no", "seq"),
        CheckConstraint("seq > 0", name="seq"),
        CheckConstraint("over_no BETWEEN 1 AND 20", name="over_no"),
        CheckConstraint("ball_in_over BETWEEN 0 AND 6", name="ball_in_over"),
        CheckConstraint("runs_bat BETWEEN 0 AND 6", name="runs_bat"),
        CheckConstraint("runs_extra >= 0", name="runs_extra"),
        CheckConstraint("extra_type IN ('wide', 'no_ball', 'bye', 'leg_bye')", name="extra_type"),
        CheckConstraint(
            "wicket_type IN ('bowled', 'caught', 'lbw', 'run_out', 'stumped')", name="wicket_type"
        ),
        # Wides and no-balls are never legal; every other delivery is.
        CheckConstraint(
            "is_legal = (extra_type IS NULL OR extra_type NOT IN ('wide', 'no_ball'))",
            name="legality",
        ),
    )

    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    innings_id: Mapped[uuid.UUID] = mapped_column()
    seq: Mapped[int] = mapped_column(BigInteger)
    over_no: Mapped[int] = mapped_column(Integer)
    ball_in_over: Mapped[int] = mapped_column(Integer)  # legal balls bowled in this over
    is_legal: Mapped[bool] = mapped_column(Boolean)
    batter: Mapped[str] = mapped_column(String(60))
    non_striker: Mapped[str] = mapped_column(String(60))
    bowler: Mapped[str] = mapped_column(String(60))
    runs_bat: Mapped[int] = mapped_column(Integer, server_default="0")
    runs_extra: Mapped[int] = mapped_column(Integer, server_default="0")
    extra_type: Mapped[str | None] = mapped_column(String(10))
    wicket_type: Mapped[str | None] = mapped_column(String(10))
    dismissed: Mapped[str | None] = mapped_column(String(60))
    score_runs: Mapped[int] = mapped_column(Integer)  # innings total after this ball
    score_wickets: Mapped[int] = mapped_column(Integer)
    legal_balls_after: Mapped[int] = mapped_column(Integer)
