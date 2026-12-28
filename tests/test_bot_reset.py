"""A full memory reset preserves identity and lesson history."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory
from app.models import UpdaterOut
from tests.test_engine import FakeLLM, change


def test_reset_clears_all_topic_memory_and_retires_active_lessons(monkeypatch):
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    profile, other_profile = str(uuid4()), str(uuid4())
    with TestClient(main.app) as client:
        def teach(profile_id, topic, subject, name, text):
            assert client.post(f"/api/profiles/{profile_id}/bot", json={"bot_name": name}).status_code == 200
            created = client.post("/api/sessions", json={
                "profile_id": profile_id, "topic": topic, "subject": subject,
            })
            assert created.status_code == 202
            session = created.json()
            sid = session["id"]
            assert client.post(f"/api/sessions/{sid}/begin", json={}).status_code == 200
            fake.replies["updater"] = UpdaterOut(drawing_description=None, changes=[
                change("add", text=text, ev="reason", quote=text.rstrip("."))
            ])
            assert client.post(f"/api/sessions/{sid}/messages", json={"text": text}).status_code == 200
            return session

        first = teach(profile, "Adding fractions", "maths", "Nova", "Denominators name equal parts.")
        assert client.post(f"/api/sessions/{first['id']}/exam", json={}).status_code == 202
        active = teach(profile, "Photosynthesis", "biology", "Nova", "Plants use light energy.")
        other = teach(other_profile, "Adding fractions", "maths", "Orbit", "Fractions have a numerator.")
        bot_url = f"/api/profiles/{profile}/bot"
        before = client.get(bot_url).json()
        assert len(before["topics"]) == 2 and before["graph"]["nodes"]
        assert client.get("/api/leaderboard").json()["entries"][0]["bot_id"] == first["bot_id"]

        reset = client.post(bot_url + "/reset", json={})
        assert reset.status_code == 200
        after = client.get(bot_url).json()
        assert (after["bot_id"], after["bot_name"]) == (first["bot_id"], "Nova")
        assert after["topics"] == [] and after["graph"] == {"nodes": [], "edges": []}
        assert memory.restore(first["bot_id"], "Adding fractions", "maths", "standard") is None
        assert memory.restore(first["bot_id"], "Photosynthesis", "biology", "standard") is None
        assert client.post(f"/api/sessions/{active['id']}/messages", json={"text": "Another idea"}).status_code == 404
        assert client.get("/api/leaderboard").json()["entries"] == []

        old = client.get(f"/api/brains/{first['brain_id']}", params={"profile_id": profile})
        assert old.status_code == 200 and old.json()["notebook"] and old.json()["results"] is not None
        assert client.get(f"/api/profiles/{other_profile}/bot").json()["graph"]["nodes"]
        assert memory.restore(other["bot_id"], "Adding fractions", "maths", "standard") is not None

        fresh = client.post("/api/sessions", json={
            "profile_id": profile, "topic": "Adding fractions", "subject": "maths",
        }).json()
        assert fresh["bot_id"] == first["bot_id"] and fresh["bot_name"] == "Nova"
        assert fresh["brain"] == [] and fresh["messages"] == []
