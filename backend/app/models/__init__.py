"""Importing this package registers every table on Base.metadata."""
from app.models.engagement import AICommentary, ChatMessage, Prediction, PredictionScore
from app.models.match import Ball, Innings, Match
from app.models.user import User

__all__ = [
    "AICommentary", "Ball", "ChatMessage", "Innings", "Match",
    "Prediction", "PredictionScore", "User",
]
