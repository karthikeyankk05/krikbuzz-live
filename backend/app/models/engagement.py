"""Fan activity and AI output."""
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, Timestamps, UUIDKey


class Prediction(UUIDKey, Timestamps, Base):
    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint("user_id", "innings_id", "over_no"),
        Index(None, "innings_id", "over_no"),
        CheckConstraint("over_no BETWEEN 1 AND 20", name="over_no"),
        CheckConstraint("bucket IN ('0-5', '6-10', '11+')", name="bucket"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    innings_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("innings.id", ondelete="CASCADE"))
    over_no: Mapped[int] = mapped_column(Integer)
    bucket: Mapped[str] = mapped_column(String(4))


class PredictionScore(UUIDKey, Timestamps, Base):
    __tablename__ = "prediction_scores"
    __table_args__ = (
        CheckConstraint("points IN (0, 3, 10)", name="points"),
        CheckConstraint("actual_runs >= 0", name="actual_runs"),
        CheckConstraint("actual_bucket IN ('0-5', '6-10', '11+')", name="actual_bucket"),
    )

    prediction_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("predictions.id", ondelete="CASCADE"), unique=True
    )
    actual_runs: Mapped[int] = mapped_column(Integer)
    actual_bucket: Mapped[str] = mapped_column(String(4))
    points: Mapped[int] = mapped_column(Integer)


class ChatMessage(UUIDKey, Timestamps, Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index(None, "match_id", "created_at"),
        CheckConstraint("char_length(btrim(text)) > 0", name="text_not_blank"),
    )

    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(String(280))


class InningsSummary(UUIDKey, Timestamps, Base):
    __tablename__ = "innings_summaries"
    __table_args__ = (CheckConstraint("source IN ('gemini', 'template')", name="source"),)

    innings_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("innings.id", ondelete="CASCADE"), unique=True
    )
    highlights: Mapped[list] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(10))


class PushSubscription(UUIDKey, Timestamps, Base):
    __tablename__ = "push_subscriptions"
    __table_args__ = (Index(None, "user_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    endpoint: Mapped[str] = mapped_column(String(1000), unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))


class AICommentary(UUIDKey, Timestamps, Base):
    __tablename__ = "ai_commentary"
    __table_args__ = (
        Index(None, "status", "next_attempt_at"),
        CheckConstraint("status IN ('pending', 'done', 'failed')", name="status"),
        CheckConstraint("source IN ('gemini', 'template')", name="source"),
        CheckConstraint("attempts >= 0", name="attempts"),
        CheckConstraint(
            "status <> 'done' OR (text IS NOT NULL AND source IS NOT NULL)", name="done_has_text"
        ),
    )

    ball_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("balls.id", ondelete="CASCADE"), unique=True
    )
    text: Mapped[str | None] = mapped_column(String(300))
    source: Mapped[str | None] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), server_default="pending")
    attempts: Mapped[int] = mapped_column(Integer, server_default="0")
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
