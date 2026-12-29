"""Optional curriculum-only learner checks, shared and versioned after review.

The second model pass solves the questions without seeing the proposed keys.
Both passes may use the same provider and can make the same mistakes.
"""
from contextlib import closing
import hashlib
import json
import logging
import random
import time
from typing import Annotated
from uuid import uuid4

from pydantic import BaseModel, Field, StrictInt

from . import curriculum
from .llm import LLMError

VERSION = "generated-v1"
LEASE_SECONDS = 300
log = logging.getLogger("gotit")
Text = Annotated[str, Field(min_length=1, max_length=350)]


class Question(BaseModel):
    prompt: Text
    options: list[Text] = Field(min_length=3, max_length=3)
    correct_index: StrictInt = Field(ge=0, le=2)
    explanation: Text


class Draft(BaseModel):
    questions: list[Question] = Field(min_length=9, max_length=9)


class Solution(BaseModel):
    correct_index: StrictInt = Field(ge=0, le=2)
    ambiguous: bool


class Verification(BaseModel):
    answers: list[Solution] = Field(min_length=9, max_length=9)


WRITE = """Write nine original multiple-choice questions for the supplied UK curriculum scope.
Make three forms of three questions each. Each form covers the same three distinct
skills in the same order, using different examples and wording. Match the stated
level. Each question has exactly one correct option and two plausible incorrect
options. Give a concise explanation. Check calculations and facts carefully.
Use self-contained original examples. Do not copy exam questions or passages."""
SOLVE = """Solve each question independently using the question and options only.
Return the correct option index in the supplied order. Mark ambiguous true if
there is no single defensible answer, the question lacks information, or you
cannot confidently solve it."""


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS outcome_generated_banks (
        id TEXT PRIMARY KEY, scope TEXT NOT NULL, payload TEXT,
        lease_token TEXT, lease_until REAL, updated_at REAL NOT NULL
    )""")


def scope_for(topic, subject, level):
    return curriculum.lookup(topic, subject, level)


def bank_id(scope):
    content = [VERSION, *(scope[k] for k in ("topic", "subject", "level", "focus", "objectives"))]
    raw = json.dumps(content, ensure_ascii=False, separators=(",", ":")).encode()
    return "generated-" + hashlib.sha256(raw).hexdigest()


def row_for(db, ident):
    return db.execute("SELECT * FROM outcome_generated_banks WHERE id=?", (ident,)).fetchone()


def state(scope, row):
    if row and row["payload"]:
        status = "ready"
    elif row and row["lease_until"] and row["lease_until"] > time.time():
        status = "generating"
    else:
        status = "prepare"
    return {"status": status, "id": bank_id(scope), "topic": scope["topic"],
            "subject": scope["subject"], "level": scope["level"], "source": scope.get("source")}


def resolve(scope):
    from . import memory

    with closing(memory.connect()) as db:
        return state(scope, row_for(db, bank_id(scope)))


def validated_questions(draft, verification):
    draft = Draft.model_validate(draft)
    verification = Verification.model_validate(verification)
    prompts = [" ".join(q.prompt.casefold().split()) for q in draft.questions]
    if len(set(prompts)) != 9:
        raise ValueError("Questions must be distinct.")
    for question, answer in zip(draft.questions, verification.answers):
        choices = [" ".join(o.casefold().split()) for o in question.options]
        if len(set(choices)) != 3 or answer.ambiguous or answer.correct_index != question.correct_index:
            raise ValueError("A question could not be independently checked.")
    return draft.model_dump()["questions"]


def shuffle_choices(ident, questions):
    result = []
    for index, question in enumerate(questions):
        order = list(range(3))
        random.Random(f"{ident}:{index}").shuffle(order)
        result.append({**question, "options": [question["options"][i] for i in order],
                       "correct_index": order.index(question["correct_index"])})
    return result


def generate(scope, llm):
    from . import memory

    ident, token = bank_id(scope), str(uuid4())
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = row_for(db, ident)
        current = state(scope, row)
        if current["status"] != "prepare":
            return current
        stamp = time.time()
        db.execute("""INSERT INTO outcome_generated_banks
            (id, scope, lease_token, lease_until, updated_at) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET lease_token=excluded.lease_token,
                lease_until=excluded.lease_until, updated_at=excluded.updated_at""",
                   (ident, json.dumps(scope, ensure_ascii=False), token, stamp + LEASE_SECONDS, stamp))
    committed = False
    try:
        content = json.dumps({k: scope[k] for k in ("topic", "subject", "level", "focus", "objectives")},
                             ensure_ascii=False)
        draft = Draft.model_validate(llm.call("outcome_draft", WRITE, content, Draft))
        blind = json.dumps([q.model_dump(include={"prompt", "options"}) for q in draft.questions], ensure_ascii=False)
        verification = llm.call("outcome_verify", SOLVE, blind, Verification)
        questions = shuffle_choices(ident, validated_questions(draft, verification))
        with closing(memory.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = row_for(db, ident)
            if not row or row["lease_token"] != token:
                return state(scope, row)
            db.execute("""UPDATE outcome_generated_banks SET payload=?, lease_token=NULL,
                lease_until=NULL, updated_at=? WHERE id=? AND lease_token=?""",
                       (json.dumps(questions, ensure_ascii=False), time.time(), ident, token))
        committed = True
        return {**state(scope, {"payload": "ready"}), "status": "ready"}
    finally:
        if not committed:
            try:
                with closing(memory.connect()) as db, db:
                    db.execute("""DELETE FROM outcome_generated_banks
                        WHERE id=? AND lease_token=? AND payload IS NULL""", (ident, token))
            except Exception:
                log.exception("Could not release outcome bank lease")


def questions(db, ident, form):
    from .outcome_bank import FORMS

    row = row_for(db, ident)
    if not row or not row["payload"]:
        raise ValueError("The saved outcome bank is unavailable.")
    items = json.loads(row["payload"])
    start = FORMS.index(form) * 3
    return [{"id": f"{form}{i + 1}", **item} for i, item in enumerate(items[start:start + 3])]
