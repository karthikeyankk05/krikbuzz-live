"""Importing this package registers every table on Base.metadata."""
from app.models.engagement import (
    AICommentary, ChatMessage, InningsSummary, Prediction, PredictionScore, PushSubscription,
)
from app.models.match import Ball, Innings, Match
from app.models.user import User

__all__ = [
    "AICommentary", "Ball", "ChatMessage", "Innings", "Match",
    "InningsSummary", "Prediction", "PredictionScore", "PushSubscription", "User",
]
