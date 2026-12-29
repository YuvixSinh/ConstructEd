"""Level and naming behavior at the API and exam boundaries."""
import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

from app import engine, main, views
from app.models import MarkedAnswer, MarkerOut, Session
from tests.fixture_exams import load_exam, scored_exam
from tests.test_engine import FakeLLM, QS


def test_live_session_keeps_selected_identity_level_and_subject(monkeypatch):
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    with TestClient(main.app) as client:
        profile = str(uuid4())
        assert client.post(f"/api/profiles/{profile}/bot", json={"bot_name": "Nova"}).status_code == 200
        response = client.post("/api/sessions", json={
            "profile_id": profile, "topic": "Forces and motion", "subject": "physics", "level": "challenge"
        })
    assert response.status_code == 202
    assert (response.json()["bot_name"], response.json()["subject"], response.json()["level"]) == (
        "Nova", "physics", "challenge"
    )


def test_defaults_and_invalid_levels(monkeypatch):
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    with TestClient(main.app) as client:
        response = client.post("/api/sessions", json={"topic": "Fractions"})
        assert response.json()["bot_name"] == "Pip"
        assert response.json()["level"] == "standard"
        assert client.post("/api/sessions", json={"topic": "Fractions", "level": "unknown"}).status_code == 422
        profile = str(uuid4())
        assert client.post(f"/api/profiles/{profile}/bot", json={"bot_name": "x" * 25}).status_code == 422
        assert client.post(f"/api/profiles/{profile}/bot", json={"bot_name": "   "}).status_code == 422


def test_session_cannot_change_global_bot_name(monkeypatch):
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    profile = str(uuid4())
    with TestClient(main.app) as client:
        assert client.post(f"/api/profiles/{profile}/bot", json={"bot_name": "Nova"}).status_code == 200
        rejected = client.post("/api/sessions", json={
            "profile_id": profile, "topic": "Fractions", "bot_name": "Other",
        })
        assert rejected.status_code == 422
        assert client.get(f"/api/profiles/{profile}/bot").json()["bot_name"] == "Nova"
        created = client.post("/api/sessions", json={"profile_id": profile, "topic": "Fractions"})
        assert created.status_code == 202 and created.json()["bot_name"] == "Nova"


def test_examiner_receives_level_and_subject():
    class Capture:
        def call(self, role, instructions, content, schema, **kwargs):
            assert role == "examiner"
            assert "challenge" in content and "science" in content
            raise RuntimeError("captured")

    with pytest.raises(RuntimeError, match="captured"):
        engine.write_exam(Capture(), "Forces", level="challenge", subject="science")


def test_every_level_generates_its_own_exam(monkeypatch):
    calls = []

    def generated(llm, topic, level, subject):
        calls.append((topic, level, subject))
        return load_exam("forces")

    monkeypatch.setattr(engine, "write_exam", generated)
    monkeypatch.setattr(engine, "sit_exam", lambda *a, **k: None)
    for level in ("foundation", "standard", "challenge"):
        s = Session(topic="Forces and motion", level=level, subject="physics")
        engine.prepare(None, s)
        assert s.state == "teaching"
    assert calls == [("Forces and motion", level, "physics") for level in ("foundation", "standard", "challenge")]


def test_custom_name_and_level_are_used_for_dialogue():
    s = Session(topic="Forces and motion", bot_name="Nova", level="challenge", subject="physics", state="teaching")
    s.exam, s.notebook = load_exam("forces")
    fake = FakeLLM()
    engine.teach(fake, s, "hello there")
    chat = next(content for role, content in fake.seen if role == "teaching_turn")
    assert "Nova" in chat and "A-level" in chat and "physics" in chat
    assert views.public(s)["bot_name"] == "Nova"


def test_result_feedback_uses_selected_name():
    s = Session(topic="Adding fractions", bot_name="Nova", state="teaching")
    s.exam, s.notebook = load_exam("fractions")
    s.exam = scored_exam("Adding fractions")
    marker = MarkerOut(marks=[MarkedAnswer(question_id=q, supported=True, correct=True, feedback="Pip understood.", earned_points=list(range(5)))
                              for q in QS], corrections=[])
    fake = FakeLLM(marker=marker)
    engine.prepare(fake, s)
    engine.finish(fake, s)
    feedback = [q["after"]["feedback"] for q in views.results(s)["questions"]]
    assert any("Nova" in text for text in feedback)
    assert all("Pip" not in text for text in feedback)
