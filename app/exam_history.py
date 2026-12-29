"""Track generated assessment signatures and recent question text by topic."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import unicodedata

from .models import Exam, Session


def signature(questions: list[str]) -> str:
    normalized = sorted(" ".join(q.casefold().split()) for q in questions)
    return hashlib.sha256(json.dumps(normalized, ensure_ascii=False).encode()).hexdigest()


def question_hash(question: str) -> str:
    """Identify exact repeats despite case, spacing and final punctuation."""
    text = " ".join(unicodedata.normalize("NFKC", question).casefold().split()).rstrip(".?! ")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _index_questions(db, brain_id: str, profile_id: str, key: str, questions: list[str]) -> None:
    db.executemany("INSERT OR IGNORE INTO exam_question_index VALUES (?, ?, ?, ?)",
                   ((brain_id, profile_id, key, question_hash(q)) for q in questions))


def initialize(db: sqlite3.Connection) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS generated_exams (
            brain_id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            signature TEXT NOT NULL, questions TEXT NOT NULL, created_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS exam_topic_history
            ON generated_exams(profile_id, topic_key, created_at DESC);
        CREATE TABLE IF NOT EXISTS exam_question_index (
            brain_id TEXT NOT NULL, profile_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            question_hash TEXT NOT NULL, PRIMARY KEY(brain_id, question_hash)
        );
        CREATE INDEX IF NOT EXISTS exam_question_history
            ON exam_question_index(profile_id, topic_key, question_hash);
    """)
    # Index older saved assessments once, without changing their question text.
    rows = db.execute("""SELECT e.brain_id, e.profile_id, e.topic_key, e.questions FROM generated_exams e
        WHERE NOT EXISTS (SELECT 1 FROM exam_question_index i WHERE i.brain_id=e.brain_id)""")
    while batch := rows.fetchmany(100):
        for row in batch:
            _index_questions(db, row["brain_id"], row["profile_id"], row["topic_key"], json.loads(row["questions"]))


def record(db: sqlite3.Connection, session: Session) -> None:
    if not session.exam:
        return
    if db.execute("SELECT 1 FROM generated_exams WHERE brain_id=?", (session.brain_id,)).fetchone():
        if not session.initial_exam or db.execute("SELECT 1 FROM generated_exams WHERE brain_id=?",
                                                 (session.brain_id + ":final",)).fetchone():
            return
    from . import memory

    key, _, _, _ = memory.topic_key(session.topic, session.subject, session.level)
    if session.initial_exam:
        _record_exam(db, session, key, session.initial_exam, session.brain_id, session.created)
        _record_exam(db, session, key, session.exam, session.brain_id + ":final", session.created + 0.000001)
    else:
        # Legacy sessions used one paper for both sittings.
        _record_exam(db, session, key, session.exam, session.brain_id, session.created)


def _record_exam(db, session: Session, key: str, exam: Exam | None, ident: str, created: float) -> None:
    if not exam or len(exam.questions) != 10 or sum(q.max_score for q in exam.questions) != 50:
        return
    if db.execute("SELECT 1 FROM generated_exams WHERE brain_id=?", (ident,)).fetchone():
        return
    questions = [q.text for q in exam.questions]
    db.execute("INSERT OR IGNORE INTO generated_exams VALUES (?, ?, ?, ?, ?, ?)",
               (ident, session.profile_id, key, signature(questions), json.dumps(questions, ensure_ascii=False), created))
    _index_questions(db, ident, session.profile_id, key, questions)


def previous(db: sqlite3.Connection, profile_id: str, key: str, bounded=False) -> dict:
    limit = "LIMIT 3" if bounded else ""
    signatures = db.execute(f"""
        SELECT signature FROM generated_exams
        WHERE profile_id=? AND topic_key=? ORDER BY created_at DESC, brain_id DESC {limit}
    """, (profile_id, key)).fetchall()
    rows = db.execute("""
        SELECT questions FROM generated_exams
        WHERE profile_id=? AND topic_key=? ORDER BY created_at DESC, brain_id DESC LIMIT 3
    """, (profile_id, key)).fetchall()
    recent = [q for row in rows for q in json.loads(row["questions"])]
    if bounded:
        # Older questions stay in the index and are checked when a candidate arrives.
        hashes = {question_hash(q) for q in recent}
    else:
        hashes = {row["question_hash"] for row in db.execute("""SELECT DISTINCT question_hash
            FROM exam_question_index WHERE profile_id=? AND topic_key=?""", (profile_id, key))}
    result = {"signatures": {row["signature"] for row in signatures},
              "question_hashes": hashes, "questions": recent}
    if bounded:
        result["history_scope"] = (profile_id, key)
    return result


def contains_questions(db, profile_id: str, key: str, questions: list[str]) -> bool:
    """Check candidate hashes against the entire history in one indexed query."""
    hashes = [question_hash(q) for q in questions]
    if not hashes:
        return False
    slots = ",".join("?" for _ in hashes)
    return bool(db.execute(f"""SELECT 1 FROM exam_question_index
        WHERE profile_id=? AND topic_key=? AND question_hash IN ({slots}) LIMIT 1""",
                           (profile_id, key, *hashes)).fetchone())
