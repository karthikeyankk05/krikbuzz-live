from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import gemini, moderation
from app.core.ratelimit import limit
from app.models import ChatMessage, User


def serialize(message: ChatMessage, name: str) -> dict:
    return {"id": str(message.id), "user_id": str(message.user_id), "name": name,
            "text": message.text, "created_at": message.created_at.isoformat()}


def post(db: Session, match_id: str, user: User, text: str) -> dict:
    # Counted before moderation, so blocked spam also uses up the allowance.
    limit(f"chat:{user.id}", 5, 10)
    user_id, name = user.id, user.name
    db.rollback()  # release the connection while the AI decides
    try:
        allowed = moderation.is_allowed(text)
    except gemini.AIError:
        raise HTTPException(503, "Moderation is unavailable, so the message was not sent")
    if not allowed:
        raise HTTPException(422, "Message blocked by moderation")
    message = ChatMessage(match_id=match_id, user_id=user_id, text=text)
    db.add(message)
    db.commit()
    db.refresh(message)
    return serialize(message, name)


def history(db: Session, match_id: str) -> list[dict]:
    rows = db.execute(
        select(ChatMessage, User.name).join(User, User.id == ChatMessage.user_id)
        .where(ChatMessage.match_id == match_id)
        .order_by(ChatMessage.created_at.desc()).limit(50)
    ).all()
    return [serialize(m, n) for m, n in reversed(rows)]
