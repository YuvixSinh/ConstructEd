"""Level and naming behavior at the API and exam boundaries."""
from fastapi.testclient import TestClient

from app import engine, main, views
from app.models import Session
from tests.test_engine import FakeLLM


def test_demo_exposes_requested_identity_and_level():
    with TestClient(main.app) as client:
        response = client.post("/api/sessions", json={
            "mode": "demo", "bot_name": "Nova", "subject": "maths", "level": "foundation"
        })
    assert response.status_code == 202
    data = response.json()
    assert (data["bot_name"], data["subject"], data["level"]) == ("Nova", "maths", "standard")


def test_live_session_keeps_selected_level_and_subject(monkeypatch):
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    monkeypatch.setattr(engine, "prepare", lambda *_: None)
    main.sessions.clear()
    main.hits.clear()
    with TestClient(main.app) as client:
        response = client.post("/api/sessions", json={
            "featured": "forces", "bot_name": "Nova", "subject": "science", "level": "challenge"
        })
    assert response.status_code == 202
    assert (response.json()["bot_name"], response.json()["subject"], response.json()["level"]) == (
        "Nova", "science", "challenge"
    )


def test_defaults_and_invalid_levels():
    with TestClient(main.app) as client:
        response = client.post("/api/sessions", json={"mode": "demo"})
        assert response.json()["bot_name"] == "Pip"
        assert response.json()["level"] == "standard"
        assert client.post("/api/sessions", json={"mode": "demo", "level": "unknown"}).status_code == 422
        assert client.post("/api/sessions", json={"mode": "demo", "bot_name": "x" * 25}).status_code == 422
        assert client.post("/api/sessions", json={"mode": "demo", "bot_name": "   "}).status_code == 422


def test_examiner_receives_level_and_subject():
    class Capture:
        def call(self, role, instructions, content, schema, **kwargs):
            assert role == "examiner"
            assert "challenge" in content and "science" in content
            raise RuntimeError("captured")

    import pytest
    with pytest.raises(RuntimeError, match="captured"):
        engine.write_exam(Capture(), "Forces", level="challenge", subject="science")


def test_nonstandard_featured_levels_use_level_specific_exam(monkeypatch):
    calls = []
    def generated(llm, topic, level, subject):
        calls.append((topic, level, subject))
        return engine.load_featured("forces")
    monkeypatch.setattr(engine, "write_exam", generated)
    monkeypatch.setattr(engine, "sit_exam", lambda *a, **k: None)
    for level in ("foundation", "challenge"):
        s = Session(topic="Forces and motion", featured="forces", level=level, subject="science")
        engine.prepare(None, s)
        assert s.state == "teaching"
    assert calls == [("Forces and motion", "foundation", "science"),
                     ("Forces and motion", "challenge", "science")]
    s = Session(topic="Forces and motion", featured="forces", level="standard", subject="science")
    engine.prepare(None, s)
    assert len(calls) == 2  # GCSE uses the archived featured pack


def test_custom_name_is_used_for_dialogue():
    s = Session(topic="Adding fractions", featured="fractions", bot_name="Nova", state="teaching")
    s.exam, s.notebook = engine.load_featured("fractions")
    fake = FakeLLM()
    engine.teach(fake, s, "hello there")
    chat = next(content for role, content in fake.seen if role == "chat")
    assert "Nova" in chat
    assert views.public(s)["bot_name"] == "Nova"


def test_chat_receives_selected_level_and_subject():
    s = Session(topic="Forces and motion", bot_name="Nova", level="challenge", subject="science", state="teaching")
    s.exam, s.notebook = engine.load_featured("forces")
    fake = FakeLLM()
    engine.teach(fake, s, "hello there")
    chat = next(content for role, content in fake.seen if role == "chat")
    assert "A-level" in chat and "science" in chat


def test_demo_result_feedback_uses_selected_name():
    from app import demo

    s = demo.new_session()
    s.bot_name = "Nova"
    while demo.next_lesson(s) is not None:
        demo.teach(s)
    demo.finish(s)
    feedback = [q["after"]["feedback"] for q in views.results(s)["questions"]]
    assert any("Nova" in text for text in feedback)
    assert all("Pip" not in text for text in feedback)
