"""Completed lessons populate real local history and leaderboard entries."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main
from app.models import TakerOut, UpdaterOut
from tests.test_engine import FakeLLM, QS, change, taken


def test_history_and_leaderboard_follow_real_completed_session(monkeypatch):
    fake = FakeLLM(
        updater=UpdaterOut(drawing_description=None, changes=[
            change("add", text="A denominator names equal parts.", ev="reason",
                   quote="A denominator names equal parts")
        ]),
        taker=TakerOut(answers=[taken(q, cites=("b1",)) for q in QS]),
    )
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    profile = str(uuid4())
    with TestClient(main.app) as client:
        assert client.post(f"/api/profiles/{profile}/bot", json={"bot_name": "Nova"}).status_code == 200
        created = client.post("/api/sessions", json={
            "topic": "Adding fractions", "profile_id": profile,
        })
        assert created.status_code == 202
        session = created.json()
        sid, brain = session["id"], session["brain_id"]
        assert client.get("/api/leaderboard").json()["entries"] == []
        assert client.post(f"/api/sessions/{sid}/begin", json={}).status_code == 200
        assert client.post(f"/api/sessions/{sid}/messages", json={
            "text": "A denominator names equal parts."
        }).status_code == 200
        history = client.get(f"/api/profiles/{profile}/history").json()["brains"]
        assert len(history) == 1 and history[0]["brain_id"] == brain and history[0]["score"] is None
        detail = client.get(f"/api/brains/{brain}", params={"profile_id": profile}).json()
        assert detail["notebook"][0]["text"] == "A denominator names equal parts."
        assert client.post(f"/api/sessions/{sid}/exam", json={}).status_code == 202
        entries = client.get("/api/leaderboard").json()["entries"]
        assert len(entries) == 1 and entries[0]["bot_name"] == "Nova"
        assert entries[0]["score"] == entries[0]["total"] == len(QS)
        history = client.get(f"/api/profiles/{profile}/history").json()["brains"]
        assert history[0]["state"] == "results" and history[0]["score"] == len(QS)
        assert client.post(f"/api/brains/{brain}/close", params={"profile_id": profile}, json={}).status_code == 200
        assert client.get(f"/api/profiles/{profile}/history").json()["brains"][0]["state"] == "closed"
