"""Revision notes are generated only from a profile's active taught ideas."""
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event

import pytest
from fastapi.testclient import TestClient

from app import main, memory, revision
from app.llm import LLMError
from app.models import Belief, Message, Session


def revision_payload(belief_id="b1"):
    return {
        "sections": [{"heading": "Key ideas", "points": [{"text": "A fraction names equal parts.", "belief_ids": [belief_id]}]}],
        "diagram": {"nodes": [{"id": "n1", "label": "Equal parts", "belief_ids": [belief_id]}], "edges": []},
    }


class RevisionModel:
    def __init__(self):
        self.calls = []
        self.payload = revision_payload()
        self.error = None

    def call(self, role, instructions, content, schema, **kwargs):
        self.calls.append((role, content))
        if self.error:
            raise self.error
        return schema.model_validate(self.payload)


def saved_lesson(profile):
    bot = memory.ensure_bot(profile, "Nova")
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", subject="maths", level="standard",
                     notebook=[Belief(id="b1", text="A fraction names equal parts.", origin="taught"),
                               Belief(id="b2", text="An old idea", origin="taught", status="replaced"),
                               Belief(id="b3", text="A starting idea", origin="starting")])
    memory.remember(lesson)
    return lesson


def post(client, profile, topic="Fractions"):
    return client.post(f"/api/profiles/{profile}/bot/notes/revision", json={
        "topic": topic, "subject": "maths", "level": "standard",
    })


def test_revision_is_cached_until_active_taught_notebook_changes(monkeypatch):
    profile = str(uuid4())
    lesson = saved_lesson(profile)
    model = RevisionModel()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        first = post(client, profile)
        assert first.status_code == 200
        data = first.json()
        assert data["status"] == "ready" and data["cached"] is False
        assert data["revision"]["sections"][0]["points"][0]["text"] == "A fraction names equal parts."
        assert data["revision"]["diagram"] == revision_payload()["diagram"]
        assert len(model.calls) == 1 and model.calls[0][0] == "revision"
        assert "An old idea" not in model.calls[0][1] and "A starting idea" not in model.calls[0][1]
        assert post(client, profile, "adding fractions").json()["cached"] is True
        assert len(model.calls) == 1
        lesson.messages.append(Message(id="m1", role="teacher", text="Hello"))
        memory.remember(lesson)
        assert post(client, profile).json()["cached"] is True
        assert len(model.calls) == 1
        lesson.notebook[0].text = "A fraction names equal parts. The denominator counts them."
        memory.remember(lesson)
        updated = post(client, profile).json()
        assert updated["status"] == "ready" and updated["cached"] is True
        assert updated["revision"]["sections"][0]["points"][0]["text"] == lesson.notebook[0].text
        assert updated["revision"]["diagram"] is None
        assert len(model.calls) == 1


def test_unchanged_note_sources_do_not_rewrite_drafts():
    profile = str(uuid4())
    lesson = saved_lesson(profile)
    revision.process_pending(lesson.bot_id, memory.topic_key("Fractions", "maths", "standard")[0])
    with closing(memory.connect()) as db, db:
        db.executescript("""
            CREATE TABLE draft_writes (n INTEGER);
            CREATE TRIGGER count_draft_writes AFTER INSERT ON revision_drafts
            BEGIN INSERT INTO draft_writes VALUES (1); END;
        """)
    lesson.messages.append(Message(id="m1", role="teacher", text="Thank you"))
    memory.remember(lesson)
    revision.process_pending(lesson.bot_id, memory.topic_key("Fractions", "maths", "standard")[0])
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM draft_writes").fetchone()[0] == 0
    lesson.notebook[0].text += " Another detail."
    memory.remember(lesson)
    revision.process_pending(lesson.bot_id, memory.topic_key("Fractions", "maths", "standard")[0])
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM draft_writes").fetchone()[0] == 1


def test_empty_topic_never_calls_provider_or_reuses_another_profiles_revision(monkeypatch):
    profile, other = str(uuid4()), str(uuid4())
    saved_lesson(profile)
    model = RevisionModel()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        assert post(client, profile).status_code == 200
        for who, topic in [(other, "Fractions"), (profile, "Differentiation")]:
            response = post(client, who, topic)
            assert response.status_code == 200
            assert response.json()["status"] == "empty" and response.json()["revision"] is None
        assert len(model.calls) == 1


def test_invalid_references_and_provider_errors_do_not_cache(monkeypatch):
    profile = str(uuid4())
    saved_lesson(profile)
    model = RevisionModel()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        model.payload = revision_payload("b99")
        assert post(client, profile).status_code == 502
        model.error = LLMError("Temporary provider failure")
        assert post(client, profile).status_code == 503
        model.error = None
        model.payload = revision_payload()
        response = post(client, profile)
        assert response.status_code == 200 and response.json()["cached"] is False
        assert len(model.calls) == 3


def test_doubted_ideas_are_qualified_and_diagrams_use_only_active_ideas(monkeypatch):
    profile = str(uuid4())
    lesson = saved_lesson(profile)
    lesson.notebook.append(Belief(id="b4", text="A larger denominator may mean a larger fraction.",
                                  origin="taught", status="doubted", source_message_id="m4"))
    lesson.messages.append(Message(id="m4", role="teacher", text="", has_drawing=True,
                                   drawing_description="Two circles divided into unequal numbers of parts."))
    memory.remember(lesson)
    model = RevisionModel()
    model.payload["sections"][0]["points"][0]["belief_ids"] = ["b4"]
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        response = post(client, profile)
        assert response.status_code == 200
        assert response.json()["revision"]["sections"][0]["points"][0]["uncertain"] is True
        assert "Two circles divided into unequal numbers of parts." in model.calls[0][1]
        lesson.notebook[0].text += " Updated."
        memory.remember(lesson)
        model.payload["diagram"]["nodes"][0]["belief_ids"] = ["b4"]
        assert post(client, profile).status_code == 200
        assert len(model.calls) == 1
        with pytest.raises(revision.InvalidRevision):
            revision.validate(revision.Output.model_validate(model.payload),
                              revision.sources({"notebook": lesson.notebook, "messages": lesson.messages}))


def test_same_topic_revisions_are_cached_per_profile(monkeypatch):
    first, second = str(uuid4()), str(uuid4())
    saved_lesson(first)
    other_lesson = saved_lesson(second)
    other_lesson.notebook[0].text = "A denominator tells us how many equal parts there are."
    memory.remember(other_lesson)
    model = RevisionModel()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        assert post(client, first).json()["cached"] is False
        assert post(client, second).json()["cached"] is False
        assert post(client, first).json()["cached"] is True
        assert len(model.calls) == 2
        assert "A denominator tells us" not in model.calls[0][1]
        assert "A denominator tells us" in model.calls[1][1]


@pytest.mark.parametrize("target", ["missing", "n1"])
def test_invalid_diagram_edges_are_not_published(monkeypatch, target):
    profile = str(uuid4())
    saved_lesson(profile)
    model = RevisionModel()
    model.payload["diagram"]["edges"] = [{"source": "n1", "target": target, "label": "relates to"}]
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        assert post(client, profile).status_code == 502
        model.payload = revision_payload()
        assert post(client, profile).json()["cached"] is False
        assert len(model.calls) == 2


def test_changed_notebook_during_generation_is_not_cached(monkeypatch):
    profile = str(uuid4())
    lesson = saved_lesson(profile)

    class ChangingModel(RevisionModel):
        def call(self, *args, **kwargs):
            output = super().call(*args, **kwargs)
            if len(self.calls) == 1:
                lesson.notebook[0].text += " The denominator counts them."
                memory.remember(lesson)
            return output

    model = ChangingModel()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        assert post(client, profile).status_code == 409
        response = post(client, profile)
        assert response.status_code == 200 and response.json()["cached"] is False
        assert len(model.calls) == 2


def test_reset_clears_cached_notes_and_rejects_in_flight_generation(monkeypatch):
    profile = str(uuid4())
    lesson = saved_lesson(profile)
    model = RevisionModel()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        lesson.notebook[0].text += " An additional example."
        memory.remember(lesson)
        started, release = Event(), Event()

        class BlockingModel(RevisionModel):
            def call(self, *args, **kwargs):
                output = super().call(*args, **kwargs)
                started.set()
                assert release.wait(5)
                return output

        monkeypatch.setattr(main, "llm", BlockingModel())
        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(post, client, profile)
            try:
                assert started.wait(5)
                assert client.post(f"/api/profiles/{profile}/bot/reset", json={}).status_code == 200
            finally:
                release.set()
            assert pending.result(timeout=5).status_code == 409
        assert post(client, profile).json()["status"] == "empty"
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM revision_notes").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM revision_drafts").fetchone()[0] == 0
