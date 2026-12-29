"""Offline migration checks. PostgreSQL tests use a disposable database."""
import os
import sqlite3
from contextlib import closing
from uuid import uuid4

import pytest

from app import brains, memory, storage
from tests.test_memory_graph import lesson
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
