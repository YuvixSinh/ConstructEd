"""Original, locally marked practice questions and durable learner attempts."""
from __future__ import annotations

import json
import re
import time
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StrictInt

router = APIRouter()
DATA_DIR = Path(__file__).parent / "data"
BANK_PATHS = tuple(DATA_DIR / name for name in (
    "authored_practice.json", "authored_fractions.json", "authored_linear_equations.json"))


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS authored_practice_attempts (
            profile_id TEXT NOT NULL, attempt_id TEXT NOT NULL, topic_id TEXT NOT NULL,
            answers TEXT NOT NULL, result TEXT NOT NULL, score INTEGER NOT NULL,
            total INTEGER NOT NULL, completed_at REAL NOT NULL,
            PRIMARY KEY(profile_id, attempt_id)
        );
        CREATE INDEX IF NOT EXISTS authored_practice_recent
            ON authored_practice_attempts(profile_id, topic_id, completed_at DESC, attempt_id DESC);
        CREATE INDEX IF NOT EXISTS authored_practice_profile_recent
            ON authored_practice_attempts(profile_id, completed_at DESC, attempt_id DESC);
    """)


@lru_cache(maxsize=1)
def bank() -> dict:
    topics, sources, ids = [], {}, set()
    for path in BANK_PATHS:
        with path.open(encoding="utf-8") as stream:
            content = json.load(stream)
        if content["version"] != 1:
            raise ValueError(f"Unsupported authored practice bank version: {path.name}")
        local_sources = content.get("sources", [])
        for source in local_sources:
            sources[source["url"]] = source
        for topic in content["topics"]:
            if topic["id"] in ids:
                raise ValueError(f"Duplicate authored practice topic: {topic['id']}")
            ids.add(topic["id"])
            topics.append({**topic, "source_urls": topic.get("source_urls", [s["url"] for s in local_sources])})
    return {"version": 1, "topics": topics, "sources": list(sources.values())}


def _topic(topic_id: str) -> dict:
    for topic in bank()["topics"]:
        if topic["id"] == topic_id:
            return topic
    raise HTTPException(404, "This practice topic was not found.")


def _section_id(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def _sections(topic: dict) -> list[dict]:
    sections = {}
    for question in topic["questions"]:
        title = question.get("section")
        if title:
            ident = _section_id(title)
            if ident not in sections:
                sections[ident] = {"id": ident, "title": title, "question_count": 0}
            sections[ident]["question_count"] += 1
    return list(sections.values())


def _questions(topic: dict, section_id: str | None) -> list[dict]:
    if section_id is None:
        return topic["questions"]
    if section_id not in {section["id"] for section in _sections(topic)}:
        raise HTTPException(404, "This practice section was not found.")
    return [q for q in topic["questions"] if q.get("section") and _section_id(q["section"]) == section_id]


@lru_cache(maxsize=128)
def _curriculum_aliases(topic: str, subject: str, level: str) -> tuple[str, ...]:
    from . import curriculum

    match = curriculum.lookup(topic, subject, level)
    return tuple(match["aliases"]) if match else ()


def _metadata(topic: dict) -> dict:
    subject, level = topic.get("subject", "maths"), topic.get("level_key", "challenge")
    name = topic.get("topic", topic["title"])
    aliases = list(dict.fromkeys([*topic.get("aliases", []), *_curriculum_aliases(name, subject, level)]))
    return {"id": topic["id"], "title": topic["title"], "topic": topic.get("topic", topic["title"]),
            "subject": subject, "level": level, "aliases": aliases,
            "level_label": topic["level"], "question_count": len(topic["questions"]), "sections": _sections(topic)}


@router.get("/api/authored-practice/catalogue")
def catalogue():
    return {"topics": [_metadata(topic) for topic in bank()["topics"]]}


@router.get("/api/authored-practice/{topic_id}")
def questions(topic_id: str, section: str | None = Query(None, max_length=80)):
    topic = _topic(topic_id)
    sources = bank().get("sources", [])
    if "source_urls" in topic:
        sources = [source for source in sources if source.get("url") in topic["source_urls"]]
    return {**_metadata(topic), "section_id": section, "sources": sources, "questions": [
        {key: question[key] for key in ("id", "prompt", "options")} for question in _questions(topic, section)]}


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_id: str = Field(min_length=1, max_length=80)
    option_index: Annotated[StrictInt, Field(ge=0, le=15)]


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt_id: UUID
    section_id: str | None = Field(None, min_length=1, max_length=80)
    answers: list[Answer] = Field(min_length=1, max_length=100)


@router.post("/api/profiles/{profile_id}/authored-practice/{topic_id}/attempts")
def submit(profile_id: str, topic_id: str, body: Submission):
    from . import memory

    answers = {answer.question_id: answer.option_index for answer in body.answers}
    if len(answers) != len(body.answers):
        raise HTTPException(422, "Answer each question once.")
    encoded = json.dumps({"section_id": body.section_id, "answers": answers}, ensure_ascii=False,
                         sort_keys=True, separators=(",", ":"))
    attempt_id = str(body.attempt_id)
    # One transaction coordinates concurrent retries on both supported stores.
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("""SELECT topic_id, answers, result FROM authored_practice_attempts
            WHERE profile_id=? AND attempt_id=?""", (profile_id, attempt_id)).fetchone()
        if existing:
            if existing["topic_id"] != topic_id or existing["answers"] != encoded:
                raise HTTPException(409, "This attempt ID was already used for different answers.")
            return json.loads(existing["result"])
        topic = _topic(topic_id)
        questions = _questions(topic, body.section_id)
        if set(answers) != {q["id"] for q in questions}:
            raise HTTPException(422, "Answer every question in this practice set.")
        if any(answers[q["id"]] >= len(q["options"]) for q in questions):
            raise HTTPException(422, "An answer is outside the available options.")
        results = [{"question_id": q["id"], "correct": answers[q["id"]] == q["correct_index"],
                    "correct_index": q["correct_index"], "explanation": q["explanation"]} for q in questions]
        result = {"attempt_id": attempt_id, "topic_id": topic_id, "section_id": body.section_id,
                  "score": sum(r["correct"] for r in results),
                  "total": len(results), "completed_at": time.time(), "results": results}
        db.execute("INSERT INTO authored_practice_attempts VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (profile_id, attempt_id, topic_id, encoded, json.dumps(result, ensure_ascii=False),
                    result["score"], result["total"], result["completed_at"]))
    return result


@router.get("/api/profiles/{profile_id}/authored-practice/{topic_id}/attempts")
def attempts(profile_id: str, topic_id: str, limit: int = Query(20, ge=1, le=50)):
    from . import memory

    _topic(topic_id)
    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT attempt_id, topic_id, score, total, completed_at, result
            FROM authored_practice_attempts WHERE profile_id=? AND topic_id=?
            ORDER BY completed_at DESC, attempt_id DESC LIMIT ?""", (profile_id, topic_id, limit))
        return {"attempts": [{**{k: row[k] for k in ("attempt_id", "topic_id", "score", "total", "completed_at")},
                               "section_id": json.loads(row["result"])["section_id"]} for row in rows]}


@router.get("/api/profiles/{profile_id}/authored-practice/{topic_id}/attempts/{attempt_id}")
def attempt_result(profile_id: str, topic_id: str, attempt_id: UUID):
    from . import memory

    with closing(memory.connect()) as db:
        row = db.execute("""SELECT result FROM authored_practice_attempts
            WHERE profile_id=? AND topic_id=? AND attempt_id=?""", (profile_id, topic_id, str(attempt_id))).fetchone()
    if not row:
        raise HTTPException(404, "This practice attempt was not found.")
    return json.loads(row["result"])


@router.get("/api/profiles/{profile_id}/authored-practice/{topic_id}/attempts/{attempt_id}/review")
def attempt_review(profile_id: str, topic_id: str, attempt_id: UUID):
    """Return the saved answers and marking for a learner's own attempt."""
    from . import memory

    with closing(memory.connect()) as db:
        row = db.execute("""SELECT answers, result FROM authored_practice_attempts
            WHERE profile_id=? AND topic_id=? AND attempt_id=?""",
                         (profile_id, topic_id, str(attempt_id))).fetchone()
    if not row:
        raise HTTPException(404, "This practice attempt was not found.")
    return {"result": json.loads(row["result"]), "answers": json.loads(row["answers"])["answers"]}
