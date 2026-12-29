from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import brains, engine, main
from app.models import Session, TeachingTurnOut
from tests.test_api import start
from tests.test_engine import FakeLLM, change

PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aXioAAAAASUVORK5CYII="


def setup_client(monkeypatch):
    fake = FakeLLM()
    fake.available = True
    original = fake.call
    calls = []

    def call(role, instructions, content, schema, image=None):
        if role != "teaching_turn":
            return original(role, instructions, content, schema, image=image)
        calls.append((content, image))
        if image:
            return TeachingTurnOut(drawing_description="The label might be 3 or 8.",
                                   drawing_needs_confirmation=True, drawing_focus=[0.2, 0.2, 0.8, 0.8], reply="I can see it.",
                                   changes=[change("add", text="Unconfirmed idea", quote="3")])
        return TeachingTurnOut(drawing_description=None, reply="Why is it 8?", drawing_needs_confirmation=False,
                               changes=[change("add", text="The label is 8", quote="The label is 8")])

    fake.call = call
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    return TestClient(main.app), calls


def test_unclear_drawing_is_not_saved_as_a_belief_until_confirmed(monkeypatch):
    client, calls = setup_client(monkeypatch)
    sid = start(client)
    url = f"/api/sessions/{sid}/messages"
    pending = client.post(url, json={"drawing_png": PNG, "turn_id": str(uuid4())}).json()
    assert pending["pending_drawing"]["image"] == PNG
    assert pending["pending_drawing"]["focus"] == [0.2, 0.2, 0.8, 0.8]
    assert pending["messages"] == [] and pending["remembered_count"] == 0
    assert client.post(url, json={"text": "another message"}).status_code == 409
    assert client.post(url, json={"drawing_action": "confirm", "drawing_description": " "}).status_code == 400
    payload = {"drawing_action": "confirm", "drawing_description": "The label is 8", "turn_id": str(uuid4())}
    result = client.post(url, json=payload)
    assert result.status_code == 200, result.text
    assert result.json()["pending_drawing"] is None and result.json()["remembered_count"] == 1
    assert client.post(url, json=payload).json()["messages"] == result.json()["messages"]
    assert len(calls) == 2 and calls[1][1] is None and "confirmed_drawing_description" in calls[1][0]
    stored = brains.load(result.json()["brain_id"])
    assert stored.messages[0].drawing_png == PNG
    assert stored.messages[0].drawing_description == "The label is 8"
    assert stored.notebook[0].history[0].from_drawing


def test_cancel_drawing_preserves_notebook_and_does_not_call_model_again(monkeypatch):
    client, calls = setup_client(monkeypatch)
    sid = start(client)
    url = f"/api/sessions/{sid}/messages"
    assert client.post(url, json={"drawing_png": PNG}).json()["pending_drawing"]
    result = client.post(url, json={"drawing_action": "cancel"}).json()
    assert result["pending_drawing"] is None and result["messages"] == []
    assert result["remembered_count"] == 0 and len(calls) == 1


@pytest.mark.parametrize("focus", [None, [], [0, 0, 1], [0.8, 0.2, 0.3, 0.7],
                                   [-1, 0, 1, 1], [0.2, 0.2, 0.21, 0.21]])
def test_unusable_focus_falls_back_to_full_drawing(focus):
    class Model:
        def call(self, *args, **kwargs):
            return TeachingTurnOut(reply="Please clarify", changes=[], drawing_description="Unclear label",
                                   drawing_needs_confirmation=True, drawing_focus=focus)

    session = Session(topic="Fractions")
    engine.teach(Model(), session, "", PNG)
    assert session.pending_drawing.focus is None and not session.notebook
