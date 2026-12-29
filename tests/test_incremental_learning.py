"""Local notes and bounded teaching context stay useful across edits."""
from contextlib import closing
from uuid import uuid4

from fastapi.testclient import TestClient

from app import engine, main, memory, revision
from app.models import Belief, Message, Session


class NoProvider:
    def call(self, *args, **kwargs):
        raise AssertionError("Local notes must not call a model")


def test_notes_accumulate_and_correct_without_provider_calls(monkeypatch):
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", subject="maths",
                     notebook=[Belief(id="b1", text="A denominator counts equal parts.", origin="taught")])
    monkeypatch.setattr(main, "llm", NoProvider())
    params = {"topic": "Fractions", "subject": "maths", "level": "standard"}
    path = f"/api/profiles/{profile}/bot/notes/revision"

    with TestClient(main.app) as client:
        memory.remember(lesson)
        first = client.get(path, params=params).json()["revision"]
        assert first["sections"][0]["points"][0]["belief_ids"] == ["b1"]
        lesson.notebook.append(Belief(id="b2", text="Equal denominators allow addition of numerators.", origin="taught"))
        memory.remember(lesson)
        second = client.get(path, params=params).json()["revision"]
        assert second["sections"][0]["points"][0] == first["sections"][0]["points"][0]
        assert [p["belief_ids"] for s in second["sections"] for p in s["points"]] == [["b1"], ["b2"]]
        lesson.notebook[0].status = "replaced"
        lesson.notebook[1].status = "doubted"
        memory.remember(lesson)
        third = client.get(path, params=params).json()["revision"]
        assert third["sections"] == [{"heading": "Ideas to revisit", "points": [{
            "text": lesson.notebook[1].text, "belief_ids": ["b2"], "uncertain": True}]}]
        memory.remember(lesson)
        assert client.get(path, params=params).json()["revision"] == third
        assert client.post(f"/api/profiles/{profile}/bot/reset", json={}).status_code == 200
        assert client.get(path, params=params).json()["status"] == "empty"


def test_topic_snapshot_does_not_duplicate_drawing_data():
    bot = memory.ensure_bot(str(uuid4()))
    lesson = Session(bot_id=bot["bot_id"], topic="Fractions", subject="maths",
                     messages=[Message(id="m1", role="teacher", text="", has_drawing=True,
                                       drawing_png="data:image/png;base64,abc", drawing_description="Two bars")])
    memory.remember(lesson)
    restored = memory.restore(bot["bot_id"], "Fractions", "maths", "standard")
    assert restored["messages"][0].drawing_png is None
    assert restored["messages"][0].drawing_description == "Two bars"
    with closing(memory.connect()) as db:
        assert "base64" not in db.execute("SELECT snapshot FROM topics").fetchone()[0]


def test_teaching_context_is_bounded_and_prioritises_relevance_and_changes():
    notebook = [Belief(id=f"b{i}", text=f"Unrelated observation number {i}", origin="taught") for i in range(50)]
    notebook[0].text = "Denominators count equal parts."
    selected = engine.teaching_notebook(notebook, "denominators equal parts", {"b1"})
    ids = {b["id"] for b in selected}
    assert len(ids) == 24 and {"b0", "b1"} <= ids
    assert len(engine.notebook_view(notebook)) == 50


def test_notes_jobs_coalesce_and_update_without_a_model():
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Adding fractions", subject="maths",
                     notebook=[Belief(id="b1", text="A denominator names equal parts.", origin="taught")])
    memory.remember(lesson)
    lesson.notebook.append(Belief(id="b2", text="Numerators count selected parts.", origin="taught"))
    memory.remember(lesson)
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM note_jobs").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM revision_drafts").fetchone()[0] == 0
    assert revision.process_pending() == 1
    assert revision.process_pending() == 0
    result = revision.local(profile, revision.Request(topic="Adding fractions", subject="maths", level="standard"))
    assert [point["belief_ids"] for section in result["revision"]["sections"] for point in section["points"]] == [["b1"], ["b2"]]
