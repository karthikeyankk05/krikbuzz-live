import pytest

from app.ai import assistant, commentary, gemini
from app.database.connection import get_session_factory
from app.models import AICommentary
from app.services.predictions import bucket_for, points_for
from app.services.scoring import play_ball
from app.simulator.engine import Outcome

PREDICT = "/api/matches/demo/predictions"
CHAT = "/api/matches/demo/chat"
ASK = "/api/matches/demo/ask"


def bowl(count, outcome=Outcome(runs_bat=1)):
    for _ in range(count):
        with get_session_factory()() as db:
            play_ball(db, "demo", outcome)


def test_scoring_table():
    assert [bucket_for(n) for n in (0, 5, 6, 10, 11)] == ["0-5", "0-5", "6-10", "6-10", "11+"]
    assert [points_for("0-5", a) for a in ("0-5", "6-10", "11+")] == [10, 3, 0]


def test_prediction_duplicate_lock_and_score(client, fan):
    body = {"innings": 1, "over": 1, "bucket": "6-10"}
    assert client.post(PREDICT, json=body).status_code == 401
    assert client.post(PREDICT, json=body, headers=fan).status_code == 201
    assert client.post(PREDICT, json=body, headers=fan).status_code == 409
    bowl(1)
    assert client.post(PREDICT, json={**body, "bucket": "11+"}, headers=fan).status_code == 409
    assert client.post(PREDICT, json={**body, "over": 2}, headers=fan).status_code == 201
    bowl(5)  # over 1 ends with 6 runs
    top = client.get("/api/matches/demo/leaderboard").json()["leaderboard"][0]
    assert (top["points"], top["exact"], top["predictions"], top["rank"]) == (10, 1, 2, 1)
    history = client.get(PREDICT + "/me", headers=fan).json()["predictions"]
    assert {h["status"] for h in history} == {"scored", "open"}


def test_ties_share_a_rank(client, fan):
    other = client.post("/api/auth/signup", json={
        "email": "b@example.com", "password": "securepassword", "name": "B"}).json()["token"]
    for headers in (fan, {"Authorization": f"Bearer {other}"}):
        client.post(PREDICT, json={"innings": 1, "over": 1, "bucket": "0-5"}, headers=headers)
    bowl(6)
    table = client.get("/api/matches/demo/leaderboard").json()["leaderboard"]
    assert [(r["rank"], r["points"]) for r in table] == [(1, 3), (1, 3)]


def test_chat_fails_closed_without_moderation(client, fan):
    assert client.post(CHAT, json={"text": "hi"}, headers=fan).status_code == 503
    assert client.get(CHAT).json()["messages"] == []


@pytest.mark.parametrize("reply,status", [
    ({"allowed": True}, 201), ({"allowed": False, "category": "abuse"}, 422),
    ({"allowed": "yes"}, 503), ("sure", 503),
])
def test_moderation_needs_a_structured_decision(client, fan, monkeypatch, reply, status):
    monkeypatch.setattr(gemini, "generate_json", lambda *a, **k: reply)
    assert client.post(CHAT, json={"text": "Great shot!"}, headers=fan).status_code == status


def test_chat_limit_and_size(client, fan, monkeypatch):
    monkeypatch.setattr(gemini, "generate_json", lambda *a, **k: {"allowed": True})
    assert client.post(CHAT, json={"text": "x" * 281}, headers=fan).status_code == 422
    codes = [client.post(CHAT, json={"text": f"m{i}"}, headers=fan).status_code for i in range(6)]
    assert codes == [201] * 5 + [429]
    assert len(client.get(CHAT).json()["messages"]) == 5


def test_chat_is_delivered_live(client, fan, monkeypatch):
    monkeypatch.setattr(gemini, "generate_json", lambda *a, **k: {"allowed": True})
    with client.websocket_connect("/ws?matchId=demo") as socket:
        client.post(CHAT, json={"text": "Great shot!"}, headers=fan)
        assert socket.receive_json()["message"]["text"] == "Great shot!"


def test_ask_answers_from_database_and_rejects_invented_numbers(client, fan, monkeypatch):
    bowl(3, Outcome(runs_bat=4))

    def ask(question):
        return client.post(ASK, json={"question": question}, headers=fan).json()["answer"]

    assert "12/0 after 0.3" in ask("How many runs have been scored?")
    assert ask("What is his career average?") == assistant.UNAVAILABLE
    assert ask("Who won the toss?") == assistant.UNAVAILABLE
    monkeypatch.setattr(gemini, "generate_json", lambda *a, **k: {"answer": "They have 250 runs."})
    assert "250" not in ask("What is the score?")


def test_commentary_uses_template_without_a_key_and_rejects_invention(client, monkeypatch):
    bowl(1, Outcome(runs_bat=4))
    assert commentary.process_batch()[0]["source"] == "template"
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    commentary.get_settings.cache_clear()
    bowl(6)
    monkeypatch.setattr(gemini, "generate_json", lambda i, d, **k: [
        {"seq": x["seq"], "text": "His 99th fifty!"} for x in d["deliveries"]])
    assert {m["source"] for m in commentary.process_batch()} == {"template"}


def test_commentary_retries_transient_errors(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    commentary.get_settings.cache_clear()
    bowl(6)

    def limited(*a, **k):
        raise gemini.AIError("429")

    monkeypatch.setattr(gemini, "generate_json", limited)
    assert commentary.process_batch() == []
    with get_session_factory()() as db:
        assert {(r.status, r.attempts) for r in db.query(AICommentary)} == {("pending", 1)}
