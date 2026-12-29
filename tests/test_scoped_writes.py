"""Scoped teaching writes coordinate with each other and global operations."""
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest

from app import memory, memory_graph, storage
from app.models import Belief
from tests.test_postgres_storage import postgres, postgres_url


def test_sqlite_bot_write_rolls_back_and_lock_is_reentrant():
    lock = storage.ReadWriteLock()
    with lock, lock, lock.shared():
        pass
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE items (value TEXT)")
        with pytest.raises(ValueError):
            with storage.bot_write(db, "one"):
                db.execute("INSERT INTO items VALUES ('example')")
                raise ValueError("rollback")
        assert db.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 0


def test_postgres_distinct_bots_save_concurrently(postgres, monkeypatch):
    monkeypatch.setenv("LEARNER_DB_POOL_SIZE", "4")
    first = memory.ensure_bot("scoped-first")["bot_id"]
    second = memory.ensure_bot("scoped-second")["bot_id"]
    memory.topic_key("Fractions", "maths", "standard")
    barrier = threading.Barrier(2, timeout=8)
    original = memory_graph.link

    def overlapping_link(*args, **kwargs):
        barrier.wait()
        return original(*args, **kwargs)

    monkeypatch.setattr(memory_graph, "link", overlapping_link)

    def save(bot):
        memory._store(bot, "Fractions", "maths", "standard",
                      [Belief(id="b1", text="A fraction names equal parts.", origin="taught")], [])

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(save, (first, second)))
    assert memory.restore(first, "Fractions", "maths", "standard")
    assert memory.restore(second, "Fractions", "maths", "standard")


def test_postgres_same_bot_and_global_writes_wait_for_scoped_write(postgres_url):
    entered, release = threading.Event(), threading.Event()
    same_entered, global_entered = threading.Event(), threading.Event()

    def hold_bot(bot, ready, wait=False):
        with closing(storage.connect_postgres(postgres_url, "memory", memory._initialize)) as db:
            with storage.bot_write(db, bot):
                ready.set()
                if wait:
                    assert release.wait(8)

    def global_write():
        with closing(storage.connect_postgres(postgres_url, "memory", memory._initialize)) as db, db:
            global_entered.set()

    with ThreadPoolExecutor(max_workers=3) as pool:
        first = pool.submit(hold_bot, "same", entered, True)
        try:
            assert entered.wait(5)
            same = pool.submit(hold_bot, "same", same_entered)
            global_job = pool.submit(global_write)
            assert not same_entered.wait(0.2)
            assert not global_entered.wait(0.2)
        finally:
            release.set()
        first.result(timeout=8)
        same.result(timeout=8)
        global_job.result(timeout=8)
    assert same_entered.is_set() and global_entered.is_set()
