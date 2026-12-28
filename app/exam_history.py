"""Track generated assessment signatures and recent question text by topic."""
from __future__ import annotations

import hashlib
import json
import sqlite3

from .models import Session


def signature(questions: list[str]) -> str:
    normalized = sorted(" ".join(q.casefold().split()) for q in questions)
    return hashlib.sha256(json.dumps(normalized, ensure_ascii=False).encode()).hexdigest()


def initialize(db: sqlite3.Connection) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS generated_exams (
            brain_id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            signature TEXT NOT NULL, questions TEXT NOT NULL, created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS exam_topic_history
            ON generated_exams(profile_id, topic_key, created_at DESC);
    """)


def record(db: sqlite3.Connection, session: Session) -> None:
    if not session.exam or len(session.exam.questions) != 10 or sum(q.max_score for q in session.exam.questions) != 50:
        return
    from . import memory

    key, _, _, _ = memory.topic_key(session.topic, session.subject, session.level)
    questions = [q.text for q in session.exam.questions]
    db.execute("INSERT OR IGNORE INTO generated_exams VALUES (?, ?, ?, ?, ?, ?)",
               (session.brain_id, session.profile_id, key, signature(questions),
                json.dumps(questions, ensure_ascii=False), session.created))


def previous(db: sqlite3.Connection, profile_id: str, key: str) -> dict:
    signatures = db.execute("""
        SELECT signature FROM generated_exams
        WHERE profile_id=? AND topic_key=? ORDER BY created_at DESC
    """, (profile_id, key)).fetchall()
    rows = db.execute("""
        SELECT questions FROM generated_exams
        WHERE profile_id=? AND topic_key=? ORDER BY created_at DESC LIMIT 3
    """, (profile_id, key)).fetchall()
    return {"signatures": {row["signature"] for row in signatures},
            "questions": [q for row in rows[:3] for q in json.loads(row["questions"])]}
