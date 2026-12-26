import random
import threading

from sqlalchemy import select
from starlette.websockets import WebSocketDisconnect

import pytest

from app.database.connection import get_session_factory
from app.models import Ball, Innings
from app.routers import ws as ws_router
from app.services.scoring import play_ball
from app.simulator.engine import Outcome
from app.websocket.hub import hub


def bowl(count=1, outcome=None, seed=1):
    rng = random.Random(seed)
    for _ in range(count):
        with get_session_factory()() as db:
            play_ball(db, "demo", outcome, rng)
    hub.notify()


def receive_balls(socket, count):
    found = []
    while len(found) < count:
        message = socket.receive_json()
        if message["type"] == "ball":
            found.append(message["seq"])
    return found


def test_balls_endpoint_returns_everything_after_since(client):
    bowl(8)
    balls = client.get("/api/matches/demo/balls?since=3").json()["balls"]
    assert [b["seq"] for b in balls] == [4, 5, 6, 7, 8]
    assert client.get("/api/matches/demo/balls?since=-1").status_code == 422
    assert client.get("/api/matches/nope/balls").status_code == 404


def test_parallel_writers_never_duplicate_sequence_numbers(client):
    threads = [threading.Thread(target=bowl, args=(10, None, n)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    with get_session_factory()() as db:
        assert list(db.scalars(select(Ball.seq).order_by(Ball.seq))) == list(range(1, 41))


def test_innings_and_game_transitions_keep_sequence(client):
    bowl(420, seed=7)
    with get_session_factory()() as db:
        rows = db.scalars(select(Innings).order_by(Innings.game_no, Innings.innings_no)).all()
        assert max(r.game_no for r in rows) >= 2
        assert rows[1].target == rows[0].runs + 1
        assert sum(r.status == "live" for r in rows) == 1
        seqs = list(db.scalars(select(Ball.seq).order_by(Ball.seq)))
    assert seqs == list(range(1, 421))
    card = client.get("/api/matches/demo").json()
    assert card["previous_result"] and card["current"]["status"] == "live"


def test_websocket_replays_then_streams_live(client):
    bowl(5)
    with client.websocket_connect("/ws?matchId=demo&since=2") as socket:
        assert receive_balls(socket, 3) == [3, 4, 5]
        bowl(2)
        assert receive_balls(socket, 2) == [6, 7]


def test_balls_arriving_during_replay_are_not_lost_or_repeated(client, monkeypatch):
    bowl(5)
    real_page, injected = ws_router._page, []

    def page_then_bowl(match_id, since):
        result = real_page(match_id, since)
        if not injected:  # commit balls after history was read but before going live
            injected.append(True)
            bowl(3)
        return result

    monkeypatch.setattr(ws_router, "_page", page_then_bowl)
    with client.websocket_connect("/ws?matchId=demo&since=0") as socket:
        assert receive_balls(socket, 8) == list(range(1, 9))
        bowl(1)
        assert receive_balls(socket, 1) == [9]


def test_every_client_gets_every_ball_and_leaves_cleanly(client):
    with client.websocket_connect("/ws?matchId=demo") as a, client.websocket_connect("/ws?matchId=demo") as b:
        bowl(4, Outcome(runs_bat=1))
        assert receive_balls(a, 4) == receive_balls(b, 4) == [1, 2, 3, 4]
    assert not hub.clients


@pytest.mark.parametrize("url", ["/ws?matchId=nope", "/ws?matchId=demo&since=abc"])
def test_invalid_websocket_requests_are_closed(client, url):
    with client.websocket_connect(url) as socket, pytest.raises(WebSocketDisconnect) as closed:
        socket.receive_json()
    assert closed.value.code == 1008
