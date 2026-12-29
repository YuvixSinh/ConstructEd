"""Optional, locally cached learner checks grounded in a selected course reference."""
from __future__ import annotations

import json
import time
import uuid
from contextlib import closing
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, StrictBool, StrictInt

from .learner_check_prompt import LEARNER_CHECK
from .llm import LLMError

router = APIRouter()
MAX_REFERENCE_CHARS = 12000
GENERATION_LIFETIME = 300

OptionIndex = Annotated[StrictInt, Field(ge=0, le=3)]


class Question(BaseModel):
    question: str = Field(min_length=8, max_length=300)
    options: list[Annotated[str, Field(min_length=1, max_length=180)]] = Field(min_length=4, max_length=4)
    correct_option: OptionIndex
    quote: str = Field(min_length=12, max_length=180)


class CheckOutput(BaseModel):
    questions: list[Question] = Field(min_length=5, max_length=5)


class GenerateRequest(BaseModel):
    version: int = Field(ge=1)
    consent: StrictBool


class ScoreRequest(BaseModel):
    version: int = Field(ge=1)
    answers: list[OptionIndex] = Field(min_length=5, max_length=5)
    attempt_id: uuid.UUID = Field(default_factory=uuid.uuid4)


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS learner_checks (
            material_id TEXT NOT NULL, version INTEGER NOT NULL, bot_id TEXT NOT NULL,
            title TEXT NOT NULL, source TEXT NOT NULL, status TEXT NOT NULL,
            generation_id TEXT NOT NULL, started_at REAL NOT NULL, payload TEXT,
            PRIMARY KEY(material_id, version)
        );
        CREATE INDEX IF NOT EXISTS learner_check_bot ON learner_checks(bot_id);
        CREATE TABLE IF NOT EXISTS learner_check_attempts (
            id TEXT PRIMARY KEY, material_id TEXT NOT NULL, version INTEGER NOT NULL,
            score INTEGER NOT NULL, total INTEGER NOT NULL, completed_at REAL NOT NULL, answers TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS learner_attempt_version
            ON learner_check_attempts(material_id, version, completed_at DESC);
    """)


def validate(output: CheckOutput, source: str) -> None:
    seen = set()
    for q in output.questions:
        question = " ".join(q.question.casefold().split())
        options = {" ".join(o.casefold().split()) for o in q.options}
        if (not question or question in seen or len(options) != 4 or "" in options
                or q.quote not in source):
            raise ValueError("The generated check has duplicate questions or options, or an unsupported quote.")
        seen.add(question)


def _public(row, db) -> dict:
    result = {"material_id": row["material_id"], "version": row["version"], "title": row["title"],
              "status": row["status"], "source_chars": len(row["source"]),
              "max_source_chars": MAX_REFERENCE_CHARS}
    if row["status"] == "ready":
        result["questions"] = [{"question": q["question"], "options": q["options"]}
                               for q in json.loads(row["payload"])["questions"]]
        latest = db.execute("""SELECT score, total, completed_at FROM learner_check_attempts
            WHERE material_id=? AND version=? ORDER BY completed_at DESC, id DESC LIMIT 1""",
                            (row["material_id"], row["version"])).fetchone()
        count = db.execute("SELECT COUNT(*) FROM learner_check_attempts WHERE material_id=? AND version=?",
                           (row["material_id"], row["version"])).fetchone()[0]
        result["progress"] = {"attempts": count, "latest": dict(latest) if latest else None}
    return result


def _lookup(db, ident: str, version: int):
    return db.execute("SELECT * FROM learner_checks WHERE material_id=? AND version=?", (ident, version)).fetchone()


@router.get("/api/profiles/{profile_id}/bot/materials/{ident}/learner-check")
def get_check(profile_id: str, ident: str, version: int | None = Query(None, ge=1)):
    from . import materials, memory

    with closing(memory.connect()) as db:
        material = materials._owned(db, profile_id, ident)
        version = version or material["version"]
        row = _lookup(db, ident, version)
        if row and (row["status"] == "ready" or time.time() - row["started_at"] < GENERATION_LIFETIME):
            return _public(row, db)
        if row:
            if version != material["version"]:
                raise HTTPException(404, "No completed check exists for that reference version.")
            # A crashed worker may leave a reservation behind. A new explicit
            # request can reclaim it without a background provider call.
            return {"status": "missing", "material_id": ident, "version": version, "title": row["title"],
                    "source_chars": len(row["source"]), "max_source_chars": MAX_REFERENCE_CHARS}
        if version != material["version"]:
            raise HTTPException(404, "No check exists for that reference version.")
        return {"status": "missing", "material_id": ident, "version": version, "title": material["title"],
                "source_chars": len(material["body"]), "max_source_chars": MAX_REFERENCE_CHARS}


@router.post("/api/profiles/{profile_id}/bot/materials/{ident}/learner-check")
def generate_check(profile_id: str, ident: str, body: GenerateRequest):
    from . import main, materials, memory, profile_data

    if not body.consent:
        raise HTTPException(422, "Explicit consent is required to send this reference to the AI service.")
    generation_id = uuid.uuid4().hex
    # Reserve the version before calling the provider. A second process sees
    # the reservation and cannot start a duplicate generation.
    with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        material = materials._owned(db, profile_id, ident)
        if material["version"] != body.version:
            raise HTTPException(409, "The reference changed. Reload it before generating a check.")
        existing = _lookup(db, ident, body.version)
        if existing and existing["status"] == "ready":
            return _public(existing, db)
        if existing and time.time() - existing["started_at"] < GENERATION_LIFETIME:
            return _public(existing, db)
        source = material["body"]
        if not 40 <= len(source) <= MAX_REFERENCE_CHARS:
            raise HTTPException(422, "Choose a reference between 40 and 12,000 characters for a learner check.")
        if existing:
            db.execute("DELETE FROM learner_checks WHERE material_id=? AND version=?", (ident, body.version))
        db.execute("""INSERT INTO learner_checks(material_id, version, bot_id, title, source, status,
            generation_id, started_at, payload) VALUES (?, ?, ?, ?, ?, 'generating', ?, ?, NULL)""",
                   (ident, body.version, material["bot_id"], material["title"], source, generation_id, time.time()))
    try:
        output = main.llm.call("learner_check", LEARNER_CHECK, source, CheckOutput)
        validate(output, source)
    except (LLMError, ValueError) as exc:
        with closing(memory.connect()) as db, db:
            db.execute("DELETE FROM learner_checks WHERE material_id=? AND version=? AND generation_id=?",
                       (ident, body.version, generation_id))
        if isinstance(exc, LLMError):
            raise HTTPException(503, str(exc)) from exc
        raise HTTPException(502, "The AI returned an invalid check. Please try again.") from exc
    except Exception:
        with closing(memory.connect()) as db, db:
            db.execute("DELETE FROM learner_checks WHERE material_id=? AND version=? AND generation_id=?",
                       (ident, body.version, generation_id))
        raise
    with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
        updated = db.execute("""UPDATE learner_checks SET status='ready', payload=?
            WHERE material_id=? AND version=? AND generation_id=?""",
                             (output.model_dump_json(), ident, body.version, generation_id)).rowcount
        if not updated:
            raise HTTPException(409, "The reference was removed or this generation expired.")
        return _public(_lookup(db, ident, body.version), db)


@router.post("/api/profiles/{profile_id}/bot/materials/{ident}/learner-check/score")
def score_check(profile_id: str, ident: str, body: ScoreRequest):
    from . import materials, memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        materials._owned(db, profile_id, ident)
        row = _lookup(db, ident, body.version)
        if not row or row["status"] != "ready":
            raise HTTPException(404, "This learner check is not ready.")
        questions = json.loads(row["payload"])["questions"]
        results = [{"correct": answer == q["correct_option"], "correct_option": q["correct_option"], "quote": q["quote"]}
                   for answer, q in zip(body.answers, questions)]
        score, total = sum(r["correct"] for r in results), len(results)
        answers = "".join(map(str, body.answers))
        previous = db.execute("SELECT material_id, version, answers, completed_at FROM learner_check_attempts WHERE id=?",
                              (str(body.attempt_id),)).fetchone()
        if previous and (previous["material_id"] != ident or previous["version"] != body.version or previous["answers"] != answers):
            raise HTTPException(409, "This attempt was already submitted with different answers.")
        completed_at = previous["completed_at"] if previous else time.time()
        if not previous:
            db.execute("INSERT INTO learner_check_attempts VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (str(body.attempt_id), ident, body.version, score, total, completed_at, answers))
        count = db.execute("SELECT COUNT(*) FROM learner_check_attempts WHERE material_id=? AND version=?",
                           (ident, body.version)).fetchone()[0]
    return {"score": score, "total": total, "results": results, "attempts": count, "completed_at": completed_at}
