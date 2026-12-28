"""The live app generates exams for every topic and rejects legacy demos."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app import engine
from app.models import Session


def test_prepare_always_generates_when_no_exam_exists(monkeypatch):
    calls = []
    sentinel = object()

    def generate(llm, topic, level, subject):
        calls.append((topic, level, subject))
        raise RuntimeError("generation reached")

    monkeypatch.setattr(engine, "write_exam", generate)
    import pytest
    with pytest.raises(RuntimeError, match="generation reached"):
        engine.prepare(sentinel, Session(topic="Adding fractions", level="standard", subject="maths"))
    assert calls == [("Adding fractions", "standard", "maths")]


def test_legacy_demo_requests_are_rejected():
    from app import main

    with TestClient(main.app) as client:
        response = client.post("/api/sessions", json={"mode": "demo", "topic": "Fractions", "profile_id": str(uuid4())})
    assert response.status_code == 422
