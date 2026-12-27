"""Player questions, innings summaries, notifications and Redis."""
import asyncio
import os
import time

import pytest

from app.ai import assistant, gemini, summary
from app.core import ratelimit
from app.core.config import get_settings
from app.database.connection import get_session_factory
from app.services import push
from app.services.scoring import play_ball
from app.simulator.engine import Outcome
from app.websocket import bus

ASK = "/api/matches/demo/ask"
ENDPOINT = "https://fcm.googleapis.com/fcm/send/abc"


def bowl(count, outcome=Outcome(runs_bat=1)):
    for _ in range(count):
        with get_session_factory()() as db:
            play_ball(db, "demo", outcome)


@pytest.mark.parametrize("question,intent", [
    ("How many runs has A. Kumar scored?", "player_batting"),
    ("how many wickets has reddy taken", "player_bowling"),
    ("Who has taken the most wickets?", "top_bowler"),
    ("How many sixes have been hit?", "boundaries"),
    ("How many runs has Virat Kohli scored?", None),
    ("What is the partnership?", None),
    ("How many runs have been scored?", "score"),
    ("How many runs have Madurai Meteors scored?", "score"),
    ("How many wickets have fallen?", "wickets"),
])
def test_questions_are_read_correctly(question, intent):
    assert assistant.intent_of(question) == intent


def test_player_answer_comes_from_stored_balls(client, fan):
    bowl(1, Outcome(runs_bat=6))
    answer = client.post(ASK, json={"question": "How many runs has A. Kumar scored?"}, headers=fan)
    assert "6 runs from 1 balls" in answer.json()["answer"]


def test_finished_innings_gets_three_grounded_highlights(client, monkeypatch):
    bowl(10, Outcome(wicket_type="bowled"))
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    get_settings.cache_clear()
    summary.pacer.last = None
    monkeypatch.setattr(gemini, "generate_json", lambda *a, **k: {"highlights": ["500 runs!"] * 3})
    assert summary.summarise_next()["type"] == "summary"
    assert summary.summarise_next() is None
    item = client.get("/api/matches/demo/summaries").json()["summaries"][0]
    assert item["source"] == "template" and len(item["highlights"]) == 3
    assert "0/10" in item["highlights"][0]


def test_push_subscriptions_need_login_and_a_real_push_service(client, fan, monkeypatch):
    body = {"endpoint": ENDPOINT, "keys": {"p256dh": "k", "auth": "a"}}
    assert client.get("/api/push/key").json() == {"key": None}
    monkeypatch.setenv("VAPID_PUBLIC_KEY", "public")
    monkeypatch.setenv("VAPID_PRIVATE_KEY", "private")
    get_settings.cache_clear()
    assert client.post("/api/push/subscribe", json=body).status_code == 401
    assert client.post("/api/push/subscribe", json=body, headers=fan).status_code == 201
    for bad in ("http://fcm.googleapis.com/x", "https://evil.example/x",
                "https://fcm.googleapis.com.evil.example/x", "https://127.0.0.1/x"):
        assert client.post("/api/push/subscribe", json={**body, "endpoint": bad},
                           headers=fan).status_code == 422
    sent = []
    monkeypatch.setattr(push, "webpush", lambda info, **k: sent.append(info["endpoint"]))
    push.send_to_all("Wicket!", "out")
    assert sent == [ENDPOINT]


@pytest.mark.skipif(not os.environ.get("TEST_REDIS_URL"), reason="TEST_REDIS_URL is not set")
def test_redis_shares_messages_and_limits(app_env, monkeypatch):
    monkeypatch.setenv("REDIS_URL", os.environ["TEST_REDIS_URL"])
    get_settings.cache_clear()
    bus.client.cache_clear()
    bus.client().flushdb()
    received = []
    monkeypatch.setattr(bus, "deliver", received.append)

    async def scenario():
        listener = asyncio.create_task(bus.listen())
        await asyncio.sleep(0.3)
        await asyncio.to_thread(bus.publish, "demo", {"type": "chat"})
        await asyncio.sleep(0.3)
        listener.cancel()

    asyncio.run(scenario())
    assert received == [{"match_id": "demo", "message": {"type": "chat"}}]
    for _ in range(5):
        ratelimit.limit("redis-test", 5, 10)
    with pytest.raises(Exception) as refused:
        ratelimit.limit("redis-test", 5, 10)
    assert refused.value.status_code == 429
    bus.client.cache_clear()
