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


def test_clip_list_validation():
    r = client.post("/api/jobs", json={"url": "x", "clips": [{"start": "0:10", "end": "0:20"}, {"start": "1:00", "end": "0:50"}]})
    assert r.status_code == 400 and "clip 2" in r.json()["detail"]


def test_clip_list_ok(monkeypatch):
    import clipper.web as web

    seen = {}
    monkeypatch.setattr(web, "run_job", lambda url, clips, **kw: seen.update(clips=clips) or {"title": "t", "clips": []})
    r = client.post("/api/jobs", json={"url": "https://youtu.be/x", "clips": [
        {"start": "0:10", "end": "0:20", "name": "A"}, {"start": "1m", "end": "1m30s"}]})
    assert r.status_code == 200
    import time
    for _ in range(50):
        if client.get(f"/api/jobs/{r.json()['id']}").json()["status"] == "listo":
            break
        time.sleep(0.05)
    assert [(c.start, c.end, c.name) for c in seen["clips"]] == [(10, 20, "A"), (60, 90, None)]


def test_pwa_assets():
    assert client.get("/static/manifest.webmanifest").status_code == 200
    assert client.get("/static/icon-192.png").headers["content-type"] == "image/png"
    assert "serviceWorker" in client.get("/").text
    assert client.get("/sw.js").headers["content-type"].startswith("application/javascript")
