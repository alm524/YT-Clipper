from fastapi.testclient import TestClient

from clipper.web import app

client = TestClient(app)


def test_index():
    r = client.get("/")
    assert r.status_code == 200 and "Clipeador" in r.text


def test_bad_clips():
    r = client.post("/api/jobs", json={"url": "x", "clips": "2:00-1:00"})
    assert r.status_code == 400


def test_password(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "secreto")
    assert client.get("/").status_code == 401
    assert client.get("/", auth=("yo", "secreto")).status_code == 200
