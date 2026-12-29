"""Combined notes reads include saved teaching turns that are still queued."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app import brains, main, memory, turn_persistence
from app.models import Belief, Session
from tests.test_postgres_storage import postgres, postgres_url


class NoProvider:
    def call(self, *args, **kwargs):
        raise AssertionError("Reading saved notes must not call the model")


def check_pending_overview(monkeypatch):
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Adding fractions", subject="maths",
                     notebook=[Belief(id="b1", text="Denominators name equal parts.", origin="taught")])
    memory.remember(lesson)
    lesson.notebook.append(Belief(id="b2", text="Numerators count selected parts.", origin="taught"))
    brains.save(lesson, queue_memory=True)
    assert turn_persistence.has_pending(profile)
    monkeypatch.setattr(main, "llm", NoProvider())
    # Avoid starting background workers so the queued turn must be applied by the read.
    client = TestClient(main.app)
    path = f"/api/profiles/{profile}/bot/notes/overview"
    params = {"topic": "Adding fractions", "subject": "maths", "level": "standard"}
    response = client.get(path, params=params)
    assert response.status_code == 200
    overview = response.json()
    assert [note["id"] for note in overview["notes"]] == ["b1", "b2"]
    points = [point["belief_ids"] for section in overview["revision"]["revision"]["sections"]
              for point in section["points"]]
    assert points == [["b1"], ["b2"]]
    assert not turn_persistence.has_pending(profile)
    assert client.get(path, params=params).json() == overview


def test_sqlite_notes_overview_replays_pending_turn(monkeypatch):
    check_pending_overview(monkeypatch)


def test_postgres_notes_overview_replays_pending_turn(postgres, monkeypatch):
    check_pending_overview(monkeypatch)
