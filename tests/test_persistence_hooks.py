"""Session changes are saved with stable brain identity and deadline."""
from fastapi.testclient import TestClient

from app import main
from tests.test_engine import FakeLLM


def test_live_lifecycle_saves_each_change(monkeypatch):
    saved = []
    monkeypatch.setattr(main.brains, "save", lambda session, **_: saved.append(session.model_copy(deep=True)))
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    with TestClient(main.app) as client:
        s = client.post("/api/sessions", json={"topic": "Adding fractions"}).json()
        sid = s["id"]
        assert saved[-1].id == sid and saved[-1].brain_id == s["brain_id"]
        client.post(f"/api/sessions/{sid}/begin", json={})
        assert saved[-1].teaching_deadline is not None
        client.post(f"/api/sessions/{sid}/messages", json={"text": "Find a common denominator."})
        assert saved[-1].messages
        main.sessions[sid][0].teaching_deadline = 0
        client.post(f"/api/sessions/{sid}/exam", json={})
        assert saved[-1].state == "results"
    assert len({s.brain_id for s in saved}) == 1
