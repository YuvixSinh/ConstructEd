"""Profile export and retryable deletion preserve other learners' records."""
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict, deque
from contextlib import closing
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import brains, main, memory, profile_data, revision, turn_persistence
from app.models import Belief, Message, Session
from tests.test_postgres_storage import postgres, postgres_url


def seed(profile, topic="Fractions"):
    bot = memory.ensure_bot(profile)["bot_id"]
    session = Session(profile_id=profile, bot_id=bot, topic=topic, subject="maths",
        notebook=[Belief(id="b1", text="A fraction is part of a whole.", origin="taught")],
        messages=[Message(id="m1", role="teacher", text="A fraction is part of a whole.")])
    memory.remember(session)
    brains.save(session, queue_memory=True, receipt=(str(uuid4()), "hash", 9999999999))
    return bot, session


def populate_extra(profile, bot, key):
    with closing(memory.connect()) as db, db:
        db.execute("INSERT INTO study_materials VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   ("material-" + bot, bot, key, "Worksheet", "Personal course text", 1, 1, 2))
        db.execute("INSERT INTO material_chunks VALUES (?, ?, ?)", ("material-" + bot, 0, "Personal course text"))
        db.execute("INSERT INTO material_terms VALUES (?, ?, ?, ?, ?)", (bot, key, "personal", "material-" + bot, 0))
        db.execute("INSERT INTO learner_checks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   ("material-" + bot, 1, bot, "Worksheet", "Personal course text", "ready", "gen", 1, "{}"))
        db.execute("INSERT INTO learner_check_attempts VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (str(uuid4()), "material-" + bot, 1, 4, 5, 3, "01230"))
        db.execute("INSERT INTO note_annotations VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   ("annotation-" + bot, profile, key, "correction", "Personal correction", 1, 1, 2))
        db.execute("INSERT INTO annotation_topics VALUES (?, ?, ?, ?, ?)", (profile, key, "Fractions", "maths", "standard"))
        db.execute("INSERT INTO study_plan_settings VALUES (?, ?, ?)", (profile, "2030-01-01", 20))
        db.execute("INSERT INTO study_plan_focus VALUES (?, ?)", (profile, "maths"))
        db.execute("INSERT INTO pilot_feedback VALUES (?, ?, ?, ?, ?, ?)", (bot, 4, "yes", "free_only", "none", 2))
        db.execute("INSERT INTO topic_practice_attempts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (str(uuid4()), bot, key, "f" * 64, "01230", 4, 5, 3, 1))
        db.execute("INSERT INTO review_attempts VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (str(uuid4()), bot, key, "good", "My recall", 3, 400))


def check_lifecycle():
    profile, other = str(uuid4()), str(uuid4())
    bot, session = seed(profile)
    other_bot, other_session = seed(other)
    key = memory.topic_key("Fractions", "maths", "standard")[0]
    populate_extra(profile, bot, key)
    populate_extra(other, other_bot, key)
    with TestClient(main.app) as client:
        path = f"/api/profiles/{profile}/data"
        response = client.get(path)
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["format"] == "constructed-profile-v1" and data["profile_id"] == profile
        assert data["lessons"][0]["id"] == session.id
        assert data["memory"]["study_materials"][0]["body"] == "Personal course text"
        assert data["memory"]["note_annotations"][0]["text"] == "Personal correction"
        assert data["memory"]["learner_check_attempts"][0]["score"] == 4
        assert data["memory"]["topic_practice_attempts"][0]["score"] == 4
        assert other not in response.text and other_bot not in response.text
        assert client.post(path + "/delete", json={"confirm": False}).status_code == 422
        assert client.post(path + "/delete", json={"confirm": True}).json() == {"ok": True}
        assert client.post(path + "/delete", json={"confirm": True}).json() == {"ok": True}
        assert client.get(path).status_code == 410
        assert client.get(f"/api/profiles/{profile}/bot").status_code == 410
        assert client.get(f"/api/sessions/{session.id}").status_code in (404, 410)
        assert client.get(f"/api/profiles/{other}/data").status_code == 200
    with closing(memory.connect()) as db:
        assert not db.execute("SELECT 1 FROM bots WHERE profile_id=?", (profile,)).fetchone()
        assert not db.execute("SELECT 1 FROM study_materials WHERE bot_id=?", (bot,)).fetchone()
        assert not db.execute("SELECT 1 FROM material_chunks WHERE material_id=?", ("material-" + bot,)).fetchone()
        assert db.execute("SELECT 1 FROM bots WHERE profile_id=?", (other,)).fetchone()
    with closing(brains.connect()) as db:
        assert not db.execute("SELECT 1 FROM brains WHERE profile_id=?", (profile,)).fetchone()
        assert not db.execute("SELECT 1 FROM teaching_outbox WHERE profile_id=?", (profile,)).fetchone()
        marker = db.execute("SELECT * FROM profile_deletions WHERE profile_key=?", (profile_data._key(profile),)).fetchone()
        assert marker["profile_id"] is None and marker["completed_at"] is not None
        assert db.execute("SELECT COUNT(*) FROM teaching_receipts WHERE session_id=?", (session.id,)).fetchone()[0] == 0
    assert brains.load(other_session.brain_id, other) is not None
    # Any shared snapshot content must remain available to its other owner.
    assert brains.load(other_session.brain_id, other).notebook[0].text == "A fraction is part of a whole."
    turn_persistence.flush(profile)
    revision.process_pending()
    with closing(memory.connect()) as db:
        assert not db.execute("SELECT 1 FROM bots WHERE profile_id=?", (profile,)).fetchone()


def test_profile_lifecycle_sqlite():
    check_lifecycle()


def test_profile_lifecycle_postgres(postgres):
    check_lifecycle()


def test_partial_failure_is_journaled_and_retry_finishes(monkeypatch):
    profile = str(uuid4())
    _, session = seed(profile)
    original = profile_data._delete_brains
    def fail(_):
        raise OSError("simulated interruption")
    monkeypatch.setattr(profile_data, "_delete_brains", fail)
    with TestClient(main.app) as client:
        path = f"/api/profiles/{profile}/data"
        assert client.post(path + "/delete", json={"confirm": True}).status_code == 503
        assert client.get(path).status_code == 410
        with closing(brains.connect()) as db:
            row = db.execute("SELECT * FROM profile_deletions WHERE profile_key=?", (profile_data._key(profile),)).fetchone()
            assert row["profile_id"] == profile and row["completed_at"] is None
        monkeypatch.setattr(profile_data, "_delete_brains", original)
        assert client.post(path + "/delete", json={"confirm": True}).json() == {"ok": True}
    assert brains.load(session.brain_id, profile) is None


def test_active_teaching_finishes_before_deletion_and_cannot_reappear(monkeypatch):
    profile = str(uuid4())
    monkeypatch.setattr(main, "hits", defaultdict(deque))
    monkeypatch.setattr(main, "llm", SimpleNamespace(available=True))
    entered, release, retiring = Event(), Event(), Event()
    original = main.retire_for_deletion
    def retire(ident):
        retiring.set()
        return original(ident)
    def teach(_model, session, text, image, **kwargs):
        entered.set()
        assert release.wait(5)
        session.messages.append(Message(id="m2", role="teacher", text=text))
        session.notebook.append(Belief(id="b2", text=text, origin="taught"))
    monkeypatch.setattr(main, "retire_for_deletion", retire)
    monkeypatch.setattr(main.engine, "teach", teach)
    with TestClient(main.app) as client, ThreadPoolExecutor(max_workers=2) as pool:
        created = client.post("/api/sessions", json={"profile_id": profile, "topic": "Fractions",
            "subject": "maths", "practice_mode": "quick"})
        assert created.status_code == 202, created.text
        sid = created.json()["id"]
        assert client.post(f"/api/sessions/{sid}/begin").status_code == 200
        message = pool.submit(client.post, f"/api/sessions/{sid}/messages", json={"text": "A fraction is a part."})
        assert entered.wait(5)
        deletion = pool.submit(client.post, f"/api/profiles/{profile}/data/delete", json={"confirm": True})
        assert retiring.wait(5)
        release.set()
        assert message.result(5).status_code == 200
        assert deletion.result(5).json() == {"ok": True}
        assert client.post("/api/sessions", json={"profile_id": profile, "topic": "Fractions",
            "subject": "maths", "practice_mode": "quick"}).status_code == 410
        new_profile = str(uuid4())
        assert client.post("/api/sessions", json={"profile_id": new_profile, "topic": "Fractions",
            "subject": "maths", "practice_mode": "quick"}).status_code == 202
    turn_persistence.flush(profile)
    revision.process_pending()
    with closing(memory.connect()) as db:
        assert not db.execute("SELECT 1 FROM bots WHERE profile_id=?", (profile,)).fetchone()


def test_sqlite_profile_guards_are_reentrant_and_independent():
    first, second = str(uuid4()), str(uuid4())
    seed(first)
    seed(second)
    turn_persistence.flush(first)
    turn_persistence.flush(second)
    entered, release = Event(), Event()

    def hold_first():
        with main.profile_guard(first), main.profile_guard(first):
            entered.set()
            assert release.wait(10)

    with TestClient(main.app) as client, ThreadPoolExecutor(max_workers=2) as pool:
        holder = pool.submit(hold_first)
        assert entered.wait(5)
        try:
            # Pure reads can proceed for the locked profile, and independent
            # profile writes must not wait for it either.
            for ident in (first, second):
                read = pool.submit(client.get, f"/api/profiles/{ident}/bot/topics",
                                   params={"subject": "maths", "level": "standard"})
                assert read.result(3).status_code == 200
            write = pool.submit(client.post, f"/api/profiles/{second}/bot", json={"bot_name": "Ada"})
            assert write.result(3).status_code == 200
        finally:
            release.set()
        holder.result(5)
