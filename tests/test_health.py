from fastapi.testclient import TestClient

from lexis.api import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_ok(monkeypatch):
    monkeypatch.setattr("lexis.api.check_db", lambda: True)
    assert client.get("/ready").status_code == 200


def test_ready_db_down(monkeypatch):
    monkeypatch.setattr("lexis.api.check_db", lambda: False)
    assert client.get("/ready").status_code == 503