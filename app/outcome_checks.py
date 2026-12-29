"""Three-stage learner checks using original, versioned question forms."""
from contextlib import closing
import base64
import binascii
import hashlib
import json
import math
import random
import time
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from . import curriculum, generated_outcomes, memory, outcome_bank
from .llm import LLMError
from .models import Level, Subject

router = APIRouter()
DELAY_SECONDS = 7 * 24 * 60 * 60
Stage = Literal["baseline", "immediate", "delayed"]
Method = Literal["get_it", "usual", "mixed"]


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS outcome_studies (
            profile_id TEXT NOT NULL, topic_id TEXT NOT NULL, bank_version TEXT NOT NULL,
            method TEXT NOT NULL, form_order TEXT NOT NULL, phase TEXT NOT NULL,
            started_at REAL NOT NULL, immediate_at REAL,
            PRIMARY KEY(profile_id, topic_id)
        );
        CREATE TABLE IF NOT EXISTS outcome_submissions (
            profile_id TEXT NOT NULL, topic_id TEXT NOT NULL, stage TEXT NOT NULL,
            submission_id TEXT NOT NULL, answers TEXT NOT NULL, score INTEGER NOT NULL,
            total INTEGER NOT NULL, completed_at REAL NOT NULL,
            PRIMARY KEY(profile_id, topic_id, stage), UNIQUE(profile_id, submission_id)
        );
        CREATE INDEX IF NOT EXISTS outcome_studies_recent
            ON outcome_studies(profile_id, started_at DESC, topic_id);
    """)


def now():
    return time.time()


def _generated_metadata(topic_id, scope):
    return {"id": topic_id, **{k: scope[k] for k in ("topic", "subject", "level")},
            "aliases": scope["aliases"], "source": scope.get("source"), "basis": "ai_checked",
            "questions_per_form": 3, "delay_days": 7}


def metadata(topic_id, db=None):
    if topic_id.startswith("generated-"):
        if db is None:
            with closing(memory.connect()) as connection:
                return metadata(topic_id, connection)
        row = generated_outcomes.row_for(db, topic_id)
        if not row or not row["payload"]:
            raise HTTPException(404, "This independent check was not found.")
        return _generated_metadata(topic_id, json.loads(row["scope"]))
    topic = outcome_bank.TOPICS.get(topic_id)
    if not topic:
        raise HTTPException(404, "This independent check was not found.")
    match = curriculum.lookup(topic["topic"], topic["subject"], topic["level"])
    aliases = list(dict.fromkeys([match["topic"], *match["aliases"]])) if match else []
    return {"id": topic_id, **topic, "aliases": aliases, "basis": "authored",
            "source": match.get("source") if match else None,
            "questions_per_form": outcome_bank.question_count(topic_id), "delay_days": 7}


@router.get("/api/outcome-checks/catalogue")
def catalogue():
    return {"topics": [metadata(key) for key in outcome_bank.TOPICS]}


@router.get("/api/outcome-checks/resolve")
def resolve(topic: str = Query(min_length=3, max_length=80), subject: Subject = "other", level: Level = "standard"):
    scope = generated_outcomes.scope_for(topic, subject, level)
    return generated_outcomes.resolve(scope) if scope else {"status": "unsupported"}


@router.post("/api/outcome-checks/prepare")
def prepare(topic: str = Query(min_length=3, max_length=80), subject: Subject = "other", level: Level = "standard"):
    from . import main

    scope = generated_outcomes.scope_for(topic, subject, level)
    if not scope:
        raise HTTPException(404, "This topic is not in the curriculum catalogue.")
    if not main.llm.available:
        raise HTTPException(503, "Question preparation is currently unavailable.")
    try:
        return generated_outcomes.generate(scope, main.llm)
    except (LLMError, ValueError) as exc:
        raise HTTPException(503, "The questions could not be checked. Please try again later.") from exc


def _questions(db, topic_id, form, version):
    if topic_id.startswith("generated-"):
        if version != generated_outcomes.VERSION:
            raise ValueError("Unknown generated outcome version.")
        return generated_outcomes.questions(db, topic_id, form)
    return outcome_bank.questions(topic_id, form, version)


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    method: Method


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_id: str = Field(min_length=1, max_length=12)
    option_index: StrictInt
    confidence: Literal["low", "medium", "high"] | None = None
    reason: str | None = Field(default=None, max_length=500)


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    submission_id: UUID
    stage: Stage
    answers: list[Answer] = Field(min_length=3, max_length=6)


def _study(db, profile_id, topic_id):
    return db.execute("SELECT * FROM outcome_studies WHERE profile_id=? AND topic_id=?",
                      (profile_id, topic_id)).fetchone()


def _phase(study, timestamp):
    if study["phase"] == "waiting" and timestamp >= study["immediate_at"] + DELAY_SECONDS:
        return "delayed"
    return study["phase"]


def _summary(db, study, timestamp, topic=None, rows=None):
    if rows is None:
        rows = db.execute("""SELECT stage, score, total, completed_at FROM outcome_submissions
            WHERE profile_id=? AND topic_id=?""",
                          (study["profile_id"], study["topic_id"])).fetchall()
    return {"topic": topic if topic is not None else metadata(study["topic_id"], db), "method": study["method"],
            "phase": _phase(study, timestamp), "started_at": study["started_at"],
            "due_at": study["immediate_at"] + DELAY_SECONDS if study["immediate_at"] else None,
            "scores": {r["stage"]: {"score": r["score"], "total": r["total"],
                                     "completed_at": r["completed_at"]} for r in rows}}


def _cursor(study):
    data = json.dumps([study["started_at"], study["topic_id"]], separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _read_cursor(cursor):
    try:
        raw = base64.b64decode(cursor + "=" * (-len(cursor) % 4), altchars=b"-_", validate=True)
        stamp, topic_id = json.loads(raw)
        if (type(stamp) not in (int, float) or not math.isfinite(stamp)
                or not isinstance(topic_id, str) or not 1 <= len(topic_id) <= 200):
            raise ValueError
        return float(stamp), topic_id
    except (ValueError, TypeError, OverflowError, binascii.Error) as exc:
        raise HTTPException(422, "Invalid learning-check cursor.") from exc


def page_summaries(db, profile_id, timestamp, limit=30, cursor=None):
    """Read one bounded page and batch its metadata and results."""
    limit = max(1, min(100, limit))
    where, args = "profile_id=?", [profile_id]
    if cursor is not None:
        stamp, topic_id = _read_cursor(cursor)
        where += " AND (started_at<? OR (started_at=? AND topic_id>?))"
        args.extend((stamp, stamp, topic_id))
    studies = db.execute(f"""SELECT * FROM outcome_studies WHERE {where}
        ORDER BY started_at DESC, topic_id LIMIT ?""", (*args, limit + 1)).fetchall()
    more = len(studies) > limit
    studies = studies[:limit]
    if not studies:
        return {"checks": [], "next_cursor": None}
    ids = [study["topic_id"] for study in studies]
    slots = ",".join("?" for _ in ids)
    scores = {ident: [] for ident in ids}
    for row in db.execute(f"""SELECT topic_id, stage, score, total, completed_at FROM outcome_submissions
        WHERE profile_id=? AND topic_id IN ({slots})""", (profile_id, *ids)):
        scores[row["topic_id"]].append(row)
    generated = [ident for ident in ids if ident.startswith("generated-")]
    topics = {}
    if generated:
        slots = ",".join("?" for _ in generated)
        for row in db.execute(f"""SELECT id, scope FROM outcome_generated_banks
            WHERE payload IS NOT NULL AND id IN ({slots})""", generated):
            topics[row["id"]] = _generated_metadata(row["id"], json.loads(row["scope"]))
    for ident in ids:
        if ident not in topics:
            topics[ident] = metadata(ident, db)
    return {"checks": [_summary(db, study, timestamp, topics[study["topic_id"]], scores[study["topic_id"]])
                       for study in studies], "next_cursor": _cursor(studies[-1]) if more else None}


def _view(db, profile_id, topic_id, timestamp):
    topic = metadata(topic_id, db)
    study = _study(db, profile_id, topic_id)
    if not study:
        return {"topic": topic, "phase": "not_started"}
    view = _summary(db, study, timestamp)
    order = json.loads(study["form_order"])
    stages = ("baseline", "immediate", "delayed")
    phase = view["phase"]
    if phase in stages:
        form = order[stages.index(phase)]
        view["questions"] = [{k: q[k] for k in ("id", "prompt", "options")}
                             for q in _questions(db, topic_id, form, study["bank_version"])]
    if phase == "complete":
        review = {}
        for stage, form in zip(stages, order):
            row = db.execute("""SELECT answers FROM outcome_submissions
                WHERE profile_id=? AND topic_id=? AND stage=?""", (profile_id, topic_id, stage)).fetchone()
            answers = json.loads(row["answers"])
            selected = {a["question_id"]: a for a in answers}
            review[stage] = [{**q, "selected_index": selected[q["id"]]["option_index"],
                              **{key: selected[q["id"]][key] for key in ("confidence", "reason")
                                 if selected[q["id"]].get(key)}}
                             for q in _questions(db, topic_id, form, study["bank_version"])]
        view["review"] = review
    return view


@router.get("/api/profiles/{profile_id}/outcome-checks")
def list_checks(profile_id: str, limit: int = Query(30, ge=1, le=100), cursor: str | None = Query(None, max_length=500)):
    with closing(memory.connect()) as db:
        db.execute("BEGIN")
        return page_summaries(db, profile_id, now(), limit, cursor)


@router.get("/api/profiles/{profile_id}/outcome-checks/{topic_id}")
def get_check(profile_id: str, topic_id: str):
    with closing(memory.connect()) as db:
        db.execute("BEGIN")
        return _view(db, profile_id, topic_id, now())


@router.post("/api/profiles/{profile_id}/outcome-checks/{topic_id}/start")
def start(profile_id: str, topic_id: str, body: Start):
    metadata(topic_id)
    seed = hashlib.sha256(f"{profile_id}:{topic_id}".encode()).digest()
    order = list(outcome_bank.FORMS)
    random.Random(seed).shuffle(order)
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        study = _study(db, profile_id, topic_id)
        if study and study["method"] != body.method:
            raise HTTPException(409, "A check already exists for this topic with a different study method.")
        if not study:
            version = generated_outcomes.VERSION if topic_id.startswith("generated-") else outcome_bank.VERSION
            db.execute("""INSERT INTO outcome_studies
                (profile_id, topic_id, bank_version, method, form_order, phase, started_at)
                VALUES (?, ?, ?, ?, ?, 'baseline', ?)""",
                       (profile_id, topic_id, version, body.method, json.dumps(order), now()))
        return _view(db, profile_id, topic_id, now())


@router.post("/api/profiles/{profile_id}/outcome-checks/{topic_id}/begin-immediate")
def begin_immediate(profile_id: str, topic_id: str):
    metadata(topic_id)
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        study = _study(db, profile_id, topic_id)
        if not study or study["phase"] == "baseline":
            raise HTTPException(409, "Complete the baseline before starting the immediate check.")
        if study["phase"] == "study":
            db.execute("""UPDATE outcome_studies SET phase='immediate'
                WHERE profile_id=? AND topic_id=?""", (profile_id, topic_id))
        return _view(db, profile_id, topic_id, now())


@router.post("/api/profiles/{profile_id}/outcome-checks/{topic_id}/submit")
def submit(profile_id: str, topic_id: str, body: Submission):
    metadata(topic_id)
    # Keep legacy submission payloads identical when reflections are skipped.
    # Reflections are stored with the attempt and never enter the scoring rule.
    answers = []
    for answer in body.answers:
        item = {"question_id": answer.question_id, "option_index": answer.option_index}
        if answer.confidence:
            item["confidence"] = answer.confidence
        if answer.reason and answer.reason.strip():
            item["reason"] = answer.reason.strip()
        answers.append(item)
    answers.sort(key=lambda a: a["question_id"])
    payload = json.dumps(answers, sort_keys=True, separators=(",", ":"))
    submission_id = str(body.submission_id)
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute("""SELECT topic_id, stage, answers FROM outcome_submissions
            WHERE profile_id=? AND submission_id=?""", (profile_id, submission_id)).fetchone()
        if prior:
            if (prior["topic_id"], prior["stage"], prior["answers"]) != (topic_id, body.stage, payload):
                raise HTTPException(409, "This submission identifier has already been used.")
            return _view(db, profile_id, topic_id, now())
        study = _study(db, profile_id, topic_id)
        timestamp = now()
        if not study or _phase(study, timestamp) != body.stage:
            raise HTTPException(409, "This check is not ready for that submission. Refresh its status.")
        stage_index = ("baseline", "immediate", "delayed").index(body.stage)
        form = json.loads(study["form_order"])[stage_index]
        questions = _questions(db, topic_id, form, study["bank_version"])
        selected = {a["question_id"]: a["option_index"] for a in answers}
        if (len(selected) != len(questions) or set(selected) != {q["id"] for q in questions}
                or any(not 0 <= selected[q["id"]] < len(q["options"]) for q in questions)):
            raise HTTPException(422, "Provide one valid answer for each question.")
        score = sum(selected[q["id"]] == q["correct_index"] for q in questions)
        db.execute("""INSERT INTO outcome_submissions VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                   (profile_id, topic_id, body.stage, submission_id, payload, score, len(questions), timestamp))
        phase = {"baseline": "study", "immediate": "waiting", "delayed": "complete"}[body.stage]
        if body.stage == "immediate":
            db.execute("""UPDATE outcome_studies SET phase=?, immediate_at=?
                WHERE profile_id=? AND topic_id=?""", (phase, timestamp, profile_id, topic_id))
        else:
            db.execute("""UPDATE outcome_studies SET phase=?
                WHERE profile_id=? AND topic_id=?""", (phase, profile_id, topic_id))
        return _view(db, profile_id, topic_id, timestamp)
