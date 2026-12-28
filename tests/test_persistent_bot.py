"""One bot retains topic-scoped knowledge across separate lessons."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main
from app.models import TakerOut, UpdaterOut
from tests.test_engine import FakeLLM, QS, change, taken


def test_one_bot_retains_knowledge_only_for_the_matching_topic(monkeypatch):
    fake = FakeLLM(taker=TakerOut(answers=[taken(q, cites=("b1",)) for q in QS]))
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    profile = str(uuid4())
    with TestClient(main.app) as client:
        def start(topic, subject, **extra):
            response = client.post("/api/sessions", json={
                "profile_id": profile, "topic": topic, "subject": subject, "level": "standard", **extra,
            })
            assert response.status_code == 202, response.text
            session = response.json()
            assert client.post(f"/api/sessions/{session['id']}/begin", json={}).status_code == 200
            return session

        def teach(session, sentence):
            fake.replies["updater"] = UpdaterOut(drawing_description=None, changes=[
                change("add", text=sentence, ev="reason", quote=sentence.rstrip("."))
            ])
            response = client.post(f"/api/sessions/{session['id']}/messages", json={"text": sentence})
            assert response.status_code == 200, response.text
            return response.json()

        assert client.post(f"/api/profiles/{profile}/bot", json={"bot_name": "Nova"}).status_code == 200
        first = start("Adding fractions", "maths")
        teach(first, "A denominator names equal parts.")
        assert client.post(f"/api/sessions/{first['id']}/exam", json={}).status_code == 202
        second = start("Adding fractions", "maths")
        assert second["bot_id"] == first["bot_id"]
        assert second["bot_name"] == "Nova" and second["brain_id"] != first["brain_id"]
        assert second["brain"] == [{"id": "b1", "kind": "idea"}]
        assert second["messages"] == []  # the current lesson starts with a fresh chat
        current = teach(second, "A common denominator makes parts equal.")
        assert len(current["brain"]) == 2
        assert client.post(f"/api/sessions/{second['id']}/exam", json={}).status_code == 202
        entries = client.get("/api/leaderboard").json()["entries"]
        assert len(entries) == 1 and entries[0]["bot_name"] == "Nova"
        assert entries[0]["bot_id"] == first["bot_id"]
        third = start("Photosynthesis", "biology")
        assert third["bot_id"] == first["bot_id"] and third["brain"] == []
