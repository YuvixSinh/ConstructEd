"""Read-only learner progress across saved topics, recall, practice and bot checks.

The memory and lesson stores can be separate SQLite files or PostgreSQL schemas.
Only bounded lists of keys and events cross the store boundary. Practice scores
refer to the taught snapshot used for each attempt and can span revisions.
"""
from __future__ import annotations

import time
from contextlib import closing

from fastapi import APIRouter, Query

router = APIRouter()


def initialize(db) -> None:
    """Indexes for the profile-wide recent activity queries in the memory store."""
    db.executescript("""
        CREATE INDEX IF NOT EXISTS learning_topics_recent ON topics(bot_id, updated_at DESC, topic_key);
        CREATE INDEX IF NOT EXISTS learning_review_recent ON review_attempts(bot_id, reviewed_at DESC, id DESC);
        CREATE INDEX IF NOT EXISTS learning_practice_recent ON topic_practice_attempts(bot_id, completed_at DESC, id DESC);
        CREATE INDEX IF NOT EXISTS learning_practice_topic ON topic_practice_attempts(bot_id, topic_key, completed_at DESC, id DESC);
        CREATE INDEX IF NOT EXISTS learning_review_topic ON review_attempts(bot_id, topic_key, reviewed_at DESC, id DESC);
    """)


def _identity(key: str, metadata: dict) -> dict:
    if key in metadata:
        return {k: metadata[key][k] for k in ("topic_key", "topic", "subject", "level")}
    parts = key.split(":", 2)
    subject, level, topic = parts if len(parts) == 3 else ("other", "standard", key)
    return {"topic_key": key, "topic": topic, "subject": subject, "level": level}


def _latest_selected(db, table, owner, owner_id, stamp, keys):
    """Read the latest attempt and count for each selected topic using its index.

    The table and column names come from fixed call sites. A small key list
    avoids ranking every historical attempt with a window function.
    """
    if not keys:
        return []
    values = ",".join("(?)" for _ in keys)
    columns = {"topic_practice_attempts": "a.topic_key, a.score, a.total, a.completed_at",
               "review_attempts": "a.topic_key, a.rating, a.reviewed_at"}[table]
    return db.execute(f"""WITH selected(topic_key) AS (VALUES {values})
        SELECT {columns}, (SELECT COUNT(*) FROM {table} n WHERE n.{owner}=? AND n.topic_key=k.topic_key) AS attempts
        FROM selected k JOIN {table} a ON a.id=(SELECT l.id FROM {table} l
            WHERE l.{owner}=? AND l.topic_key=k.topic_key ORDER BY l.{stamp} DESC, l.id DESC LIMIT 1)
        """, (*keys, owner_id, owner_id)).fetchall()


def overview(profile_id: str, limit: int = 20, recent: int = 10, now: float | None = None) -> dict:
    """Build an overview without loading notebook text or calling a model.

    Topic ordering uses the most recent recorded activity. Review ratings are
    learner self-assessments, practice marks are answers to generated questions
    on taught notes, and bot marks are the bot's completed knowledge checks.
    """
    from . import authored_practice, belief_evidence, brains, memory, outcome_checks, progress

    limit, recent = max(1, min(50, limit)), max(1, min(30, recent))
    now = time.time() if now is None else now
    with closing(memory.connect()) as db, closing(brains.connect()) as scores:
        db.execute("BEGIN")
        scores.execute("BEGIN")
        bot = db.execute("SELECT bot_id FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
        bot_id = bot["bot_id"] if bot else None
        score_summary = progress.totals(scores, profile_id)
        summary = {"saved_topics": 0, "reviews_due": 0, "reviews_completed": 0,
                   "practice_attempts": 0, "practiced_topics": 0,
                   "worked_practice_attempts": 0, "worked_practice_topics": 0,
                   "bot_assessed_topics": score_summary["topics"], "bot_points": score_summary["points"]}
        outcome_page = outcome_checks.page_summaries(db, profile_id, now, limit=20)
        belief_followups = belief_evidence.scheduled_followups(db, profile_id, now, limit=20)
        candidates: dict[str, float] = {}
        events = []
        worked, worked_metadata = {}, {}
        counts = db.execute("""SELECT COUNT(*) AS attempts, COUNT(DISTINCT topic_id) AS topics
            FROM authored_practice_attempts WHERE profile_id=?""", (profile_id,)).fetchone()
        summary.update(worked_practice_attempts=counts["attempts"], worked_practice_topics=counts["topics"])
        bank_topics = {topic["id"]: topic for topic in authored_practice.bank()["topics"]}

        def worked_key(ident):
            topic = bank_topics.get(ident)
            if not topic:
                return None
            key, name, subject, level = memory.topic_key(topic.get("topic", topic["title"]),
                                                         topic.get("subject", "maths"), topic.get("level_key", "challenge"))
            worked_metadata[key] = {"topic_key": key, "topic": name, "subject": subject, "level": level}
            return key

        for row in db.execute("""WITH counts AS (
            SELECT topic_id, COUNT(*) AS attempts FROM authored_practice_attempts
            WHERE profile_id=? GROUP BY topic_id)
            SELECT a.topic_id, a.score, a.total, a.completed_at, c.attempts FROM counts c
            CROSS JOIN authored_practice_attempts a WHERE a.profile_id=? AND a.attempt_id=(
                SELECT l.attempt_id FROM authored_practice_attempts l WHERE l.profile_id=? AND l.topic_id=c.topic_id
                ORDER BY l.completed_at DESC, l.attempt_id DESC LIMIT 1)
            ORDER BY a.completed_at DESC, c.topic_id LIMIT ?""", (profile_id, profile_id, profile_id, limit + 1)):
            key = worked_key(row["topic_id"])
            if key:
                worked[key] = {"attempts": row["attempts"], "latest": {
                    "score": row["score"], "total": row["total"], "completed_at": row["completed_at"]}}
        for row in db.execute("""SELECT topic_id, score, total, completed_at FROM authored_practice_attempts
            WHERE profile_id=? ORDER BY completed_at DESC, attempt_id DESC LIMIT ?""", (profile_id, recent)):
            key = worked_key(row["topic_id"])
            if key:
                events.append({"kind": "worked_practice", "topic_key": key, "score": row["score"],
                               "total": row["total"], "at": row["completed_at"]})

        def candidate(key, stamp):
            candidates[key] = max(candidates.get(key, float("-inf")), stamp)

        for key, result in worked.items():
            candidate(key, result["latest"]["completed_at"])

        next_review = None
        if bot_id:
            summary["saved_topics"] = db.execute("SELECT COUNT(*) FROM topics WHERE bot_id=?", (bot_id,)).fetchone()[0]
            summary["reviews_due"] = db.execute("SELECT COUNT(*) FROM review_schedule WHERE bot_id=? AND due_at<=?",
                                                (bot_id, now)).fetchone()[0]
            summary["reviews_completed"] = db.execute("SELECT COUNT(*) FROM review_attempts WHERE bot_id=?", (bot_id,)).fetchone()[0]
            practice_counts = db.execute("""SELECT COUNT(*) AS attempts, COUNT(DISTINCT topic_key) AS topics
                FROM topic_practice_attempts WHERE bot_id=?""", (bot_id,)).fetchone()
            summary.update(practice_attempts=practice_counts["attempts"], practiced_topics=practice_counts["topics"])
            for row in db.execute("""SELECT topic_key, updated_at FROM topics WHERE bot_id=?
                ORDER BY updated_at DESC, topic_key LIMIT ?""", (bot_id, max(limit + 1, recent))):
                candidate(row["topic_key"], row["updated_at"])
                events.append({"kind": "teaching", "topic_key": row["topic_key"], "at": row["updated_at"]})
            for table, column in (("topic_practice_attempts", "completed_at"), ("review_attempts", "reviewed_at")):
                for row in db.execute(f"""SELECT topic_key, MAX({column}) AS last_at FROM {table}
                    WHERE bot_id=? GROUP BY topic_key ORDER BY last_at DESC, topic_key LIMIT ?""", (bot_id, limit + 1)):
                    candidate(row["topic_key"], row["last_at"])
            for row in db.execute("""SELECT topic_key, score, total, completed_at AS at FROM topic_practice_attempts
                WHERE bot_id=? ORDER BY completed_at DESC, id DESC LIMIT ?""", (bot_id, recent)):
                events.append({"kind": "learner_practice", **dict(row)})
            for row in db.execute("""SELECT topic_key, rating, reviewed_at AS at FROM review_attempts
                WHERE bot_id=? ORDER BY reviewed_at DESC, id DESC LIMIT ?""", (bot_id, recent)):
                events.append({"kind": "self_rated_review", **dict(row)})
            row = db.execute("""SELECT r.topic_key, r.due_at, t.topic, t.subject, t.level FROM review_schedule r
                JOIN topics t ON t.bot_id=r.bot_id AND t.topic_key=r.topic_key WHERE r.bot_id=?
                ORDER BY r.due_at, r.topic_key LIMIT 1""", (bot_id,)).fetchone()
            if row:
                next_review = {**dict(row), "due": row["due_at"] <= now}

        for row in scores.execute("""SELECT topic_key, topic, subject, level, score, total, updated_at AS at
            FROM topic_scores WHERE profile_id=? ORDER BY updated_at DESC, topic_key LIMIT ?""",
                                  (profile_id, max(limit + 1, recent))):
            candidate(row["topic_key"], row["at"])
            events.append({"kind": "bot_assessment", "topic_key": row["topic_key"], "score": row["score"],
                           "total": row["total"], "at": row["at"]})

        selected = sorted(candidates, key=lambda key: (-candidates[key], key))[:limit]
        # A topic can rank highly through recent teaching even when its worked
        # practice is older than the bounded list of recent worked topics.
        missing_worked = {}
        for ident in bank_topics:
            key = worked_key(ident)
            if key in selected and key not in worked:
                missing_worked[ident] = key
        if missing_worked:
            slots = ",".join("?" for _ in missing_worked)
            for row in db.execute(f"""WITH counts AS (
                SELECT topic_id, COUNT(*) AS attempts FROM authored_practice_attempts
                WHERE profile_id=? AND topic_id IN ({slots}) GROUP BY topic_id)
                SELECT a.topic_id, a.score, a.total, a.completed_at, c.attempts FROM counts c
                CROSS JOIN authored_practice_attempts a WHERE a.profile_id=? AND a.attempt_id=(
                    SELECT l.attempt_id FROM authored_practice_attempts l WHERE l.profile_id=? AND l.topic_id=c.topic_id
                    ORDER BY l.completed_at DESC, l.attempt_id DESC LIMIT 1)""",
                                  (profile_id, *missing_worked, profile_id, profile_id)):
                worked[missing_worked[row["topic_id"]]] = {"attempts": row["attempts"], "latest": {
                    "score": row["score"], "total": row["total"], "completed_at": row["completed_at"]}}
        events.sort(key=lambda event: (-event["at"], event["kind"], event["topic_key"]))
        events = events[:recent]
        keys = set(selected) | {event["topic_key"] for event in events}
        metadata, taught_at, practice, reviews, assessments = dict(worked_metadata), {}, {}, {}, {}
        if keys:
            keys = sorted(keys)
            slots = ",".join("?" for _ in keys)
            for row in scores.execute(f"""SELECT topic_key, topic, subject, level, score, total, updated_at
                FROM topic_scores WHERE profile_id=? AND topic_key IN ({slots})""", (profile_id, *keys)):
                metadata[row["topic_key"]] = dict(row)
                assessments[row["topic_key"]] = {"best_score": row["score"], "total": row["total"], "at": row["updated_at"]}
            if bot_id:
                for row in db.execute(f"""SELECT topic_key, topic, subject, level, updated_at FROM topics
                    WHERE bot_id=? AND topic_key IN ({slots})""", (bot_id, *keys)):
                    metadata[row["topic_key"]] = dict(row)
                    taught_at[row["topic_key"]] = row["updated_at"]
                for row in _latest_selected(db, "topic_practice_attempts", "bot_id", bot_id, "completed_at", keys):
                    practice[row["topic_key"]] = {"attempts": row["attempts"], "latest": {
                        "score": row["score"], "total": row["total"], "completed_at": row["completed_at"]}}
                for row in _latest_selected(db, "review_attempts", "bot_id", bot_id, "reviewed_at", keys):
                    reviews[row["topic_key"]] = {"attempts": row["attempts"], "last_rating": row["rating"],
                                                 "reviewed_at": row["reviewed_at"]}
                for row in db.execute(f"""SELECT topic_key, due_at FROM review_schedule
                    WHERE bot_id=? AND topic_key IN ({slots})""", (bot_id, *keys)):
                    reviews.setdefault(row["topic_key"], {"attempts": 0, "last_rating": None, "reviewed_at": None})
                    reviews[row["topic_key"]].update(due_at=row["due_at"], due=row["due_at"] <= now)

        topics = []
        for key in selected:
            topics.append({**_identity(key, metadata), "last_activity_at": candidates[key],
                           "taught_at": taught_at.get(key),
                           "practice": practice.get(key), "worked_practice": worked.get(key), "review": reviews.get(key),
                           "bot_assessment": assessments.get(key)})
        for event in events:
            event.update(_identity(event["topic_key"], metadata))
        return {"summary": summary, "topics": topics, "activity": events, "next_review": next_review,
                "belief_followups": belief_followups,
                "outcome_checks": outcome_page["checks"], "outcome_next_cursor": outcome_page["next_cursor"],
                "has_more": len(candidates) > limit}


@router.get("/api/profiles/{profile_id}/learning-progress")
def get_progress(profile_id: str, limit: int = Query(20, ge=1, le=50), recent: int = Query(10, ge=1, le=30)):
    return overview(profile_id, limit, recent)
