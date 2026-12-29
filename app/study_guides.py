"""Shared, optional study guides generated only from the curriculum catalogue.

Guides contain no learner data. A short database lease coalesces requests across
workers, and an expired lease can be reclaimed after a worker stops.
"""
from __future__ import annotations

import hashlib
import json
import logging
import time
from contextlib import closing
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import curriculum
from .llm import LLMError
from .models import Level, Subject

router = APIRouter()
log = logging.getLogger("gotit")
VERSION = "1"
LEASE_SECONDS = 180
ShortText = Annotated[str, Field(min_length=1, max_length=350)]


class Section(BaseModel):
    heading: Annotated[str, Field(min_length=1, max_length=100)]
    points: list[ShortText] = Field(min_length=1, max_length=6)


class WorkedExample(BaseModel):
    question: ShortText
    steps: list[ShortText] = Field(min_length=1, max_length=6)
    answer: ShortText


class CommonMistake(BaseModel):
    mistake: ShortText
    correction: ShortText


class StudyGuide(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=100)]
    sections: list[Section] = Field(min_length=2, max_length=5)
    worked_example: WorkedExample
    common_mistake: CommonMistake


INSTRUCTIONS = """Write an original, concise study guide for the supplied curriculum topic and objectives.
Use clear language appropriate to the stated level. Explain the key ideas in short sections.
Include one original worked example with steps and an answer, and one common mistake with its correction.
Check the example and its answer for consistency. Use your own wording and examples. Do not quote
textbooks, examination questions or other published material. Return only the requested structure."""


def initialize(db) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS study_guides (
        scope_key TEXT PRIMARY KEY, payload TEXT, lease_token TEXT, lease_until REAL, updated_at REAL NOT NULL
    )""")


def _scope(topic: str, subject: str, level: str) -> dict | None:
    match = curriculum.lookup(topic, subject, level)
    # Broad subject aliases and custom topics must never reach the model.
    if not match or match["subject"] != subject or match["level"] != level:
        return None
    return match


def _key(scope: dict) -> str:
    curriculum_content = json.dumps([scope.get("focus"), scope["objectives"]], ensure_ascii=False,
                                    separators=(",", ":"))
    digest = hashlib.sha256(curriculum_content.encode("utf-8")).hexdigest()
    return json.dumps([VERSION, scope["subject"], scope["level"], scope["topic"], digest],
                      ensure_ascii=False, separators=(",", ":"))


def _envelope(scope: dict, status: str, guide=None, cached=False) -> dict:
    return {"topic": scope["topic"], "subject": scope["subject"], "level": scope["level"],
            "source": scope.get("source"), "status": status, "guide": guide, "cached": cached}


def _state(scope: dict, row) -> dict:
    if row and row["payload"] is not None:
        return _envelope(scope, "ready", json.loads(row["payload"]), True)
    if row and row["lease_until"] and row["lease_until"] > time.time():
        return _envelope(scope, "generating")
    return _envelope(scope, "empty")


def read(scope: dict) -> dict:
    from . import memory

    with closing(memory.connect()) as db:
        row = db.execute("SELECT * FROM study_guides WHERE scope_key=?", (_key(scope),)).fetchone()
    return _state(scope, row)


def _reserve(scope: dict) -> tuple[dict, str | None]:
    from . import memory

    key, token = _key(scope), str(uuid4())
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM study_guides WHERE scope_key=?", (key,)).fetchone()
        state = _state(scope, row)
        if state["status"] != "empty":
            return state, None
        now = time.time()
        db.execute("""INSERT INTO study_guides(scope_key, payload, lease_token, lease_until, updated_at)
            VALUES (?, NULL, ?, ?, ?) ON CONFLICT(scope_key) DO UPDATE SET
            lease_token=excluded.lease_token, lease_until=excluded.lease_until, updated_at=excluded.updated_at""",
                   (key, token, now + LEASE_SECONDS, now))
    return _envelope(scope, "generating"), token


def _release(key: str, token: str) -> None:
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("DELETE FROM study_guides WHERE scope_key=? AND lease_token=? AND payload IS NULL", (key, token))


def generate(scope: dict, llm) -> dict:
    from . import memory

    state, token = _reserve(scope)
    if token is None:
        return state
    key = _key(scope)
    committed = False
    try:
        # The catalogue provides all content. No learner profile or notes are read.
        content = json.dumps({k: scope[k] for k in ("topic", "subject", "level", "focus", "objectives")}, ensure_ascii=False)
        output = llm.call("study_guide", INSTRUCTIONS, content, StudyGuide)
        guide = StudyGuide.model_validate(output).model_dump(mode="json")
        with closing(memory.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM study_guides WHERE scope_key=?", (key,)).fetchone()
            if not row or row["lease_token"] != token:
                return _state(scope, row)
            db.execute("""UPDATE study_guides SET payload=?, lease_token=NULL, lease_until=NULL, updated_at=?
                WHERE scope_key=? AND lease_token=?""", (json.dumps(guide, ensure_ascii=False), time.time(), key, token))
        committed = True
        return _envelope(scope, "ready", guide, False)
    finally:
        # Conditional cleanup is safe even if another worker has reclaimed the lease.
        if not committed:
            try:
                _release(key, token)
            except Exception:
                log.exception("Could not release study guide lease; it will expire")


@router.get("/api/study-guides")
def get_guide(topic: str = Query(min_length=3, max_length=80), subject: Subject = "other", level: Level = "standard"):
    scope = _scope(topic, subject, level)
    if not scope:
        return _envelope({"topic": topic, "subject": subject, "level": level}, "unsupported")
    return read(scope)


@router.post("/api/study-guides")
def create_guide(topic: str = Query(min_length=3, max_length=80), subject: Subject = "other", level: Level = "standard"):
    from . import main

    scope = _scope(topic, subject, level)
    if not scope:
        raise HTTPException(404, "This topic is not in the curriculum catalogue.")
    try:
        result = generate(scope, main.llm)
    except LLMError as exc:
        raise HTTPException(503, str(exc)) from exc
    return JSONResponse(result, status_code=202 if result["status"] == "generating" else 200)
