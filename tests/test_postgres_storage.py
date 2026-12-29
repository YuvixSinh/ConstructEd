"""Optional integration tests against a disposable PostgreSQL database."""
import os
import uuid
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from app import brains, main, memory, revision, storage
from app.models import Belief, Message, Session
from tests.fixture_exams import scored_exam, scored_sitting
from tests.test_revision_notes import RevisionModel


@pytest.fixture(scope="module")
def postgres_url():
    dsn = os.getenv("TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip("Set TEST_POSTGRES_DSN to run PostgreSQL integration tests")
    psycopg = pytest.importorskip("psycopg")
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    # Create and remove only this test's unique, disposable database.
    name = "constructed_test_" + uuid.uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        test_dsn = make_conninfo(dsn, dbname=name)
        try:
            yield test_dsn
        finally:
            storage.close_pools(test_dsn)
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


@pytest.fixture
def postgres(monkeypatch, postgres_url):
    monkeypatch.setenv("LEARNER_DATABASE_URL", postgres_url)
    return postgres_url


def test_postgres_topic_history_and_notes_round_trip(postgres):
    profile = str(uuid.uuid4())
    bot = memory.ensure_bot(profile, "Ada")
    text = 'A "quoted" idea uses \\ and café — Δ.'
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], bot_name=bot["bot_name"],
                     topic="Fractions", subject="maths",
                     notebook=[Belief(id="b1", text=text, origin="taught", source_message_id="m1")],
                     messages=[Message(id="m1", role="teacher", text=text, has_drawing=True,
                                       drawing_png="data:image/png;base64,YQ==",
                                       drawing_description='A "bar" with \\ marks.')])
    memory.remember(lesson)
    brains.save(lesson)
    restored = memory.restore(bot["bot_id"], "Fractions", "maths", "standard")
    assert restored["notebook"][0].text == text
    assert restored["messages"][0].drawing_description == 'A "bar" with \\ marks.'
    assert restored["messages"][0].drawing_png is None
    assert brains.load(lesson.brain_id, profile).messages[0].drawing_png == lesson.messages[0].drawing_png
    assert memory.recall(bot["bot_id"], "Fractions", "maths", "standard")[0]["text"] == text

    revision.process_pending(bot["bot_id"], memory.topic_key("Fractions", "maths", "standard")[0])
    with TestClient(main.app) as client:
        path = f"/api/profiles/{profile}/bot/notes/revision"
        params = {"topic": "Fractions", "subject": "maths", "level": "standard"}
        assert client.get(path, params=params).json()["revision"]["sections"][0]["points"][0]["text"] == text
        lesson.notebook.append(Belief(id="b2", text="Another idea.", origin="taught"))
        memory.remember(lesson)
        notes = client.get(path, params=params).json()["revision"]
        assert [p["text"] for section in notes["sections"] for p in section["points"]] == [text, "Another idea."]


def test_postgres_materials_reviews_and_rollback(postgres):
    profile = str(uuid.uuid4())
    bot = memory.ensure_bot(profile)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", subject="maths",
                     notebook=[Belief(id="b1", text="A fraction is a part.", origin="taught")])
    memory.remember(lesson)
    key = memory.topic_key("Fractions", "maths", "standard")[0]
    with pytest.raises(ValueError):
        with closing(memory.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("UPDATE bots SET bot_name=? WHERE bot_id=?", ("Changed", bot["bot_id"]))
            raise ValueError("rollback")
    assert memory.ensure_bot(profile)["bot_name"] == "Pip"
    with TestClient(main.app) as client:
        base = f"/api/profiles/{profile}/bot"
        material = {"topic": "Fractions", "subject": "maths", "level": "standard",
                    "title": "Study sheet", "text": "Fractions have numerators and denominators."}
        created = client.post(base + "/materials", json=material)
        assert created.status_code == 201, created.text
        ident = created.json()["id"]
        assert client.get(base + "/materials/" + ident).json()["text"] == material["text"]
        assert client.put(base + "/materials/" + ident, json={**material, "version": 1}).json()["version"] == 2
        assert client.put(base + "/materials/" + ident, json={**material, "version": 1}).status_code == 409
        assert client.delete(base + "/materials/" + ident).status_code == 200
        queue = client.get(base + "/reviews").json()
        item = next(i for i in queue["items"] if i["topic_key"] == key)
        rating = {"topic_key": key, "version": item["version"], "rating": "good", "recall_text": "Parts"}
        assert client.post(base + "/reviews/rate", json=rating).status_code == 200
        assert client.post(base + "/reviews/rate", json=rating).status_code == 409


def test_postgres_sql_translation_preserves_conflicts_and_types():
    assert "DOUBLE PRECISION" in storage._postgres_sql("CREATE TABLE x (updated_at REAL)")
    assert "BYTEA" in storage._postgres_sql("CREATE TABLE x (snapshot TEXT)")
    assert storage._postgres_sql("INSERT OR IGNORE INTO terms VALUES (?, ?, ?)").endswith("ON CONFLICT DO NOTHING")
    replacement = storage._postgres_sql("INSERT OR REPLACE INTO revision_drafts VALUES (?, ?, ?, ?)")
    assert "ON CONFLICT (bot_id, topic_key) DO UPDATE" in replacement
    assert replacement.count("%s") == 4


def test_postgres_scores_history_and_read_transaction_cleanup(postgres):
    profile = str(uuid.uuid4())
    bot = memory.ensure_bot(profile)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", subject="maths",
                     state="results", exam=scored_exam("Fractions"), after=scored_sitting(30))
    brains.save(lesson)
    # A caller may close a read snapshot without committing it. The next
    # borrower of that pooled connection must receive an idle connection.
    with closing(brains.connect()) as db:
        db.execute("BEGIN")
        assert db.execute("SELECT COUNT(*) FROM brains WHERE id=?", (lesson.brain_id,)).fetchone()[0] == 1
    lesson = lesson.model_copy(update={"id": str(uuid.uuid4()), "brain_id": uuid.uuid4().hex,
                                       "progression": None, "after": scored_sitting(40)})
    brains.save(lesson)
    assert brains.progression_totals(profile) == {"points": 40, "topics": 1}
    assert brains.load(lesson.brain_id, profile).after.score == 40
    with TestClient(main.app) as client:
        history = client.get(f"/api/profiles/{profile}/history").json()["brains"]
        assert len(history) == 2
        assert client.post(f"/api/profiles/{profile}/bot/reset", json={}).status_code == 200
        assert brains.progression_totals(profile) == {"points": 0, "topics": 0}


def test_postgres_optional_polish_then_incremental_update(postgres):
    profile = str(uuid.uuid4())
    bot = memory.ensure_bot(profile)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", subject="maths",
                     notebook=[Belief(id="b1", text="A fraction names equal parts.", origin="taught")])
    memory.remember(lesson)
    request = revision.Request(topic="Fractions", subject="maths", level="standard")
    model = RevisionModel()
    first = revision.generate(profile, request, model)
    assert not first["cached"] and first["revision"]["diagram"]
    lesson.notebook.append(Belief(id="b2", text="The denominator counts parts.", origin="taught"))
    memory.remember(lesson)
    second = revision.generate(profile, request, model)
    assert second["cached"] and len(model.calls) == 1
    assert second["revision"]["diagram"] == first["revision"]["diagram"]


def test_postgres_revision_plan_and_selected_review(postgres):
    profile = str(uuid.uuid4())
    bot = memory.ensure_bot(profile)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", subject="maths",
                     notebook=[Belief(id="b1", text="A fraction names equal parts.", origin="taught")])
    memory.remember(lesson)
    with TestClient(main.app) as client:
        base = f"/api/profiles/{profile}/bot"
        plan = client.put(base + "/study-plan", json={"exam_date": "2030-01-10", "daily_minutes": 15},
                          params={"today": "2030-01-01"})
        assert plan.status_code == 200, plan.text
        # The saved review was created before the requested date.
        item = plan.json()["days"][0]["items"][0]
        selected = client.get(base + "/reviews/item", params={"topic_key": item["topic_key"]})
        assert selected.status_code == 200 and selected.json()["topic"] == "Fractions"
