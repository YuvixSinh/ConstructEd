"""A small, deterministic fraction-addition diagnostic. No model calls.

Rules are hypotheses about answers, never claims about a learner. The original
answers and the plan selected from the first answer are stored unchanged.
"""
from contextlib import closing
from fractions import Fraction
from functools import lru_cache
from itertools import permutations
import json
from math import lcm
import re
import time
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter()
VERSION = "fraction-addition-v1"
FIRST = ("1/2", "1/3")
FOLLOWUPS = (("2/3", "1/4"), ("1/4", "2/5"), ("2/5", "1/2"), ("3/4", "1/6"),
             ("1/3", "2/7"), ("2/7", "3/5"))
ASSISTED = (("1/3", "1/4"), ("2/5", "1/6"), ("3/8", "2/3"))
RULES = {
    "correct_addition": ("adding after finding a common denominator", lambda a, b, c, d: Fraction(a, b) + Fraction(c, d)),
    "add_parts": ("adding the numerators and denominators", lambda a, b, c, d: Fraction(a + c, b + d)),
    "keep_left": ("adding numerators and keeping the first denominator", lambda a, b, c, d: Fraction(a + c, b)),
    "keep_right": ("adding numerators and keeping the second denominator", lambda a, b, c, d: Fraction(a + c, d)),
    "no_scaling": ("using a common denominator without scaling the numerators", lambda a, b, c, d: Fraction(a + c, lcm(b, d))),
    "multiply": ("multiplying the fractions", lambda a, b, c, d: Fraction(a * c, b * d)),
    "subtract": ("subtracting the second fraction", lambda a, b, c, d: Fraction(a, b) - Fraction(c, d)),
    "copy_left": ("copying the first fraction", lambda a, b, c, d: Fraction(a, b)),
    "copy_right": ("copying the second fraction", lambda a, b, c, d: Fraction(c, d)),
}


@lru_cache(maxsize=1)
def _first_questions():
    fractions = sorted({Fraction(n, d) for d in range(2, 10) for n in range(1, d)})
    return tuple((str(a), str(b)) for a, b in permutations(fractions, 2) if a.denominator != b.denominator)


def _choose_first(db, profile_id, attempt_id):
    recent = {tuple(json.loads(row["first_question"])[key] for key in ("left", "right"))
              for row in db.execute("""SELECT first_question FROM fraction_diagnostics
                  WHERE profile_id=? ORDER BY created_at DESC LIMIT 500""", (profile_id,))}
    pool = _first_questions()
    available = [pair for pair in pool if pair not in recent]
    # Once the finite bank has been exhausted, a repeat is possible.
    choices = available or pool
    return choices[attempt_id.int % len(choices)]


def _worked(question):
    a, b = Fraction(question["left"]), Fraction(question["right"])
    denominator = lcm(a.denominator, b.denominator)
    return {"denominator": denominator,
            "left": f"{a.numerator * (denominator // a.denominator)}/{denominator}",
            "right": f"{b.numerator * (denominator // b.denominator)}/{denominator}",
            "answer": str(a + b)}


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS fraction_diagnostics (
            profile_id TEXT NOT NULL, attempt_id TEXT NOT NULL, version TEXT NOT NULL,
            first_question TEXT NOT NULL, first_answer TEXT, plan TEXT, followup_answer TEXT,
            feedback TEXT, created_at REAL NOT NULL, completed_at REAL,
            PRIMARY KEY(profile_id, attempt_id)
        );
        CREATE TABLE IF NOT EXISTS fraction_diagnostic_assistance (
            profile_id TEXT NOT NULL, attempt_id TEXT NOT NULL, question TEXT NOT NULL,
            answer TEXT, result TEXT, created_at REAL NOT NULL, answered_at REAL,
            PRIMARY KEY(profile_id, attempt_id)
        );
        CREATE INDEX IF NOT EXISTS fraction_diagnostic_recent ON fraction_diagnostics(profile_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS fraction_diagnostic_history
            ON fraction_diagnostics(profile_id, created_at DESC, attempt_id DESC);
    """)


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _question(pair):
    return {"left": pair[0], "right": pair[1]}


def _predict(rule, question):
    left, right = (Fraction(s) for s in question)
    return RULES[rule][1](left.numerator, left.denominator, right.numerator, right.denominator)


def _parse(answer):
    # Unknown or non-fraction answers are retained as evidence and cause abstention.
    if not re.fullmatch(r"[+-]?\d{1,6}(?:\s*/\s*[+-]?\d{1,6})?", answer.strip()):
        return None
    try:
        parts = [int(p.strip()) for p in answer.split("/")]
        return Fraction(*parts) if len(parts) == 2 else Fraction(parts[0])
    except (ValueError, ZeroDivisionError):
        return None


def _plan(first, answer):
    observed = _parse(answer)
    candidates = [rule for rule in RULES if observed is not None and _predict(rule, first) == observed]
    followups = [pair for pair in FOLLOWUPS if pair != first]
    if not candidates:
        pair, reason = followups[0], "No known rule fits the first answer, so this is an ordinary practice question."
    else:
        # Maximise the number of distinct predictions, including correct addition.
        # Stable bank order breaks ties, so replay produces the same selection.
        comparisons = list(dict.fromkeys([*candidates, "correct_addition"]))
        pair = max(followups, key=lambda q: len({_predict(rule, q) for rule in comparisons}))
        reason = "This question separates as many remaining rule predictions as possible."
    return {"question": _question(pair), "candidates": candidates, "reason": reason,
            "predictions": {rule: str(_predict(rule, pair)) for rule in candidates}}


def _feedback(plan, answer):
    observed = _parse(answer)
    matching = [rule for rule in plan["candidates"] if observed is not None and _parse(plan["predictions"][rule]) == observed]
    rule = matching[0] if len(matching) == 1 else None
    if rule:
        label = RULES[rule][0]
        explanation = f"Both answers match the prediction for {label}. This is a possible pattern, not a diagnosis."
        classification = "supported"
        prediction = {"expected": plan["predictions"][rule], "observed": answer}
    else:
        classification, prediction = "not_enough_evidence", None
        explanation = ("No known rule fits both answers." if not matching else
                       "More than one rule fits both answers, so the pattern is unclear.")
    return {"classification": classification, "rule": rule, "explanation": explanation,
            "next_step": "Use equivalent fractions with a common denominator, then add the numerators.",
            "selection_reason": plan["reason"], "prediction": prediction}


def _row(db, profile, attempt):
    row = db.execute("SELECT * FROM fraction_diagnostics WHERE profile_id=? AND attempt_id=?", (profile, str(attempt))).fetchone()
    if not row:
        raise HTTPException(404, "This fractions diagnostic was not found.")
    return row


def _assistance(db, profile, attempt):
    return db.execute("SELECT * FROM fraction_diagnostic_assistance WHERE profile_id=? AND attempt_id=?",
                      (profile, str(attempt))).fetchone()


def _public(db, row):
    first = json.loads(row["first_question"])
    plan = json.loads(row["plan"]) if row["plan"] else None
    assistance = _assistance(db, row["profile_id"], row["attempt_id"])
    status = "complete" if row["feedback"] else "followup" if plan else "first"
    return {"id": row["attempt_id"], "status": status,
            "question": first if status == "first" else plan["question"] if status == "followup" else None,
            "first_question": first, "followup_question": plan["question"] if plan else None,
            "worked_examples": {"first": _worked(first), "followup": _worked(plan["question"])}
                if status == "complete" else None,
            "first_answer": row["first_answer"], "followup_answer": row["followup_answer"],
            "feedback": json.loads(row["feedback"]) if row["feedback"] else None,
            "assisted_question": json.loads(assistance["question"]) if assistance and not assistance["result"] else None,
            "assisted_answer": assistance["answer"] if assistance else None,
            "assisted_hint": "Write both fractions with a common denominator before adding." if assistance else None,
            "assisted_result": json.loads(assistance["result"]) if assistance and assistance["result"] else None}


class Create(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt_id: UUID


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: Literal["first", "followup", "assisted"]
    answer: str = Field(min_length=1, max_length=80)


@router.post("/api/profiles/{profile_id}/fraction-diagnostics")
def create(profile_id: str, body: Create):
    from . import memory
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("SELECT 1 FROM fraction_diagnostics WHERE profile_id=? AND attempt_id=?",
                              (profile_id, str(body.attempt_id))).fetchone()
        if existing:
            return _public(db, _row(db, profile_id, body.attempt_id))
        pair = _choose_first(db, profile_id, body.attempt_id)
        db.execute("""INSERT INTO fraction_diagnostics(profile_id, attempt_id, version, first_question, created_at)
            VALUES (?, ?, ?, ?, ?) ON CONFLICT(profile_id, attempt_id) DO NOTHING""",
                   (profile_id, str(body.attempt_id), VERSION, _json(_question(pair)), time.time()))
        return _public(db, _row(db, profile_id, body.attempt_id))


@router.get("/api/profiles/{profile_id}/fraction-diagnostics")
def history(profile_id: str, limit: int = Query(10, ge=1, le=50), before: UUID | None = None):
    from . import memory
    with closing(memory.connect()) as db:
        args = [profile_id]
        boundary = ""
        if before:
            cursor = _row(db, profile_id, before)
            boundary = " AND (created_at < ? OR (created_at = ? AND attempt_id < ?))"
            args.extend([cursor["created_at"], cursor["created_at"], str(before)])
        rows = db.execute("""SELECT attempt_id, created_at, first_question, plan, feedback
            FROM fraction_diagnostics WHERE profile_id=?""" + boundary +
            " ORDER BY created_at DESC, attempt_id DESC LIMIT ?", (*args, limit + 1)).fetchall()
        items = [{"id": row["attempt_id"], "created_at": row["created_at"],
                  "first_question": json.loads(row["first_question"]),
                  "status": "complete" if row["feedback"] else "followup" if row["plan"] else "first"}
                 for row in rows[:limit]]
        return {"items": items, "next_before": items[-1]["id"] if len(rows) > limit else None}


@router.get("/api/profiles/{profile_id}/fraction-diagnostics/{attempt_id}")
def get(profile_id: str, attempt_id: UUID):
    from . import memory
    with closing(memory.connect()) as db:
        db.execute("BEGIN")
        return _public(db, _row(db, profile_id, attempt_id))


@router.post("/api/profiles/{profile_id}/fraction-diagnostics/{attempt_id}/answer")
def answer(profile_id: str, attempt_id: UUID, body: Answer):
    from . import memory
    value = body.answer.strip()
    if not value:
        raise HTTPException(422, "Enter an answer or say that you are unsure.")
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _row(db, profile_id, attempt_id)
        existing = row["first_answer"] if body.stage == "first" else row["followup_answer"] if body.stage == "followup" else None
        assistance = _assistance(db, profile_id, attempt_id) if body.stage == "assisted" else None
        if assistance:
            existing = assistance["answer"]
        if existing is not None:
            if existing != value:
                raise HTTPException(409, "This stage already has a different saved answer.")
            return _public(db, row)
        if body.stage == "first":
            plan = _plan(tuple(json.loads(row["first_question"])[k] for k in ("left", "right")), value)
            db.execute("UPDATE fraction_diagnostics SET first_answer=?, plan=? WHERE profile_id=? AND attempt_id=?",
                       (value, _json(plan), profile_id, str(attempt_id)))
        elif body.stage == "followup":
            if not row["plan"]:
                raise HTTPException(409, "Answer the first question before the follow-up.")
            feedback = _feedback(json.loads(row["plan"]), value)
            db.execute("""UPDATE fraction_diagnostics SET followup_answer=?, feedback=?, completed_at=?
                WHERE profile_id=? AND attempt_id=?""", (value, _json(feedback), time.time(), profile_id, str(attempt_id)))
        else:
            if not assistance:
                raise HTTPException(409, "Start an assisted retry before answering it.")
            question = json.loads(assistance["question"])
            correct_answer = Fraction(question["left"]) + Fraction(question["right"])
            result = {"correct": _parse(value) == correct_answer,
                      "explanation": f"Using a common denominator gives {correct_answer}."}
            db.execute("""UPDATE fraction_diagnostic_assistance SET answer=?, result=?, answered_at=?
                WHERE profile_id=? AND attempt_id=?""", (value, _json(result), time.time(), profile_id, str(attempt_id)))
        return _public(db, _row(db, profile_id, attempt_id))


@router.post("/api/profiles/{profile_id}/fraction-diagnostics/{attempt_id}/assisted")
def assisted(profile_id: str, attempt_id: UUID):
    from . import memory
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _row(db, profile_id, attempt_id)
        if not row["feedback"]:
            raise HTTPException(409, "Complete the diagnostic before starting an assisted retry.")
        plan = json.loads(row["plan"])
        used = [json.loads(row["first_question"]), plan["question"]]
        pair = next(q for q in ASSISTED if _question(q) not in used)
        db.execute("""INSERT INTO fraction_diagnostic_assistance(profile_id, attempt_id, question, created_at)
            VALUES (?, ?, ?, ?) ON CONFLICT(profile_id, attempt_id) DO NOTHING""",
                   (profile_id, str(attempt_id), _json(_question(pair)), time.time()))
        return _public(db, row)
