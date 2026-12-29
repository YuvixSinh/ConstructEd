"""Topic-level spaced recall, scheduled from the learner's saved notebook."""
from __future__ import annotations

import time
import uuid
import re
from contextlib import closing
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter()
Rating = Literal["again", "hard", "good", "easy"]
DAY = 86400


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS review_schedule (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, due_at REAL NOT NULL,
            interval_days REAL NOT NULL DEFAULT 0, repetitions INTEGER NOT NULL DEFAULT 0,
            lapses INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 0,
            last_reviewed REAL, PRIMARY KEY(bot_id, topic_key)
        );
        CREATE INDEX IF NOT EXISTS review_due ON review_schedule(bot_id, due_at, topic_key);
        CREATE TABLE IF NOT EXISTS review_attempts (
            id TEXT PRIMARY KEY, bot_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            rating TEXT NOT NULL, recall_text TEXT NOT NULL, reviewed_at REAL NOT NULL, next_due_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS review_history ON review_attempts(bot_id, topic_key, reviewed_at DESC);
        CREATE TABLE IF NOT EXISTS review_migrations (name TEXT PRIMARY KEY);
    """)
    if not db.execute("SELECT 1 FROM review_migrations WHERE name='topics-v1'").fetchone():
        db.execute("""INSERT OR IGNORE INTO review_schedule(bot_id, topic_key, due_at)
            SELECT DISTINCT bot_id, topic_key, 0 FROM nodes WHERE status='active'""")
        db.execute("INSERT OR IGNORE INTO review_migrations VALUES ('topics-v1')")


def sync(db, bot_id: str, key: str, has_ideas: bool, now: float) -> None:
    if has_ideas:
        db.execute("INSERT OR IGNORE INTO review_schedule(bot_id, topic_key, due_at) VALUES (?, ?, ?)",
                   (bot_id, key, now))
    else:
        db.execute("DELETE FROM review_schedule WHERE bot_id=? AND topic_key=?", (bot_id, key))


def next_interval(rating: Rating, previous: float) -> float:
    if rating == "again":
        return 10 / (24 * 60)
    if rating == "hard":
        return min(180, max(1, previous * 1.2))
    if rating == "good":
        return min(180, max(3, previous * 2))
    return min(180, max(7, previous * 2.5))


class ReviewResult(BaseModel):
    topic_key: str = Field(min_length=1, max_length=180)
    version: int = Field(ge=0)
    rating: Rating
    recall_text: str = Field("", max_length=2000)


def cloze(text: str, topic: str) -> str | None:
    """Hide a meaningful term in a saved idea for a local recall prompt."""
    if len(re.findall(r"[^\W_]+", text)) < 4:
        return None
    excluded = set(re.findall(r"[^\W_]+", topic.casefold()))
    candidates = [m.group() for m in re.finditer(r"[^\W\d_]{5,}", text)
                  if m.group().casefold() not in excluded]
    if not candidates:
        return None
    term = max(candidates, key=len)
    return re.sub(rf"(?<!\w){re.escape(term)}(?!\w)", "____", text, flags=re.IGNORECASE)


@router.get("/api/profiles/{profile_id}/bot/reviews/prompt")
def prompt(profile_id: str, topic_key: str = Query(min_length=1, max_length=180)):
    from . import memory
    from .memory_api import _bot_id

    with closing(memory.connect()) as db:
        bot = _bot_id(db, profile_id)
        schedule = db.execute("""SELECT repetitions FROM review_schedule
            WHERE bot_id=? AND topic_key=?""", (bot, topic_key)).fetchone()
        if not schedule:
            raise HTTPException(404, "This topic has no review scheduled.")
        count = db.execute("""SELECT COUNT(*) FROM nodes
            WHERE bot_id=? AND topic_key=? AND status='active'""", (bot, topic_key)).fetchone()[0]
        if not count:
            return {"prompt": None}
        idea = db.execute("""SELECT text FROM nodes WHERE bot_id=? AND topic_key=? AND status='active'
            ORDER BY id LIMIT 1 OFFSET ?""", (bot, topic_key, schedule["repetitions"] % count)).fetchone()
    return {"prompt": cloze(idea["text"], topic_key.split(":", 2)[-1]) if idea else None}


@router.get("/api/profiles/{profile_id}/bot/reviews")
def queue(profile_id: str, limit: int = Query(20, ge=1, le=50), include_upcoming: bool = False):
    from . import memory
    from .memory_api import _bot_id

    now = time.time()
    with closing(memory.connect()) as db:
        bot_id = _bot_id(db, profile_id)
        due = db.execute("SELECT COUNT(*) FROM review_schedule WHERE bot_id=? AND due_at<=?", (bot_id, now)).fetchone()[0]
        upcoming = db.execute("SELECT MIN(due_at) FROM review_schedule WHERE bot_id=? AND due_at>?", (bot_id, now)).fetchone()[0]
        rows = db.execute(f"""SELECT r.topic_key, t.topic, t.subject, t.level, r.due_at, r.version,
            r.repetitions, r.last_reviewed FROM review_schedule r
            JOIN topics t ON t.bot_id=r.bot_id AND t.topic_key=r.topic_key
            WHERE r.bot_id=? {'AND r.due_at<=?' if not include_upcoming else ''}
            ORDER BY r.due_at, r.topic_key LIMIT ?""",
            (bot_id, now, limit) if not include_upcoming else (bot_id, limit)).fetchall()
    return {"due_count": due, "next_due_at": upcoming, "items": [dict(r) for r in rows]}


@router.get("/api/profiles/{profile_id}/bot/reviews/item")
def item(profile_id: str, topic_key: str = Query(min_length=1, max_length=180)):
    """Open a particular scheduled topic from the revision plan."""
    from . import memory
    from .memory_api import _bot_id

    with closing(memory.connect()) as db:
        bot_id = _bot_id(db, profile_id)
        row = db.execute("""SELECT r.topic_key, t.topic, t.subject, t.level, r.due_at, r.version,
            r.repetitions, r.last_reviewed FROM review_schedule r
            JOIN topics t ON t.bot_id=r.bot_id AND t.topic_key=r.topic_key
            WHERE r.bot_id=? AND r.topic_key=?""", (bot_id, topic_key)).fetchone()
    if not row:
        raise HTTPException(404, "This topic has no scheduled review.")
    return dict(row)


@router.post("/api/profiles/{profile_id}/bot/reviews/rate")
def rate(profile_id: str, body: ReviewResult):
    from . import memory
    from .memory_api import _bot_id

    now = time.time()
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        bot_id = _bot_id(db, profile_id)
        row = db.execute("SELECT * FROM review_schedule WHERE bot_id=? AND topic_key=?",
                         (bot_id, body.topic_key)).fetchone()
        if not row or row["version"] != body.version:
            raise HTTPException(409, "This review has changed. Refresh the queue and try again.")
        interval = next_interval(body.rating, row["interval_days"])
        due = now + interval * DAY
        db.execute("""UPDATE review_schedule SET due_at=?, interval_days=?, repetitions=repetitions+?,
            lapses=lapses+?, version=version+1, last_reviewed=? WHERE bot_id=? AND topic_key=?""",
            (due, interval, int(body.rating != "again"), int(body.rating == "again"), now, bot_id, body.topic_key))
        db.execute("INSERT INTO review_attempts VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (uuid.uuid4().hex, bot_id, body.topic_key, body.rating, body.recall_text.strip(), now, due))
    return {"next_due_at": due, "interval_days": interval, "version": body.version + 1}
