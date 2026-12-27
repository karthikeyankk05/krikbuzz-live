from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import assistant
from app.core.ratelimit import limit
from app.database.connection import get_db
from app.models import Match, User
from app.routers.deps import current_user, existing_match, require_admin
from app.schemas.api import AskIn, ChatIn, PredictionIn, SimulateIn
from app.services import chat, matches, predictions, push
from app.services.scoring import play_ball
from app.websocket import bus

router = APIRouter(prefix="/api/matches")


@router.get("")
def list_matches(db: Session = Depends(get_db)):
    rows = db.scalars(select(Match).order_by(Match.id))
    return {"matches": [{"id": m.id, "team_a": m.team_a, "team_b": m.team_b, "status": m.status,
                         "game": m.current_game, "last_seq": m.last_seq} for m in rows]}


@router.get("/{id}")
def scorecard(match: Match = Depends(existing_match), db: Session = Depends(get_db)):
    return matches.snapshot(db, match)


@router.get("/{id}/summaries")
def summaries(match: Match = Depends(existing_match), db: Session = Depends(get_db)):
    return {"summaries": matches.summaries(db, match.id)}


@router.get("/{id}/balls")
def balls(since: int = Query(0, ge=0, le=10**18), match: Match = Depends(existing_match),
          db: Session = Depends(get_db)):
    return {"balls": matches.balls_since(db, match.id, since)}


@router.post("/{id}/predictions", status_code=201)
def predict(body: PredictionIn, match: Match = Depends(existing_match),
            user: User = Depends(current_user), db: Session = Depends(get_db)):
    return predictions.submit(db, match.id, user, body.innings, body.over, body.bucket)


@router.get("/{id}/predictions/me")
def my_predictions(match: Match = Depends(existing_match), user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    return {"predictions": predictions.history(db, match, user)}


@router.get("/{id}/leaderboard")
def leaderboard(match: Match = Depends(existing_match), db: Session = Depends(get_db)):
    return {"leaderboard": predictions.leaderboard(db, match.id)}


@router.get("/{id}/chat")
def chat_history(match: Match = Depends(existing_match), db: Session = Depends(get_db)):
    return {"messages": chat.history(db, match.id)}


@router.post("/{id}/chat", status_code=201)
def post_chat(body: ChatIn, match: Match = Depends(existing_match),
              user: User = Depends(current_user), db: Session = Depends(get_db)):
    match_id = match.id
    message = chat.post(db, match_id, user, body.text)
    bus.publish(match_id, {"type": "chat", "message": message})
    return message


@router.post("/{id}/ask")
def ask(body: AskIn, match: Match = Depends(existing_match),
        user: User = Depends(current_user), db: Session = Depends(get_db)):
    limit(f"ask:{user.id}", 5, 60)
    return {"answer": assistant.ask(db, match, body.question)}


@router.post("/{id}/simulate")
def simulate(body: SimulateIn | None = None, match: Match = Depends(existing_match),
             admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    match_id = match.id
    first = None
    for _ in range((body or SimulateIn()).count):
        ball = play_ball(db, match_id)
        first = first or ball.seq
        push.notify_wicket(ball)
    bus.wake()
    return {"balls": matches.balls_since(db, match_id, first - 1)}
