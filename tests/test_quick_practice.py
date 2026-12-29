from uuid import uuid4

from fastapi.testclient import TestClient

from app import engine, main, memory
from app.models import TeachingTurnOut, UpdaterOut
from tests.test_engine import FakeLLM, change


class QuickModel(FakeLLM):
    def call(self, role, instructions, content, schema, **kwargs):
        if role == "teaching_turn":
            self.seen.append((role, content))
            update = self.replies.get("updater") or UpdaterOut(drawing_description=None, changes=[])
            return TeachingTurnOut(**update.model_dump(), reply="Could you give an example?", drawing_needs_confirmation=False)
        return super().call(role, instructions, content, schema, **kwargs)


def test_full_and_quick_teaching_each_use_one_model_call():
    from app.models import Session

    for mode in ("quick", "exam"):
        model = FakeLLM()
        session = Session(topic="Fractions", practice_mode=mode)
        engine.teach(model, session, "A fraction represents equal parts.")
        assert [role for role, _ in model.seen] == ["teaching_turn"]


def test_quick_practice_starts_without_exam_and_saves_self_recall(monkeypatch):
    model = QuickModel()
    model.available = True
    monkeypatch.setattr(main, "llm", model)
    main.sessions.clear()
    main.hits.clear()
    profile = str(uuid4())
    with TestClient(main.app) as client:
        created = client.post("/api/sessions", json={"topic": "Fractions", "subject": "maths",
                                                     "profile_id": profile, "practice_mode": "quick"})
        assert created.status_code == 202
        session = created.json()
        sid = session["id"]
        assert session["state"] == "teaching" and session["before"] is None
        assert model.seen == []
        assert client.post(f"/api/sessions/{sid}/quick-check", json={}).status_code == 409
        assert client.post(f"/api/sessions/{sid}/begin", json={}).status_code == 200
        assert client.post(f"/api/sessions/{sid}/quick-check", json={}).status_code == 409
        model.replies["updater"] = UpdaterOut(drawing_description=None,
                                               changes=[change("add", text="Fractions describe equal parts", ev="reason",
                                                               quote="Fractions describe equal parts")])
        taught = client.post(f"/api/sessions/{sid}/messages", json={"text": "Fractions describe equal parts"})
        assert taught.status_code == 200
        assert [role for role, _ in model.seen] == ["teaching_turn"]
        assert client.post(f"/api/sessions/{sid}/exam", json={}).status_code == 409
        calls = len(model.seen)
        assert client.post(f"/api/sessions/{sid}/quick-check", json={}).json()["state"] == "reflecting"
        assert client.get(f"/api/sessions/{sid}/results").status_code == 409
        saved = client.post(f"/api/sessions/{sid}/quick-reflection", json={"text": "A fraction is equal parts."})
        assert saved.json()["state"] == "results"
        result = client.get(f"/api/sessions/{sid}/results").json()
        assert result["reflection"] == "A fraction is equal parts."
        assert result["ideas"][0]["text"] == "Fractions describe equal parts"
        assert len(model.seen) == calls
        assert client.get("/api/leaderboard").json()["entries"] == []
        assert client.post(f"/api/sessions/{sid}/quick-reflection", json={"text": "again"}).status_code == 409
        assert memory.restore(session["bot_id"], "Fractions", "maths", "standard")


def test_quick_reflection_can_be_skipped_and_is_in_history(monkeypatch):
    model = QuickModel()
    model.available = True
    monkeypatch.setattr(main, "llm", model)
    main.sessions.clear()
    main.hits.clear()
    profile = str(uuid4())
    with TestClient(main.app) as client:
        session = client.post("/api/sessions", json={"topic": "Gravity", "profile_id": profile,
                                                       "practice_mode": "quick"}).json()
        sid = session["id"]
        client.post(f"/api/sessions/{sid}/begin", json={})
        client.post(f"/api/sessions/{sid}/messages", json={"text": "Objects attract each other."})
        client.post(f"/api/sessions/{sid}/quick-check", json={})
        assert client.post(f"/api/sessions/{sid}/quick-reflection", json={}).status_code == 200
        history = client.get(f"/api/brains/{session['brain_id']}?profile_id={profile}").json()
        assert history["results"]["practice_mode"] == "quick"
        assert history["results"]["reflection"] == ""


def test_quick_turn_does_not_repeat_a_rejected_change():
    model = QuickModel(updater=UpdaterOut(drawing_description=None, changes=[
        change("add", text="An unsupported claim", quote="not in the message")]))
    session = main.Session(topic="Fractions", practice_mode="quick", state="teaching")
    reply = engine.teach(model, session, "Hello there")
    assert not session.notebook
    assert session.rejected_changes
    assert reply.text == "Could you explain that idea another way?"
    assert len(model.seen) == 1
