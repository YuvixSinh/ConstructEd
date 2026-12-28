"""Best verified 50-mark result per canonical topic, persisted with lesson history."""
from __future__ import annotations

import sqlite3

from .models import Progression, Session


def initialize(db: sqlite3.Connection) -> None:
    db.execute("""
        CREATE TABLE IF NOT EXISTS topic_scores (
            profile_id TEXT NOT NULL, topic_key TEXT NOT NULL, bot_id TEXT NOT NULL,
            brain_id TEXT NOT NULL, topic TEXT NOT NULL, subject TEXT NOT NULL,
            level TEXT NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL,
            updated_at REAL NOT NULL, PRIMARY KEY(profile_id, topic_key)
        )
    """)


def verified(s: Session) -> bool:
    """Only a completed, fully marked 10-question exam may contribute points."""
    if s.state != "results" or not s.exam or not s.after:
        return False
    questions, marks = s.exam.questions, s.after.marks
    if len(questions) != 10 or len(marks) != 10:
        return False
    ids = {q.id for q in questions}
    if len(ids) != 10 or ids != {m.question_id for m in marks}:
        return False
    return (all(len(q.mark_points) == 5 and all(p.strip() for p in q.mark_points)
                and len({" ".join(p.casefold().split()) for p in q.mark_points}) == 5 for q in questions)
            and all(m.max_score == 5 and 0 <= m.score <= 5 for m in marks))


def rows(db: sqlite3.Connection, profile_id: str) -> list[dict]:
    return [dict(row) for row in db.execute("""
        SELECT topic, subject, level, score AS best_score, total, updated_at
        FROM topic_scores WHERE profile_id=? ORDER BY updated_at DESC, topic_key
    """, (profile_id,))]


def publish(db: sqlite3.Connection, s: Session, now: float) -> None:
    """Record a best score once. Repeated attempts can only improve the best."""
    if s.progression is not None or not verified(s):
        return
    from . import memory

    key, topic, subject, level = memory.topic_key(s.topic, s.subject, s.level)
    previous = db.execute("SELECT score FROM topic_scores WHERE profile_id=? AND topic_key=?",
                          (s.profile_id, key)).fetchone()
    previous_best = previous["score"] if previous else 0
    score = s.after.score
    if previous is None or score > previous_best:
        db.execute("""
            INSERT INTO topic_scores VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(profile_id, topic_key) DO UPDATE SET
                bot_id=excluded.bot_id, brain_id=excluded.brain_id, topic=excluded.topic,
                subject=excluded.subject, level=excluded.level, score=excluded.score,
                total=excluded.total, updated_at=excluded.updated_at
        """, (s.profile_id, key, s.bot_id, s.brain_id, topic, subject, level, score, 50, now))
    totals = db.execute("SELECT COALESCE(SUM(score), 0) AS points, COUNT(*) AS topics FROM topic_scores WHERE profile_id=?",
                        (s.profile_id,)).fetchone()
    s.progression = Progression(previous_best=previous_best, best_score=max(previous_best, score),
                                points_gained=max(0, score - previous_best), points=totals["points"],
                                topics_completed=totals["topics"])
