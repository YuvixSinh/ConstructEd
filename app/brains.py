"""Persistent learner history and result-backed leaderboard entries."""
from __future__ import annotations

import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException

from .models import Level, Session
from . import exam_history, progress

DB_PATH = Path(os.getenv("BRAINS_DB", Path(__file__).resolve().parents[1] / ".local" / "brains.sqlite3"))
router = APIRouter()


def connect() -> sqlite3.Connection:
    path = Path(DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS brains (
            id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, snapshot TEXT NOT NULL,
            updated_at REAL NOT NULL, closed INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS brain_profile ON brains(profile_id, updated_at);
        CREATE TABLE IF NOT EXISTS leaderboard (
            profile_id TEXT PRIMARY KEY, brain_id TEXT NOT NULL, bot_name TEXT NOT NULL,
            topic TEXT NOT NULL, level TEXT NOT NULL, score INTEGER NOT NULL,
            total INTEGER NOT NULL, updated_at REAL NOT NULL
        );
    """)
    progress.initialize(db)
    exam_history.initialize(db)
    return db


def save(s: Session) -> None:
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
        """, (s.brain_id, s.profile_id, s.model_dump_json(), now))


def previous_exams(profile_id: str, topic: str, subject: str, level: str) -> dict:
    from . import memory

    key, _, _, _ = memory.topic_key(topic, subject, level)
    with closing(connect()) as db:
        return exam_history.previous(db, profile_id, key)


def load(brain_id: str, profile_id: str | None = None) -> Session | None:
    with closing(connect()) as db:
        row = db.execute("SELECT profile_id, snapshot FROM brains WHERE id=?", (brain_id,)).fetchone()
    if row is None or (profile_id is not None and row["profile_id"] != profile_id):
        return None
    return Session.model_validate_json(row["snapshot"])


def open_ids(profile_id: str) -> list[str]:
    with closing(connect()) as db:
        return [r["id"] for r in db.execute(
            "SELECT id FROM brains WHERE profile_id=? AND closed=0", (profile_id,))]


def mark_closed(brain_id: str) -> None:
    with closing(connect()) as db, db:
        db.execute("UPDATE brains SET closed=1 WHERE id=?", (brain_id,))


def clear_leaderboard(profile_id: str) -> None:
    with closing(connect()) as db, db:
        db.execute("DELETE FROM leaderboard WHERE profile_id=?", (profile_id,))
        db.execute("DELETE FROM topic_scores WHERE profile_id=?", (profile_id,))


def progression(profile_id: str) -> list[dict]:
    with closing(connect()) as db:
        return progress.rows(db, profile_id)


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


@router.get("/api/profiles/{profile_id}/history")
def history(profile_id: str):
    with closing(connect()) as db:
        rows = db.execute("""
            SELECT snapshot, updated_at, closed FROM brains
            WHERE profile_id=? ORDER BY updated_at DESC
        """, (profile_id,)).fetchall()
    return {"brains": [summary(Session.model_validate_json(r["snapshot"]), r["updated_at"], bool(r["closed"]))
                       for r in rows]}


@router.get("/api/brains/{brain_id}")
def detail(brain_id: str, profile_id: str):
    from . import views

    with closing(connect()) as db:
        row = db.execute("""
            SELECT snapshot, updated_at, closed FROM brains WHERE id=? AND profile_id=?
        """, (brain_id, profile_id)).fetchone()
    if row is None:
        raise HTTPException(404, "This saved bot was not found.")
    s = Session.model_validate_json(row["snapshot"])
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
            SELECT profile_id, topic, level, score, updated_at FROM topic_scores
            WHERE (? IS NULL OR level=?)
            ORDER BY updated_at DESC, topic_key
        """, (level, level)).fetchall()
    groups = {}
    for row in rows:
        group = groups.setdefault(row["profile_id"], {
            "topic": row["topic"], "level": row["level"], "updated_at": row["updated_at"],
            "points": 0, "topics_completed": 0, "best_score": 0, "total": 50,
        })
        group["points"] += row["score"]
        group["topics_completed"] += 1
        group["best_score"] = max(group["best_score"], row["score"])
    entries = []
    ranked = sorted(groups.items(), key=lambda item: (-item[1]["points"], -item[1]["updated_at"], item[0]))
    for profile_id, group in ranked[:50]:
        bot = memory.ensure_bot(profile_id)
        entries.append({**group, **bot})
    return {"entries": entries}
