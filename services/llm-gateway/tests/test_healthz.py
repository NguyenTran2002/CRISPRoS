from fastapi.testclient import TestClient

from app import app


def test_healthz_returns_ok() -> None:
    with TestClient(app) as client:
        resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
