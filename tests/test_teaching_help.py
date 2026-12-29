import json
import time
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main, teaching_help
from app.llm import LLMError


class HelpModel:
    def __init__(self):
        self.calls = []
        self.error = None

    def call(self, role, instructions, content, schema):
        self.calls.append((role, instructions, json.loads(content)))
        if self.error:
            raise self.error
        return schema(text="What happens if you double both sides?")


@pytest.fixture
def help_client(monkeypatch):
    session = SimpleNamespace(state="teaching", teaching_deadline=time.time() + 60,
                              topic="Linear equations", subject="maths", level="standard",
                              exam=SimpleNamespace(focus="Solving equations"))
    model = HelpModel()
    monkeypatch.setattr(main, "find", lambda sid: (session, None))
    monkeypatch.setattr(main, "limit", lambda *args: None)
    monkeypatch.setattr(main, "llm", model)
    app = FastAPI()
    app.include_router(teaching_help.router)
    with TestClient(app) as client:
        yield client, session, model


@pytest.mark.parametrize("kind", ["question", "analogy", "explanation"])
def test_help_is_explicit_and_does_not_change_session(help_client, kind):
    client, session, model = help_client
    before = vars(session).copy()
    assert not model.calls
    response = client.post("/api/sessions/test/teaching-help", json={"kind": kind})
    assert response.status_code == 200
    assert response.json()["kind"] == kind
    assert model.calls[0][0] == "study_guide"
    assert model.calls[0][2] == {"topic": "Linear equations", "subject": "maths", "level": "standard",
                                 "focus": "Solving equations", "kind": kind, "draft": ""}
    assert vars(session) == before


def test_optional_draft_and_invalid_requests(help_client):
    client, _, model = help_client
    url = "/api/sessions/test/teaching-help"
    for body in ({"kind": "other"}, {"kind": "question", "draft": "x" * 601},
                 {"kind": "question", "unexpected": True}):
        assert client.post(url, json=body).status_code == 422
    assert not model.calls
    assert client.post(url, json={"kind": "analogy", "draft": "  My example  "}).status_code == 200
    assert model.calls[0][2]["draft"] == "My example"


def test_help_requires_active_lesson_and_reports_provider_error(help_client):
    client, session, model = help_client
    url = "/api/sessions/test/teaching-help"
    session.teaching_deadline = time.time() - 1
    assert client.post(url, json={"kind": "question"}).status_code == 409
    session.teaching_deadline = time.time() + 60
    session.state = "results"
    assert client.post(url, json={"kind": "question"}).status_code == 409
    assert not model.calls
    session.state = "teaching"
    model.error = LLMError("Please try again later.")
    response = client.post(url, json={"kind": "explanation"})
    assert response.status_code == 503
    assert response.json()["detail"] == "Please try again later."
