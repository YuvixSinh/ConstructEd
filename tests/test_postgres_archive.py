"""Optional end-to-end archive checks using disposable PostgreSQL databases."""
import os
import shutil
import zipfile
import json
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import pytest

from app import brains, curriculum, memory, storage
from app.llm import DEFAULT_MODEL, Spend
from app.models import Belief, Message, Session
from tools import postgres_archive as archive


@pytest.fixture
def archive_databases(monkeypatch, tmp_path):
    dsn = os.getenv("TEST_POSTGRES_DSN")
    bin_dir = os.getenv("PG_BIN")
    if not dsn:
        pytest.skip("Set TEST_POSTGRES_DSN for PostgreSQL archive integration")
    try:
        tools = [archive.binary(name, Path(bin_dir) if bin_dir else None) for name in ("pg_dump", "pg_restore", "psql")]
    except ValueError:
        pytest.skip("Install matching pg_dump, pg_restore and psql or set PG_BIN")
    psycopg = pytest.importorskip("psycopg")
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    names = ["gotit_archive_test_" + uuid4().hex for _ in range(3)]
    created = []
    with psycopg.connect(dsn, autocommit=True) as admin:
        try:
            for name in names:
                admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
                created.append(name)
            dsns = [make_conninfo(dsn, dbname=name) for name in names]
            monkeypatch.setenv("LEARNER_DATABASE_URL", dsns[0])
            monkeypatch.setattr(curriculum, "DB_PATH", tmp_path / "curriculum.sqlite3")
            bot = memory.ensure_bot(str(uuid4()), "Nova")
            profile = None
            with closing(memory.connect()) as db:
                profile = db.execute("SELECT profile_id FROM bots WHERE bot_id=?", (bot["bot_id"],)).fetchone()[0]
            lesson = Session(profile_id=profile, bot_id=bot["bot_id"], bot_name="Nova", topic="Fractions", subject="maths",
                             notebook=[Belief(id="b1", text="Equal parts — café Δ", origin="taught", source_message_id="m1")],
                             messages=[Message(id="m1", role="teacher", text="Equal parts — café Δ")])
            memory.remember(lesson)
            brains.save(lesson)
            Spend("live", 5, str(tmp_path / "missing.json")).add("chat", DEFAULT_MODEL, {"promptTokenCount": 100})
            storage.close_pools(dsns[0])
            yield dsns, tools
        finally:
            for name in created:
                storage.close_pools(make_conninfo(dsn, dbname=name))
            for name in reversed(created):
                admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_archive_round_trip_and_fresh_target_check(archive_databases, tmp_path):
    (source, target, _), (dump, restore, psql) = archive_databases
    path = tmp_path / "backup.zip"
    manifest = archive.backup(source, path, dump)
    assert manifest["tables"] and archive.read_archive(path) == manifest
    with pytest.raises(FileExistsError):
        archive.backup(source, path, dump)
    archive.restore(target, path, restore, psql)
    archive.verify_target(target, manifest)
    with pytest.raises(ValueError, match="empty database"):
        archive.restore(target, path, restore, psql)


def test_failed_manifest_check_rolls_back_entire_restore(archive_databases, tmp_path):
    (source, _, target), (dump, restore, psql) = archive_databases
    original, altered = tmp_path / "backup.zip", tmp_path / "altered.zip"
    archive.backup(source, original, dump)
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(altered, "w") as dst:
        manifest = json.loads(src.read("manifest.json"))
        manifest["tables"][0]["rows"] += 1
        dst.writestr("manifest.json", json.dumps(manifest))
        with src.open("database.dump") as reader, dst.open("database.dump", "w") as writer:
            shutil.copyfileobj(reader, writer)
    with pytest.raises(RuntimeError, match="transactional validation"):
        archive.restore(target, altered, restore, psql)
    # A second attempt proves the failed transaction left the target empty.
    archive.restore(target, original, restore, psql)
    archive.verify_target(target, archive.read_archive(original))
