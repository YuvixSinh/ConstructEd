"""Persistent learner history and result-backed leaderboard entries."""
from __future__ import annotations

import os
import hashlib
import json
import sqlite3
import time
import math
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from .models import Level, Session
from . import exam_history, progress, storage

DB_PATH = Path(os.getenv("BRAINS_DB", Path(__file__).resolve().parents[1] / ".local" / "brains.sqlite3"))
router = APIRouter()


def _initialize(db: sqlite3.Connection) -> None:
    from . import profile_data

    db.executescript("""
        CREATE TABLE IF NOT EXISTS brains (
            id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, snapshot TEXT NOT NULL,
            updated_at REAL NOT NULL, closed INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS brain_profile ON brains(profile_id, updated_at);
        CREATE TABLE IF NOT EXISTS brain_summaries (
            brain_id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, bot_name TEXT NOT NULL,
            topic TEXT NOT NULL, focus TEXT, practice_mode TEXT NOT NULL, level TEXT NOT NULL,
            subject TEXT NOT NULL, state TEXT NOT NULL, score INTEGER, total INTEGER, updated_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS summary_profile ON brain_summaries(profile_id, updated_at DESC, brain_id DESC);
        CREATE TABLE IF NOT EXISTS brain_sessions (
            session_id TEXT PRIMARY KEY, brain_id TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS teaching_outbox (
            profile_id TEXT PRIMARY KEY, brain_id TEXT NOT NULL, queued_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS teaching_outbox_age ON teaching_outbox(queued_at);
        CREATE TABLE IF NOT EXISTS teaching_receipts (
            session_id TEXT NOT NULL, turn_id TEXT NOT NULL, payload_hash TEXT NOT NULL,
            response BLOB NOT NULL, expires_at REAL NOT NULL, PRIMARY KEY(session_id, turn_id)
        );
        CREATE TABLE IF NOT EXISTS snapshot_parts (
            digest TEXT PRIMARY KEY, payload BLOB NOT NULL
        );
        CREATE TABLE IF NOT EXISTS brain_parts (
            brain_id TEXT NOT NULL, digest TEXT NOT NULL, PRIMARY KEY(brain_id, digest)
        );
        CREATE INDEX IF NOT EXISTS brain_part_digest ON brain_parts(digest);
        CREATE TABLE IF NOT EXISTS leaderboard (
            profile_id TEXT PRIMARY KEY, brain_id TEXT NOT NULL, bot_name TEXT NOT NULL,
            topic TEXT NOT NULL, level TEXT NOT NULL, score INTEGER NOT NULL,
            total INTEGER NOT NULL, updated_at REAL NOT NULL
        );
    """)
    # Older development databases may contain receipts without an expiry.
    if isinstance(db, storage.PostgresConnection):
        columns = {r["column_name"] for r in db.execute("""SELECT column_name FROM information_schema.columns
            WHERE table_schema=current_schema() AND table_name='teaching_receipts'""")}
    else:
        columns = {r["name"] for r in db.execute("PRAGMA table_info(teaching_receipts)")}
    if "expires_at" not in columns:
        db.execute("ALTER TABLE teaching_receipts ADD COLUMN expires_at REAL NOT NULL DEFAULT 0")
        db.execute("UPDATE teaching_receipts SET expires_at=? WHERE expires_at=0", (time.time() + 7200,))
    db.execute("CREATE INDEX IF NOT EXISTS teaching_receipt_expiry ON teaching_receipts(expires_at)")
    profile_data.initialize(db)
    progress.initialize(db)
    exam_history.initialize(db)
    # Backfill once for databases created before the summary index existed.
    rows = db.execute("""SELECT b.id, b.snapshot, b.updated_at FROM brains b
        LEFT JOIN brain_summaries s ON s.brain_id=b.id
        LEFT JOIN brain_sessions x ON x.brain_id=b.id
        WHERE s.brain_id IS NULL OR x.brain_id IS NULL""")
    while batch := rows.fetchmany(100):
        for row in batch:
            s = decode(db, row["snapshot"])
            _index_summary(db, s, row["updated_at"], row["id"])
            db.execute("INSERT OR IGNORE INTO brain_sessions VALUES (?, ?)", (s.id, row["id"]))


def connect() -> sqlite3.Connection:
    return storage.connect(DB_PATH, _initialize, "brains")


def _batches(values, size=400):
    values = list(values)
    for start in range(0, len(values), size):
        yield values[start:start + size]


def _encode(db, s: Session) -> bytes:
    """Deduplicate unchanged notebook entries and messages across lesson snapshots."""
    parts, manifest = {}, {"_snapshot_format": "parts-v1"}
    manifest["session"] = json.loads(s.model_dump_json(exclude={"notebook", "messages"}))
    for name in ("notebook", "messages"):
        references = []
        for item in getattr(s, name):
            payload = item.model_dump_json()
            digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            parts[digest] = payload
            references.append(digest)
        manifest[name] = references
    for batch in _batches(parts):
        slots = ",".join("?" for _ in batch)
        existing = {r["digest"] for r in db.execute(f"SELECT digest FROM snapshot_parts WHERE digest IN ({slots})", batch)}
        db.executemany("INSERT OR IGNORE INTO snapshot_parts VALUES (?, ?)",
                       ((digest, storage.pack_json(parts[digest])) for digest in batch if digest not in existing))
    old = {r["digest"] for r in db.execute("SELECT digest FROM brain_parts WHERE brain_id=?", (s.brain_id,))}
    db.executemany("DELETE FROM brain_parts WHERE brain_id=? AND digest=?",
                   ((s.brain_id, digest) for digest in old - parts.keys()))
    db.executemany("INSERT INTO brain_parts VALUES (?, ?)",
                   ((s.brain_id, digest) for digest in parts.keys() - old))
    for batch in _batches(old - parts.keys()):
        slots = ",".join("?" for _ in batch)
        db.execute(f"""DELETE FROM snapshot_parts WHERE digest IN ({slots})
            AND NOT EXISTS (SELECT 1 FROM brain_parts r WHERE r.digest=snapshot_parts.digest)""", batch)
    return storage.pack_json(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")))


def decode(db, snapshot: str | bytes) -> Session:
    """Read both legacy inline snapshots and deduplicated manifests."""
    data = json.loads(storage.unpack_json(snapshot))
    if data.get("_snapshot_format") != "parts-v1":
        return Session.model_validate(data)
    parts = {}
    for batch in _batches(set(data["notebook"] + data["messages"])):
        slots = ",".join("?" for _ in batch)
        for row in db.execute(f"SELECT digest, payload FROM snapshot_parts WHERE digest IN ({slots})", batch):
            parts[row["digest"]] = json.loads(storage.unpack_json(row["payload"]))
    session = data["session"]
    for name in ("notebook", "messages"):
        session[name] = [parts[digest] for digest in data[name]]
    return Session.model_validate(session)


def save(s: Session, *, queue_memory: bool = False, receipt: tuple[str, str, float] | None = None) -> None:
    """Save actual session progress and publish completed knowledge checks."""
    from . import memory

    with closing(memory.connect()) as db:
        bot = db.execute("SELECT bot_id, bot_name FROM bots WHERE profile_id=?", (s.profile_id,)).fetchone()
    if bot:
        s.bot_id, s.bot_name = bot["bot_id"], bot["bot_name"]
    now = time.time()
    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        progress.publish(db, s, now)
        exam_history.record(db, s)
        db.execute("""
            INSERT INTO brains(id, profile_id, snapshot, updated_at) VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET snapshot=excluded.snapshot, updated_at=excluded.updated_at
        """, (s.brain_id, s.profile_id, _encode(db, s), now))
        _index_summary(db, s, now)
        db.execute("INSERT OR IGNORE INTO brain_sessions VALUES (?, ?)", (s.id, s.brain_id))
        if queue_memory:
            db.execute("INSERT INTO teaching_outbox VALUES (?, ?, ?)", (s.profile_id, s.brain_id, now))
        if receipt:
            from . import views

            response = storage.pack_json(json.dumps(views.public(s), ensure_ascii=False, separators=(",", ":")))
            turn_id, payload_hash, expires_at = receipt
            db.execute("INSERT INTO teaching_receipts VALUES (?, ?, ?, ?, ?)",
                       (s.id, turn_id, payload_hash, response, expires_at))


def previous_exams(profile_id: str, topic: str, subject: str, level: str, *, bounded=False) -> dict:
    from . import memory

    key, _, _, _ = memory.topic_key(topic, subject, level)
    with closing(connect()) as db:
        return exam_history.previous(db, profile_id, key, bounded=bounded)


def has_previous_questions(scope, questions: list[str]) -> bool:
    with closing(connect()) as db:
        return exam_history.contains_questions(db, *scope, questions)


def load(brain_id: str, profile_id: str | None = None) -> Session | None:
    with closing(connect()) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT profile_id, snapshot FROM brains WHERE id=?", (brain_id,)).fetchone()
        if row is None or (profile_id is not None and row["profile_id"] != profile_id):
            return None
        return decode(db, row["snapshot"])


def resume(session_id: str, created_after: float) -> Session | None:
    """Restore a still-open session after a process restart."""
    with closing(connect()) as db:
        db.execute("BEGIN")
        row = db.execute("""SELECT b.snapshot FROM brain_sessions x JOIN brains b ON b.id=x.brain_id
            WHERE x.session_id=? AND b.closed=0 AND b.updated_at>=?""", (session_id, created_after)).fetchone()
        if not row:
            return None
        s = decode(db, row["snapshot"])
    return s if s.created >= created_after else None


def open_ids(profile_id: str) -> list[str]:
    with closing(connect()) as db:
        return [r["id"] for r in db.execute(
            "SELECT id FROM brains WHERE profile_id=? AND closed=0", (profile_id,))]


def mark_closed(brain_id: str) -> None:
    with closing(connect()) as db, db:
        db.execute("UPDATE brains SET closed=1 WHERE id=?", (brain_id,))
        db.execute("""DELETE FROM teaching_receipts WHERE session_id IN
            (SELECT session_id FROM brain_sessions WHERE brain_id=?)""", (brain_id,))


def clear_leaderboard(profile_id: str) -> None:
    with closing(connect()) as db, db:
        db.execute("DELETE FROM leaderboard WHERE profile_id=?", (profile_id,))
        db.execute("DELETE FROM topic_scores WHERE profile_id=?", (profile_id,))
        db.execute("DELETE FROM leaderboard_totals WHERE profile_id=?", (profile_id,))


def progression(profile_id: str) -> list[dict]:
    with closing(connect()) as db:
        return progress.rows(db, profile_id)


def progression_totals(profile_id: str) -> dict:
    with closing(connect()) as db:
        return progress.totals(db, profile_id)


def summary(s: Session, updated_at: float, closed: bool) -> dict:
    return {
        "brain_id": s.brain_id, "bot_name": s.bot_name, "topic": s.topic,
        "focus": (s.exam.focus or s.exam.topic) if s.exam else s.quick_scope.topic if s.quick_scope else s.topic if s.practice_mode == "quick" else None,
        "practice_mode": s.practice_mode,
        "level": s.level, "subject": s.subject, "updated_at": updated_at,
        "state": "closed" if closed else s.state,
        "score": s.after.score if s.after else None,
        "total": s.after.total if s.after else None,
    }


def _index_summary(db, s: Session, updated_at: float, brain_id: str | None = None) -> None:
    item = summary(s, updated_at, False)
    db.execute("""INSERT INTO brain_summaries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(brain_id) DO UPDATE SET bot_name=excluded.bot_name, topic=excluded.topic,
        focus=excluded.focus, practice_mode=excluded.practice_mode, level=excluded.level,
        subject=excluded.subject, state=excluded.state, score=excluded.score, total=excluded.total,
        updated_at=excluded.updated_at""", (brain_id or s.brain_id, s.profile_id, item["bot_name"],
        item["topic"], item["focus"], item["practice_mode"], item["level"], item["subject"], item["state"],
        item["score"], item["total"], updated_at))


@router.get("/api/profiles/{profile_id}/history")
def history(profile_id: str, limit: int = Query(50, ge=1, le=100), cursor: str = Query("", max_length=120)):
    condition, args = "", [profile_id]
    if cursor:
        try:
            stamp, brain_id = cursor.split(":", 1)
            stamp = float(stamp)
            if not math.isfinite(stamp) or not brain_id:
                raise ValueError
        except ValueError:
            raise HTTPException(400, "Invalid history cursor.") from None
        condition = " AND (s.updated_at, s.brain_id) < (?, ?)"
        args.extend((stamp, brain_id))
    with closing(connect()) as db:
        rows = db.execute(f"""SELECT s.*, b.closed FROM brain_summaries s JOIN brains b ON b.id=s.brain_id
            WHERE s.profile_id=?{condition} ORDER BY s.updated_at DESC, s.brain_id DESC LIMIT ?""",
            (*args, limit + 1)).fetchall()
    items = [{**dict(row), "state": "closed" if row["closed"] else row["state"]} for row in rows[:limit]]
    for item in items:
        item.pop("profile_id")
        item.pop("closed")
    next_cursor = f'{rows[limit - 1]["updated_at"]!r}:{rows[limit - 1]["brain_id"]}' if len(rows) > limit else None
    return {"brains": items, "next": next_cursor}


@router.get("/api/brains/{brain_id}")
def detail(brain_id: str, profile_id: str):
    from . import views

    with closing(connect()) as db:
        db.execute("BEGIN")
        row = db.execute("""
            SELECT snapshot, updated_at, closed FROM brains WHERE id=? AND profile_id=?
        """, (brain_id, profile_id)).fetchone()
        if row is None:
            raise HTTPException(404, "This saved bot was not found.")
        s = decode(db, row["snapshot"])
    notebook = [{"id": b.id, "text": b.text, "status": b.status, "origin": b.origin,
                 "history": [h.model_dump() for h in b.history]} for b in s.notebook]
    drawings = {m.id: m.drawing_png for m in s.messages if getattr(m, "drawing_png", None)}
    result = (views.quick_results(s) if s.practice_mode == "quick" else views.results(s)) if s.state == "results" and (s.after or s.practice_mode == "quick") else None
    return {**views.public(s), **summary(s, row["updated_at"], bool(row["closed"])),
            "notebook": notebook, "drawings": drawings, "results": result}

@router.post("/api/brains/{brain_id}/close")
def close(brain_id: str, profile_id: str):
    from . import main

    if load(brain_id, profile_id) is None:
        raise HTTPException(404, "This saved bot was not found.")
    main.retire_brain(brain_id)
    mark_closed(brain_id)
    return {"ok": True}


@router.get("/api/leaderboard")
def leaderboard(level: Level | None = None):
    from . import memory

    with closing(connect()) as db:
        rows = db.execute("""
            SELECT profile_id, topic, level, updated_at, points, topics_completed, best_score
            FROM leaderboard_totals WHERE scope=?
            ORDER BY points DESC, updated_at DESC, profile_id LIMIT 50
        """, (level or "all",)).fetchall()
    if not rows:
        return {"entries": []}
    slots = ",".join("?" for _ in rows)
    with closing(memory.connect()) as db:
        bots = {r["profile_id"]: {"bot_id": r["bot_id"], "bot_name": r["bot_name"]}
                for r in db.execute(f"SELECT profile_id, bot_id, bot_name FROM bots WHERE profile_id IN ({slots})",
                                    tuple(r["profile_id"] for r in rows))}
    entries = []
    for row in rows:
        bot = bots.get(row["profile_id"])
        if not bot:
            # A profile may be between the two steps of a deletion. Never
            # recreate its bot from an old leaderboard row.
            from . import main, profile_data
            try:
                with main.profile_guard(row["profile_id"]):
                    profile_data.assert_active(row["profile_id"])
                    bot = memory.ensure_bot(row["profile_id"])
            except HTTPException as exc:
                if exc.status_code == 410:
                    continue
                raise
        entries.append({**dict(row), **bot, "total": 50})
    return {"entries": entries}
