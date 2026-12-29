"""Shared active-lesson coordination for PostgreSQL deployments.

The SQLite application retains its in-process session locks. PostgreSQL workers
use a dedicated connection per active profile guard. The database releases the
session advisory lock if the worker exits or its connection closes.
"""
from __future__ import annotations

import hashlib
import os
import threading
import time
from contextlib import closing, contextmanager

from fastapi import HTTPException

_PROFILE_LOCK = 381104021
_local = threading.local()
_RECOVERY_GRACE = 30
_GUARD_LIMIT = int(os.getenv("LESSON_GUARD_CONNECTIONS", "16"))
if not 1 <= _GUARD_LIMIT <= 128:
    raise ValueError("LESSON_GUARD_CONNECTIONS must be between 1 and 128")
_slots = threading.BoundedSemaphore(_GUARD_LIMIT)


def enabled() -> bool:
    return bool(os.getenv("LEARNER_DATABASE_URL"))


@contextmanager
def profile_guard(profile_id: str, *, wait: bool = True):
    """Serialize a profile's lesson transitions across application workers."""
    if not enabled():
        yield
        return
    held = getattr(_local, "profiles", None)
    if held is None:
        held = _local.profiles = set()
    if profile_id in held:
        yield
        return
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("Install requirements-postgres.txt to use PostgreSQL") from exc
    key = int.from_bytes(hashlib.blake2s(profile_id.encode(), digest_size=4).digest(), "big", signed=True)
    if not _slots.acquire(timeout=1 if wait else 0):
        raise HTTPException(503, "Lessons are busy right now. Please try again shortly.")
    try:
        with psycopg.connect(os.environ["LEARNER_DATABASE_URL"], autocommit=True, connect_timeout=10) as db:
            deadline = time.monotonic() + 120
            while not db.execute("SELECT pg_try_advisory_lock(%s, %s)", (_PROFILE_LOCK, key)).fetchone()[0]:
                if not wait:
                    raise HTTPException(409, "Pip is still thinking about your last message.")
                if time.monotonic() >= deadline:
                    raise HTTPException(409, "This lesson is busy. Please try again.")
                time.sleep(0.05)
            held.add(profile_id)
            try:
                yield
            finally:
                held.remove(profile_id)
                # Closing the dedicated connection releases the advisory lock.
    finally:
        _slots.release()


class SessionLock:
    """Refresh a request's session only after acquiring its shared guard."""

    def __init__(self, session, load):
        self.session, self.load = session, load
        self._guard = None

    def acquire(self, blocking=True):
        guard = profile_guard(self.session.profile_id, wait=blocking)
        guard.__enter__()
        try:
            fresh = self.load(self.session.id)
            for name in type(fresh).model_fields:
                setattr(self.session, name, getattr(fresh, name))
        except BaseException:
            guard.__exit__(None, None, None)
            raise
        self._guard = guard
        return True

    def release(self):
        guard, self._guard = self._guard, None
        if guard is None:
            raise RuntimeError("Session lock is not held")
        guard.__exit__(None, None, None)

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *_):
        self.release()


def pending_steps() -> list[tuple[str, str]]:
    """Find abandoned or unscheduled work without loading lesson snapshots."""
    from . import brains

    with closing(brains.connect()) as db:
        rows = db.execute("""SELECT x.session_id, s.state FROM brain_summaries s
            JOIN brains b ON b.id=s.brain_id JOIN brain_sessions x ON x.brain_id=b.id
            WHERE b.closed=0 AND s.state IN ('preparing', 'examining') AND b.updated_at<=?
            AND b.updated_at>=? ORDER BY b.updated_at LIMIT 100""",
            (time.time() - _RECOVERY_GRACE, time.time() - 2 * 3600)).fetchall()
    return [(row["session_id"], row["state"]) for row in rows]


def active_count(after: float, limit: int) -> int:
    from . import brains

    with closing(brains.connect()) as db:
        return db.execute("""SELECT COUNT(*) FROM (
            SELECT 1 FROM brains WHERE closed=0 AND updated_at>=? LIMIT ?
        ) AS active""", (after, limit)).fetchone()[0]


def expired_candidates(before: float) -> list[tuple[str, str]]:
    from . import brains

    with closing(brains.connect()) as db:
        rows = db.execute("""SELECT id, profile_id FROM brains WHERE closed=0 AND updated_at<?
            ORDER BY updated_at LIMIT 100""", (before,)).fetchall()
    return [(row["id"], row["profile_id"]) for row in rows]


def start_worker(recover, cleanup=None):
    if not enabled():
        return None
    stop = threading.Event()

    def run():
        import logging

        next_cleanup = 0
        while not stop.is_set():
            try:
                if cleanup and time.monotonic() >= next_cleanup:
                    cleanup()
                    next_cleanup = time.monotonic() + 60
                for sid, step in pending_steps():
                    if stop.is_set():
                        break
                    recover(sid, step)
            except Exception:
                logging.getLogger("gotit").exception("Could not recover pending lessons")
            stop.wait(5)

    thread = threading.Thread(target=run, name="lesson-recovery", daemon=True)
    thread.start()
    return stop, thread


def stop_worker(worker):
    if worker:
        stop, thread = worker
        stop.set()
        thread.join(timeout=5)
