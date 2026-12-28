"""Free tests of the web routes, using the fake model."""
import json

import pytest
from fastapi.testclient import TestClient

from app import main
from tests.test_engine import FakeLLM, change
from app.models import UpdaterOut

@pytest.fixture
def client(monkeypatch):
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    c = TestClient(main.app)
    c.fake = fake
    return c


def start(c, **body):
    r = c.post("/api/sessions", json={"topic": "Adding fractions", **body})
    assert r.status_code == 202, r.text
    sid = r.json()["id"]
    assert c.post(f"/api/sessions/{sid}/begin", json={}).status_code == 200
    return sid


def test_full_live_flow_and_nothing_leaks_early(client):
    sid = start(client)
    exam = main.sessions[sid][0].exam
    client.fake.replies["updater"] = UpdaterOut(drawing_description=None, changes=[change("add", text="New idea", ev="reason")])
    seen = client.get(f"/api/sessions/{sid}").text + client.post(f"/api/sessions/{sid}/messages", json={"text": "hello there"}).text
    assert "add the bottom numbers together" not in seen and "misconception" not in seen
    assert not any(q.text in seen for q in exam.questions)
    assert client.get(f"/api/sessions/{sid}/results").status_code == 409
    s = client.get(f"/api/sessions/{sid}").json()
    assert s["covers"] == exam.covers and s["brain"] == [{"id": "b1", "kind": "idea"}]
    client.post(f"/api/sessions/{sid}/exam", json={})
    r = client.get(f"/api/sessions/{sid}/results").json()
    assert r["misconception"] is None
    assert r["lessons"][0]["changes"] == [{"op": "add", "before": None, "after": "New idea", "from_drawing": False}]


def test_live_requires_the_model(client):
    client.fake.available = False
    assert client.post("/api/sessions", json={"topic": "Fractions"}).status_code == 503
    assert client.fake.seen == []


@pytest.mark.parametrize("body,code", [
    ({"text": ""}, 400), ({"text": "x" * 601}, 422), ({"drawing_png": "data:image/png;base64,aGVsbG8="}, 400),
    ({"drawing_png": "https://example.com/x.png"}, 400), ({"text": "x", "drawing_png": "y" * 800_000}, 413)])
def test_bad_messages_get_friendly_errors(client, body, code):
    r = client.post(f"/api/sessions/{start(client)}/messages", json=body)
    assert r.status_code == code and isinstance(r.json()["detail"], str)


def test_topic_limits_and_expired_session(client):
    assert client.post("/api/sessions", json={"topic": "x" * 81}).status_code == 422
    assert client.post("/api/sessions", json={"topic": " "}).status_code == 400
    assert client.post("/api/sessions", json={"topic": "ab"}).status_code == 400
    assert "expired" in client.get("/api/sessions/nope").json()["detail"]


def test_session_and_turn_limits(client):
    ids = [start(client) for _ in range(main.SESSIONS_PER_HOUR)]
    assert client.post("/api/sessions", json={"topic": "Forces"}).status_code == 429
    for _ in range(12):
        assert client.post(f"/api/sessions/{ids[0]}/messages", json={"text": "hi"}).status_code == 200
    assert client.post(f"/api/sessions/{ids[0]}/messages", json={"text": "hi"}).status_code == 409


def test_failed_exam_can_be_retried(client):
    sid = start(client)
    client.fake.replies["updater"] = UpdaterOut(drawing_description=None, changes=[change("add", text="New idea", ev="reason")])
    assert client.post(f"/api/sessions/{sid}/messages", json={"text": "hello there"}).status_code == 200
    good, client.fake.call = client.fake.call, lambda *a, **k: (_ for _ in ()).throw(main.LLMError("Too slow."))
    client.post(f"/api/sessions/{sid}/exam", json={})
    s = client.get(f"/api/sessions/{sid}").json()
    assert (s["state"], s["error"]) == ("error", "Too slow.")
    client.fake.call = good
    client.post(f"/api/sessions/{sid}/exam", json={})
    assert client.get(f"/api/sessions/{sid}").json()["state"] == "results"
