"""Optional learner practice grounded only in the current taught topic snapshot."""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from contextlib import closing

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, StrictBool

from .learner_check_prompt import LEARNER_CHECK
from .learner_checks import CheckOutput, GENERATION_LIFETIME, MAX_REFERENCE_CHARS, OptionIndex, validate
from .llm import LLMError
from .models import Level, Subject

router = APIRouter()
MAX_IDEAS = 40
MIN_IDEAS = 3
MIN_CHARS = 80
_VERSION = "topic-practice-v1"

# The source is a learner's own teaching, which can contain mistakes. Questions
# assess recall of that source, not the independent truth of its statements.
TOPIC_PRACTICE = LEARNER_CHECK.replace(
    "supplied course reference", "supplied active taught ideas"
).replace(
    "Do not use the learner's teaching notebook or introduce facts absent from the reference.",
    "These are the learner's taught ideas and may contain errors. Test recall of these notes, "
    "without presenting them as independently verified facts. Do not introduce facts absent from the source."
)


class GenerateRequest(BaseModel):
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    consent: StrictBool


class ScoreRequest(BaseModel):
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    answers: list[OptionIndex] = Field(min_length=5, max_length=5)
    attempt_id: uuid.UUID


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS topic_practice_checks (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, fingerprint TEXT NOT NULL,
            status TEXT NOT NULL, generation_id TEXT NOT NULL, started_at REAL NOT NULL, payload TEXT,
            PRIMARY KEY(bot_id, topic_key, fingerprint)
        );
        CREATE TABLE IF NOT EXISTS topic_practice_attempts (
            id TEXT PRIMARY KEY, bot_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            fingerprint TEXT NOT NULL, answers TEXT NOT NULL, score INTEGER NOT NULL,
            total INTEGER NOT NULL, completed_at REAL NOT NULL, attempt_number INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS topic_practice_attempt_lookup
            ON topic_practice_attempts(bot_id, topic_key, fingerprint, completed_at DESC, id DESC);
    """)
    # Early development builds stored a redundant copy of the source. Remove it
    # when opening such a database, before accepting new reservations.
    from . import storage

    if isinstance(db, storage.PostgresConnection):
        columns = {r["column_name"] for r in db.execute("""SELECT column_name FROM information_schema.columns
            WHERE table_schema=current_schema() AND table_name='topic_practice_checks'""")}
    else:
        columns = {r["name"] for r in db.execute("PRAGMA table_info(topic_practice_checks)")}
    if "source" in columns:
        db.execute("ALTER TABLE topic_practice_checks DROP COLUMN source")


def _snapshot(db, profile_id: str, key: str) -> tuple[str | None, str | None, str, int]:
    """Read the bounded current active ideas in the caller's transaction."""
    from . import topic_snapshots

    row = db.execute("""SELECT b.bot_id, t.snapshot FROM bots b
        JOIN topics t ON t.bot_id=b.bot_id WHERE b.profile_id=? AND t.topic_key=?""",
                     (profile_id, key)).fetchone()
    if not row:
        return None, None, "", 0
    notebook = topic_snapshots.read(db, row["bot_id"], key, row["snapshot"], notebook_only=True)["notebook"]
    selected, seen, size = [], set(), 0
    # Prefer recent ideas when the notebook exceeds the generation budget.
    for belief in reversed(notebook):
        if belief.get("origin") != "taught" or belief.get("status") != "active":
            continue
        text = belief.get("text", "").strip()
        normalized = " ".join(text.casefold().split())
        if not normalized or normalized in seen or size + len(text) + bool(selected) > MAX_REFERENCE_CHARS:
            continue
        selected.append((belief.get("id"), text))
        seen.add(normalized)
        size += len(text) + (1 if len(selected) > 1 else 0)
        if len(selected) == MAX_IDEAS:
            break
    selected.reverse()
    source = "\n".join(text for _, text in selected)
    fingerprint = hashlib.sha256(json.dumps([_VERSION, selected], ensure_ascii=False,
                                            separators=(",", ":")).encode("utf-8")).hexdigest()
    return row["bot_id"], fingerprint, source, len(selected)


def _lookup(db, bot: str, key: str, fingerprint: str):
    return db.execute("""SELECT * FROM topic_practice_checks
        WHERE bot_id=? AND topic_key=? AND fingerprint=?""", (bot, key, fingerprint)).fetchone()


def _public(db, bot, key, fingerprint, source, count) -> dict:
    available = count >= MIN_IDEAS and len(source) >= MIN_CHARS
    result = {"status": "missing" if available else "unavailable",
              "fingerprint": fingerprint if available else None,
              "source_chars": len(source), "idea_count": count,
              "max_source_chars": MAX_REFERENCE_CHARS, "max_ideas": MAX_IDEAS}
    if not available:
        return result
    row = _lookup(db, bot, key, fingerprint)
    if not row:
        return result
    if row["status"] == "generating":
        if time.time() - row["started_at"] < GENERATION_LIFETIME:
            result["status"] = "generating"
        return result
    if row["status"] == "ready":
        result["status"] = "ready"
        result["questions"] = [{"question": q["question"], "options": q["options"]}
                               for q in json.loads(row["payload"])["questions"]]
        latest = db.execute("""SELECT score, total, completed_at FROM topic_practice_attempts
            WHERE bot_id=? AND topic_key=? AND fingerprint=?
            ORDER BY completed_at DESC, id DESC LIMIT 1""", (bot, key, fingerprint)).fetchone()
        count = db.execute("""SELECT COUNT(*) FROM topic_practice_attempts
            WHERE bot_id=? AND topic_key=? AND fingerprint=?""", (bot, key, fingerprint)).fetchone()[0]
        result["progress"] = {"attempts": count, "latest": dict(latest) if latest else None}
    return result


def _key(topic, subject, level):
    from . import memory

    return memory.topic_key(topic, subject, level)[0]


@router.get("/api/profiles/{profile_id}/bot/topic-practice")
def get_practice(profile_id: str, topic: str = Query(min_length=3, max_length=80),
                 subject: Subject = ..., level: Level = ...):
    from . import memory

    key = _key(topic, subject, level)
    with closing(memory.connect()) as db:
        db.execute("BEGIN")
        return _public(db, *_snapshot_args(db, profile_id, key))


def _snapshot_args(db, profile_id, key):
    bot, fingerprint, source, count = _snapshot(db, profile_id, key)
    return bot, key, fingerprint, source, count


def _require_current(db, profile_id, key, fingerprint):
    bot, current, source, count = _snapshot(db, profile_id, key)
    if not bot or current != fingerprint or count < MIN_IDEAS or len(source) < MIN_CHARS:
        raise HTTPException(409, "The taught topic changed or is no longer available. Reload practice.")
    return bot, source, count


@router.post("/api/profiles/{profile_id}/bot/topic-practice")
def generate_practice(profile_id: str, body: GenerateRequest,
                      topic: str = Query(min_length=3, max_length=80), subject: Subject = ..., level: Level = ...):
    from . import main, memory, profile_data

    if not body.consent:
        raise HTTPException(422, "Explicit consent is required to send these taught ideas to the AI service.")
    key, generation = _key(topic, subject, level), uuid.uuid4().hex
    with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        bot, source, count = _require_current(db, profile_id, key, body.fingerprint)
        result = _public(db, bot, key, body.fingerprint, source, count)
        if result["status"] in ("ready", "generating"):
            return result
        db.execute("DELETE FROM topic_practice_checks WHERE bot_id=? AND topic_key=? AND fingerprint=?",
                   (bot, key, body.fingerprint))
        db.execute("""INSERT INTO topic_practice_checks
            (bot_id, topic_key, fingerprint, status, generation_id, started_at, payload)
            VALUES (?, ?, ?, 'generating', ?, ?, NULL)""",
                   (bot, key, body.fingerprint, generation, time.time()))
    try:
        output = main.llm.call("learner_check", TOPIC_PRACTICE, source, CheckOutput)
        validate(output, source)
    except Exception as exc:
        with closing(memory.connect()) as db, db:
            db.execute("DELETE FROM topic_practice_checks WHERE bot_id=? AND topic_key=? AND fingerprint=? AND generation_id=?",
                       (bot, key, body.fingerprint, generation))
        if isinstance(exc, LLMError):
            raise HTTPException(503, str(exc)) from exc
        if isinstance(exc, ValueError):
            raise HTTPException(502, "The AI returned invalid practice. Please try again.") from exc
        raise
    changed = False
    with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        current_bot, current, _, _ = _snapshot(db, profile_id, key)
        if current_bot != bot or current != body.fingerprint:
            db.execute("""DELETE FROM topic_practice_checks
                WHERE bot_id=? AND topic_key=? AND fingerprint=? AND generation_id=?""",
                       (bot, key, body.fingerprint, generation))
            changed = True
        else:
            updated = db.execute("""UPDATE topic_practice_checks SET status='ready', payload=?
                WHERE bot_id=? AND topic_key=? AND fingerprint=? AND generation_id=?""",
                                 (output.model_dump_json(), bot, key, body.fingerprint, generation)).rowcount
            if not updated:
                raise HTTPException(409, "This generation expired. Reload practice.")
            result = _public(db, bot, key, body.fingerprint, source, count)
    if changed:
        raise HTTPException(409, "The taught topic changed. Reload practice.")
    return result


@router.post("/api/profiles/{profile_id}/bot/topic-practice/score")
def score_practice(profile_id: str, body: ScoreRequest,
                   topic: str = Query(min_length=3, max_length=80), subject: Subject = ..., level: Level = ...):
    from . import memory

    key = _key(topic, subject, level)
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        bot, _, _ = _require_current(db, profile_id, key, body.fingerprint)
        row = _lookup(db, bot, key, body.fingerprint)
        if not row or row["status"] != "ready":
            raise HTTPException(404, "This practice is not ready.")
        answers = "".join(map(str, body.answers))
        previous = db.execute("SELECT * FROM topic_practice_attempts WHERE id=?", (str(body.attempt_id),)).fetchone()
        if previous and (previous["bot_id"] != bot or previous["topic_key"] != key
                         or previous["fingerprint"] != body.fingerprint or previous["answers"] != answers):
            raise HTTPException(409, "This attempt was already submitted with different answers.")
        questions = json.loads(row["payload"])["questions"]
        results = [{"correct": answer == q["correct_option"], "correct_option": q["correct_option"], "quote": q["quote"]}
                   for answer, q in zip(body.answers, questions)]
        score, total = sum(r["correct"] for r in results), len(results)
        if previous:
            completed_at, number = previous["completed_at"], previous["attempt_number"]
        else:
            number = 1 + db.execute("""SELECT COUNT(*) FROM topic_practice_attempts
                WHERE bot_id=? AND topic_key=? AND fingerprint=?""", (bot, key, body.fingerprint)).fetchone()[0]
            completed_at = time.time()
            db.execute("""INSERT INTO topic_practice_attempts
                (id, bot_id, topic_key, fingerprint, answers, score, total, completed_at, attempt_number)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                       (str(body.attempt_id), bot, key, body.fingerprint, answers, score, total, completed_at, number))
    return {"score": score, "total": total, "results": results, "attempts": number, "completed_at": completed_at}
