from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

client = TestClient(create_app(Settings(allowed_origins="https://fans.example.com/")))


def test_health_contract():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_allows_only_configured_origin():
    ok = client.get("/api/health", headers={"Origin": "https://fans.example.com"})
    bad = client.get("/api/health", headers={"Origin": "https://evil.example.com"})
    assert ok.headers["access-control-allow-origin"] == "https://fans.example.com"
    assert "access-control-allow-origin" not in bad.headers
