"""Offline migration checks. PostgreSQL tests use a disposable database."""
import os
import sqlite3
from contextlib import closing
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import brains, main, memory, storage, turn_persistence
from tests.test_memory_graph import lesson
from tests.test_quick_practice import QuickModel
from tools.migrate_postgres import migrate, plan


def test_preview_reads_source_without_changing_it(tmp_path):
    paths = {kind: tmp_path / f"{kind}.sqlite3" for kind in ("memory", "brains")}
    for path in paths.values():
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE sample (value TEXT)")
            db.execute("INSERT INTO sample VALUES ('example')")
    assert plan(paths) == {"memory": {"sample": 1}, "brains": {"sample": 1}}
    with pytest.raises(FileNotFoundError):
        plan({"memory": tmp_path / "missing.sqlite3"})


@pytest.fixture
def temporary_postgres():
    dsn = os.getenv("TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip("Set TEST_POSTGRES_DSN to run PostgreSQL migration integration tests")
    psycopg = pytest.importorskip("psycopg")
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    name = "gotit_migration_test_" + uuid4().hex
    test_dsn = make_conninfo(dsn, dbname=name)
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            yield test_dsn
        finally:
            storage.close_pools(test_dsn)
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_migration_preserves_lessons_notes_and_rejects_nonempty_target(temporary_postgres, monkeypatch):
    monkeypatch.delenv("LEARNER_DATABASE_URL", raising=False)
    with closing(memory.connect()), closing(brains.connect()):
        pass
    bot = memory.ensure_bot("migration-profile", "Nova")
    session = lesson(bot["bot_id"], "migration-profile", ["Equal parts: café \\ fractions", "Numerators count parts."])
    memory.remember(session)
    brains.save(session)
    paths = {"memory": memory.DB_PATH, "brains": brains.DB_PATH}
    result = migrate(paths, temporary_postgres)
    assert result["memory"]["topics"] == 1 and result["brains"]["brains"] == 1
    monkeypatch.setenv("LEARNER_DATABASE_URL", temporary_postgres)
    assert memory.restore(bot["bot_id"], "Fractions", "maths", "standard")["notebook"][0].text == session.notebook[0].text
    assert brains.load(session.brain_id, session.profile_id).notebook == session.notebook
    with pytest.raises(ValueError, match="Target must be empty"):
        migrate(paths, temporary_postgres)


def test_migration_preserves_pending_turn_and_retry_receipt(temporary_postgres, monkeypatch):
    monkeypatch.delenv("LEARNER_DATABASE_URL", raising=False)
    model = QuickModel()
    model.available = True
    monkeypatch.setattr(main, "llm", model)
    main.sessions.clear()
    main.hits.clear()
    client = TestClient(main.app)
    profile, turn = str(uuid4()), str(uuid4())
    created = client.post("/api/sessions", json={"profile_id": profile, "topic": "Fractions",
                                                 "subject": "maths", "practice_mode": "quick"})
    assert created.status_code == 202
    data = created.json()
    sid = data["id"]
    assert client.post(f"/api/sessions/{sid}/begin", json={}).status_code == 200
    payload = {"turn_id": turn, "text": "A fraction describes equal parts"}
    response = client.post(f"/api/sessions/{sid}/messages", json=payload)
    assert response.status_code == 200
    assert turn_persistence.has_pending(profile)
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard") is None

    result = migrate({"memory": memory.DB_PATH, "brains": brains.DB_PATH}, temporary_postgres)
    assert result["brains"]["teaching_outbox"] == result["brains"]["teaching_receipts"] == 1
    monkeypatch.setenv("LEARNER_DATABASE_URL", temporary_postgres)
    main.sessions.clear()
    assert turn_persistence.has_pending(profile)
    retry = client.post(f"/api/sessions/{sid}/messages", json=payload)
    assert retry.status_code == 200
    assert retry.json()["messages"] == response.json()["messages"]
    assert len(model.seen) == 1
    main.recover_turn(profile)
    assert not turn_persistence.has_pending(profile)
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard")["messages"]
    assert len(model.seen) == 1
