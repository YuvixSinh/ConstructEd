"""Durable teaching receipts and replay of topic-memory writes.

The lesson snapshot and outbox entry commit together in the brains store.
Applying the full snapshot to topic memory is idempotent. A crash after that
write and before acknowledgement simply replays it.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from contextlib import closing

from fastapi import HTTPException

from . import brains, memory, storage

log = logging.getLogger("gotit")
_wake = threading.Event()


def fingerprint(text: str, image: str | None, drawing_action: str | None = None,
                drawing_description: str | None = None) -> str:
    parts = [text.strip(), image or None]
    if drawing_action:
        parts.extend([drawing_action, (drawing_description or "").strip()])
    value = json.dumps(parts, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def receipt(session_id: str, turn_id: str, payload_hash: str) -> dict | None:
    with closing(brains.connect()) as db:
        row = db.execute("""SELECT payload_hash, response FROM teaching_receipts
            WHERE session_id=? AND turn_id=? AND expires_at>?""", (session_id, turn_id, time.time())).fetchone()
    if not row:
        return None
    if row["payload_hash"] != payload_hash:
        raise HTTPException(409, "This turn ID was already used for a different message.")
    response = json.loads(storage.unpack_json(row["response"]))
    response["server_time"] = time.time()
    return response


def pending_profiles(limit: int = 100) -> list[str]:
    with closing(brains.connect()) as db:
        return [row["profile_id"] for row in db.execute(
            "SELECT profile_id FROM teaching_outbox ORDER BY queued_at LIMIT ?", (limit,))]


def has_pending(profile_id: str) -> bool:
    with closing(brains.connect()) as db:
        return bool(db.execute("SELECT 1 FROM teaching_outbox WHERE profile_id=?", (profile_id,)).fetchone())


def acknowledge(profile_id: str, brain_id: str) -> None:
    with closing(brains.connect()) as db, db:
        db.execute("DELETE FROM teaching_outbox WHERE profile_id=? AND brain_id=?", (profile_id, brain_id))


def prune_receipts(limit: int = 1000) -> None:
    """Bound receipt retention even when a SQLite lesson is never reopened."""
    with closing(brains.connect()) as db, db:
        db.execute("""DELETE FROM teaching_receipts WHERE (session_id, turn_id) IN (
            SELECT session_id, turn_id FROM teaching_receipts WHERE expires_at<=? LIMIT ?
        )""", (time.time(), limit))


def flush(profile_id: str) -> None:
    """Replay while the caller holds the profile's lesson guard."""
    with closing(brains.connect()) as db:
        row = db.execute("SELECT brain_id FROM teaching_outbox WHERE profile_id=?", (profile_id,)).fetchone()
    if not row:
        return
    session = brains.load(row["brain_id"], profile_id)
    if session is None:
        raise RuntimeError("A queued teaching snapshot is missing")
    memory.remember(session)
    acknowledge(profile_id, row["brain_id"])


def wake_worker() -> None:
    _wake.set()


def start_worker(recover):
    stop = threading.Event()

    def run():
        next_prune = 0
        while not stop.is_set():
            try:
                if time.monotonic() >= next_prune:
                    prune_receipts()
                    next_prune = time.monotonic() + 60
                for profile_id in pending_profiles():
                    if stop.is_set():
                        break
                    try:
                        recover(profile_id)
                    except Exception:
                        log.exception("Could not replay a teaching turn")
            except Exception:
                log.exception("Could not read the teaching outbox")
            _wake.wait(2)
            _wake.clear()

    thread = threading.Thread(target=run, name="teaching-outbox", daemon=True)
    thread.start()
    return stop, thread


def stop_worker(worker):
    stop, thread = worker
    stop.set()
    _wake.set()
    thread.join(timeout=5)
