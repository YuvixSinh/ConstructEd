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
    db.executescript("""
        CREATE INDEX IF NOT EXISTS score_profile_recent ON topic_scores(profile_id, updated_at DESC, topic_key);
        CREATE TABLE IF NOT EXISTS leaderboard_totals (
            profile_id TEXT NOT NULL, scope TEXT NOT NULL, points INTEGER NOT NULL,
            topics_completed INTEGER NOT NULL, best_score INTEGER NOT NULL, topic TEXT NOT NULL,
            level TEXT NOT NULL, updated_at REAL NOT NULL, PRIMARY KEY(profile_id, scope)
        );
        CREATE INDEX IF NOT EXISTS leaderboard_rank ON leaderboard_totals(scope, points DESC, updated_at DESC, profile_id);
        CREATE TABLE IF NOT EXISTS progress_migrations (name TEXT PRIMARY KEY);
    """)
    if not db.execute("SELECT 1 FROM progress_migrations WHERE name='totals-v1'").fetchone():
        for scope in ("all", "foundation", "standard", "challenge"):
            where = "" if scope == "all" else "WHERE level=?"
            args = () if scope == "all" else (scope,)
            rows = db.execute(f"""SELECT profile_id, SUM(score) AS points, COUNT(*) AS topics, MAX(score) AS best
                FROM topic_scores {where} GROUP BY profile_id""", args).fetchall()
            for row in rows:
                recent = db.execute(f"""SELECT topic, level, updated_at FROM topic_scores
                    WHERE profile_id=? {'AND level=?' if scope != 'all' else ''}
                    ORDER BY updated_at DESC, topic_key LIMIT 1""", (row["profile_id"], *args)).fetchone()
                db.execute("INSERT OR IGNORE INTO leaderboard_totals VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                           (row["profile_id"], scope, row["points"], row["topics"], row["best"],
                            recent["topic"], recent["level"], recent["updated_at"]))
        db.execute("INSERT OR IGNORE INTO progress_migrations VALUES ('totals-v1')")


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
    if s.initial_exam:
        from .exam_history import question_hash

        initial = s.initial_exam
        if (not s.before or len(initial.questions) != 10 or len(s.before.marks) != 10
                or {q.id for q in initial.questions} != {m.question_id for m in s.before.marks}
                or initial.topic != s.exam.topic or initial.focus != s.exam.focus
                or initial.covers != s.exam.covers or initial.assumed_skills != s.exam.assumed_skills
                or {question_hash(q.text) for q in initial.questions} & {question_hash(q.text) for q in questions}):
            return False
    return (all(len(q.mark_points) == 5 and all(p.strip() for p in q.mark_points)
                and len({" ".join(p.casefold().split()) for p in q.mark_points}) == 5 for q in questions)
            and all(m.max_score == 5 and 0 <= m.score <= 5 for m in marks))


def rows(db: sqlite3.Connection, profile_id: str) -> list[dict]:
    return [dict(row) for row in db.execute("""
        SELECT topic, subject, level, score AS best_score, total, updated_at
        FROM topic_scores WHERE profile_id=? ORDER BY updated_at DESC, topic_key LIMIT 100
    """, (profile_id,))]


def totals(db: sqlite3.Connection, profile_id: str) -> dict:
    row = db.execute("SELECT points, topics_completed AS topics FROM leaderboard_totals WHERE profile_id=? AND scope='all'",
                     (profile_id,)).fetchone()
    return dict(row) if row else {"points": 0, "topics": 0}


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
        for scope in ("all", level):
            db.execute("""INSERT INTO leaderboard_totals VALUES (?, ?, ?, 1, ?, ?, ?, ?)
                ON CONFLICT(profile_id, scope) DO UPDATE SET
                    points=leaderboard_totals.points + ?, topics_completed=leaderboard_totals.topics_completed + ?,
                    best_score=MAX(leaderboard_totals.best_score, excluded.best_score), topic=excluded.topic,
                    level=excluded.level, updated_at=excluded.updated_at""",
                (s.profile_id, scope, score, score, topic, level, now, score - previous_best, int(previous is None)))
    total = totals(db, s.profile_id)
    s.progression = Progression(previous_best=previous_best, best_score=max(previous_best, score),
                                points_gained=max(0, score - previous_best), points=total["points"],
                                topics_completed=total["topics"])
