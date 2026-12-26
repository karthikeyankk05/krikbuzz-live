from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app.core.security import hash_password, verify_password
from app.database.connection import get_session_factory
from app.models import User

BODY = {"email": "New@Example.com", "password": "securepassword", "name": "New Fan"}


def test_password_is_salted_and_hashed():
    first, second = hash_password("securepassword"), hash_password("securepassword")
    assert first != second and "securepassword" not in first
    assert verify_password("securepassword", first) and not verify_password("wrong", first)


def test_signup_login_me_and_no_self_promotion(client):
    signed = client.post("/api/auth/signup", json={**BODY, "role": "admin"}).json()
    assert signed["user"]["role"] == "fan" and signed["user"]["email"] == "new@example.com"
    assert client.post("/api/auth/signup", json=BODY).status_code == 409
    login = client.post("/api/auth/login", json={"email": BODY["email"], "password": BODY["password"]})
    headers = {"Authorization": f"Bearer {login.json()['token']}"}
    assert client.get("/api/auth/me", headers=headers).json()["user"]["name"] == "New Fan"
    with get_session_factory()() as db:
        assert db.scalar(select(User.password_hash).where(User.email == "new@example.com")) != BODY["password"]


def test_bad_credentials_and_weak_input(client, fan):
    assert client.post("/api/auth/login", json={"email": "fan@example.com", "password": "no"}).status_code == 401
    assert client.post("/api/auth/signup", json={**BODY, "password": "short"}).status_code == 422
    assert client.post("/api/auth/signup", json={**BODY, "password": "é" * 40}).status_code == 422


def test_expired_and_forged_tokens_are_rejected(client, fan):
    user_id = client.get("/api/auth/me", headers=fan).json()["user"]["id"]
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    expired = jwt.encode({"sub": user_id, "exp": past}, "test-secret-" * 4, algorithm="HS256")
    forged = jwt.encode({"sub": user_id, "exp": past + timedelta(hours=1)}, "x" * 40, algorithm="HS256")
    for token in (expired, forged, "junk"):
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_simulate_is_admin_only(client, fan, admin):
    url = "/api/matches/demo/simulate"
    assert client.post(url).status_code == 401
    assert client.post(url, headers=fan).status_code == 403
    assert len(client.post(url, headers=admin, json={"count": 3}).json()["balls"]) == 3


def test_login_is_throttled(client):
    codes = [client.post("/api/auth/login", json={"email": "a@b.co", "password": "x"}).status_code
             for _ in range(22)]
    assert codes[-1] == 429


def test_login_is_also_limited_per_account(client):
    body = {"email": "target@example.com", "password": "guess"}
    codes = [client.post("/api/auth/login", json=body).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]
