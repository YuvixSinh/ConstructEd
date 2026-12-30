"""Trace taught beliefs to their saved turns and practise a specific revision."""
from __future__ import annotations

import hashlib
import json
import time
from contextlib import closing
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from .llm import LLMError
from .models import Level, Subject

router = APIRouter()
LEASE_SECONDS = 180
FOLLOWUP_DELAY = 7 * 86400
Text = Annotated[str, Field(min_length=1, max_length=600)]


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS belief_repair_checks (
            profile_id TEXT NOT NULL, attempt_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            belief_id TEXT NOT NULL, fingerprint TEXT NOT NULL, belief_text TEXT NOT NULL,
            status TEXT NOT NULL, token TEXT, lease_until REAL, question TEXT, answer TEXT,
            feedback TEXT, created_at REAL NOT NULL, answered_at REAL,
            PRIMARY KEY(profile_id, attempt_id)
        );
        CREATE INDEX IF NOT EXISTS belief_repair_history ON belief_repair_checks
            (profile_id, topic_key, belief_id, created_at DESC, attempt_id DESC);
        CREATE TABLE IF NOT EXISTS belief_repair_followups (
            profile_id TEXT NOT NULL, parent_id TEXT NOT NULL, child_id TEXT NOT NULL,
            PRIMARY KEY(profile_id, parent_id), UNIQUE(profile_id, child_id)
        );
        CREATE INDEX IF NOT EXISTS belief_repair_due ON belief_repair_checks(profile_id, status, answered_at);
        CREATE INDEX IF NOT EXISTS belief_node_lookup ON nodes(bot_id, topic_key, belief_id);
    """)


def _key(topic, subject, level):
    from . import memory
    return memory.topic_key(topic, subject, level)


def _belief(db, profile_id, key, belief_id):
    from . import topic_snapshots
    from .models import Belief, Message

    row = db.execute("""SELECT t.bot_id, t.snapshot FROM topics t JOIN bots b ON b.bot_id=t.bot_id
        WHERE b.profile_id=? AND t.topic_key=?""", (profile_id, key)).fetchone()
    if not row:
        raise HTTPException(404, "This taught topic was not found.")
    saved = topic_snapshots.read(db, row["bot_id"], key, row["snapshot"])
    beliefs = [Belief.model_validate(b) for b in saved["notebook"]]
    belief = next((b for b in beliefs if b.id == belief_id and b.origin == "taught"), None)
    if not belief:
        raise HTTPException(404, "This taught idea was not found.")
    return belief, [Message.model_validate(m) for m in saved["messages"]]


def fingerprint(belief) -> str:
    return hashlib.sha256(belief.model_dump_json().encode("utf-8")).hexdigest()


def _original(session, message):
    if not session:
        return None
    candidates = [m for m in session.messages[session.round_start_messages:]
                  if m.role == "teacher" and m.lesson_id in (None, session.brain_id)]
    same = [m for m in candidates if m.text == message.text and m.has_drawing == message.has_drawing
            and m.drawing_description == message.drawing_description]
    exact = [m for m in same if m.id == message.id]
    return exact[0] if len(exact) == 1 else same[0] if len(same) == 1 else None


def _source(profile_id, change, messages, sessions):
    from . import brains

    message = messages.get(change.message_id)
    if not message or not message.lesson_id or message.role != "teacher":
        return None
    if message.lesson_id not in sessions:
        sessions[message.lesson_id] = brains.load(message.lesson_id, profile_id)
    original = _original(sessions[message.lesson_id], message)
    if not original:
        return None
    quote = None
    if not change.from_drawing and original.text:
        quote = change.quote if change.quote and change.quote in original.text else original.text[:400]
    return {"brain_id": message.lesson_id, "message_id": original.id, "quote": quote,
            "kind": "drawing" if change.from_drawing else "message"}


@router.get("/api/profiles/{profile_id}/bot/belief-evidence/{belief_id}")
def evidence(profile_id: str, belief_id: str, topic: str = Query(min_length=3, max_length=80),
             subject: Subject = ..., level: Level = ..., before: int | None = Query(None, ge=0)):
    from . import memory

    key, topic, subject, level = _key(topic, subject, level)
    with closing(memory.connect()) as db:
        belief, messages = _belief(db, profile_id, key, belief_id)
    end = min(before if before is not None else len(belief.history), len(belief.history))
    start = max(0, end - 30)
    by_id, sessions = {m.id: m for m in messages}, {}
    changes = [{"op": h.op, "before": h.before, "after": h.after, "evidence_type": h.evidence_type,
                "source": _source(profile_id, h, by_id, sessions)} for h in reversed(belief.history[start:end])]
    return {"topic": topic, "subject": subject, "level": level, "belief": {
        "id": belief.id, "text": belief.text, "status": belief.status, "confidence": belief.confidence,
        "replaced_by": belief.replaced_by, "fingerprint": fingerprint(belief)},
        "changes": changes, "next_before": start if start else None}


@router.get("/api/profiles/{profile_id}/bot/belief-turns/{brain_id}/{message_id}")
def turn(profile_id: str, brain_id: str, message_id: str):
    from . import brains

    session = brains.load(brain_id, profile_id)
    if session:
        message = next((m for m in session.messages[session.round_start_messages:]
                        if m.id == message_id and m.role == "teacher" and m.lesson_id in (None, brain_id)), None)
        if message:
            return {"brain_id": brain_id, "message_id": message_id, "topic": session.topic,
                    "text": message.text, "drawing_png": message.drawing_png,
                    "drawing_description": message.drawing_description}
    raise HTTPException(404, "This original teaching turn is unavailable.")


class RepairRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt_id: UUID
    fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    consent: StrictBool
    followup_of: UUID | None = None


class RepairQuestion(BaseModel):
    prompt: Text
    expected_answer: Text
    criteria: list[Text] = Field(min_length=2, max_length=5)


class RepairAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str = Field(min_length=1, max_length=2000)


class RepairFeedback(BaseModel):
    classification: Literal["supported", "not_enough_evidence", "needs_review"]
    explanation: Text
    next_step: Text
    evidence_quote: Text | None = None


class InterpretationCorrection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    correction_id: UUID
    text: str = Field(min_length=1, max_length=600)


def checked_feedback(feedback: RepairFeedback, answer: str) -> dict:
    """Keep only excerpts that occur verbatim in the learner's saved answer."""
    result = feedback.model_dump()
    quote = result.get("evidence_quote")
    if quote and quote not in answer:
        quote = None
    result["evidence_quote"] = quote
    if not quote and result["classification"] != "not_enough_evidence":
        result.update(classification="not_enough_evidence",
                      explanation="No exact supporting excerpt could be identified.",
                      next_step="Explain the rule and how you used it in this example.")
    return result


QUESTION_INSTRUCTIONS = """Write one fresh, short question that tests application of the specified idea
in a new example. The learner's belief may be incorrect. Use the topic and appropriate subject knowledge
to write a factually sound question, expected answer and distinct criteria. Do not reveal the answer in
the question. Avoid assumptions about the learner's understanding. Return the requested structure."""
MARK_INSTRUCTIONS = """Review the learner's answer against the supplied question, expected answer and criteria.
Use supported only when the answer demonstrates the relevant reasoning. Use not_enough_evidence for
brief, ambiguous or incomplete answers and needs_review for conflicting or potentially incorrect reasoning.
Copy a short exact excerpt from the learner's answer into evidence_quote when it supports the
classification. Use null when no excerpt supports a judgement. Explain which evidence supports
the feedback and suggest a focused next step. Do not diagnose a
misconception or claim mastery from one answer. Return the requested structure."""


def _public(row, db=None):
    question = json.loads(row["question"]) if row["question"] else None
    status = row["status"]
    if status in ("generating", "marking") and (row["lease_until"] or 0) <= time.time():
        status = "expired" if status == "generating" else "ready"
    result = {"attempt_id": row["attempt_id"], "fingerprint": row["fingerprint"], "belief_text": row["belief_text"],
            "status": status, "created_at": row["created_at"], "answered_at": row["answered_at"],
            "question": {"prompt": question["prompt"]} if question else None, "answer": row["answer"] if status == "answered" else None,
            "feedback": json.loads(row["feedback"]) if row["feedback"] else None,
            "expected_answer": question["expected_answer"] if question and row["status"] == "answered" else None}
    if db is not None:
        link = db.execute("""SELECT parent_id, child_id FROM belief_repair_followups
            WHERE profile_id=? AND (parent_id=? OR child_id=?)""", (row["profile_id"], row["attempt_id"], row["attempt_id"])).fetchone()
        parent = link["parent_id"] if link and link["child_id"] == row["attempt_id"] else None
        child = link["child_id"] if link and link["parent_id"] == row["attempt_id"] else None
        result.update(followup_of=parent, followup_id=child,
                      followup_due_at=row["answered_at"] + FOLLOWUP_DELAY if status == "answered" and not parent else None)
    return result


def _row(db, profile_id, attempt_id):
    return db.execute("SELECT * FROM belief_repair_checks WHERE profile_id=? AND attempt_id=?",
                      (profile_id, str(attempt_id))).fetchone()


def scheduled_followups(db, profile_id, cutoff, subject=None, limit=20):
    """Find the latest unfinished follow-up per still-current taught idea.

    Compare saved text with the current graph before offering a follow-up.
    The exact belief fingerprint is checked again when the learner starts it.
    """
    focus = " AND t.subject=?" if subject else ""
    args = [profile_id, cutoff - FOLLOWUP_DELAY]
    if subject:
        args.append(subject)
    args.append(limit)
    rows = db.execute("""SELECT c.attempt_id, c.belief_id, c.fingerprint, c.answered_at, c.topic_key,
        t.topic, t.subject, t.level FROM belief_repair_checks c
        JOIN bots b ON b.profile_id=c.profile_id
        JOIN topics t ON t.bot_id=b.bot_id AND t.topic_key=c.topic_key
        JOIN nodes n ON n.bot_id=b.bot_id AND n.topic_key=c.topic_key AND n.belief_id=c.belief_id
        WHERE c.profile_id=? AND c.status='answered' AND c.answered_at<=?
        AND n.status<>'replaced' AND n.text=c.belief_text
        AND NOT EXISTS (SELECT 1 FROM belief_repair_followups f
            WHERE f.profile_id=c.profile_id AND f.child_id=c.attempt_id)
        AND NOT EXISTS (SELECT 1 FROM belief_repair_followups f JOIN belief_repair_checks child
            ON child.profile_id=f.profile_id AND child.attempt_id=f.child_id
            WHERE f.profile_id=c.profile_id AND f.parent_id=c.attempt_id AND child.status='answered')
        AND NOT EXISTS (SELECT 1 FROM belief_repair_checks newer
            WHERE newer.profile_id=c.profile_id AND newer.topic_key=c.topic_key AND newer.belief_id=c.belief_id
            AND newer.status='answered' AND (newer.created_at>c.created_at OR
                (newer.created_at=c.created_at AND newer.attempt_id>c.attempt_id))
            AND NOT EXISTS (SELECT 1 FROM belief_repair_followups f
                WHERE f.profile_id=newer.profile_id AND f.child_id=newer.attempt_id))""" + focus +
        " ORDER BY c.answered_at, c.attempt_id LIMIT ?", args).fetchall()
    if not rows:
        return []
    # A teaching event can change a belief's history without changing its text.
    # Verify fingerprints in batches so those stale reminders are not offered.
    from . import topic_snapshots
    from .models import Belief
    keys = sorted({row["topic_key"] for row in rows})
    current = {}
    for offset in range(0, len(keys), 200):
        batch = keys[offset:offset + 200]
        slots = ",".join("?" for _ in batch)
        snapshots = db.execute(f"""SELECT t.bot_id, t.topic_key, t.snapshot FROM topics t JOIN bots b ON b.bot_id=t.bot_id
            WHERE b.profile_id=? AND t.topic_key IN ({slots})""", (profile_id, *batch))
        for snapshot in snapshots:
            for item in topic_snapshots.read(db, snapshot["bot_id"], snapshot["topic_key"], snapshot["snapshot"],
                                             notebook_only=True)["notebook"]:
                belief = Belief.model_validate(item)
                if belief.origin == "taught" and belief.status != "replaced":
                    current[(snapshot["topic_key"], belief.id)] = fingerprint(belief)
    result = []
    for row in rows:
        if current.get((row["topic_key"], row["belief_id"])) != row["fingerprint"]:
            continue
        item = dict(row)
        item.pop("fingerprint")
        item["due_at"] = row["answered_at"] + FOLLOWUP_DELAY
        result.append(item)
    return result


def _current(db, profile_id, key, belief_id, digest):
    belief, _ = _belief(db, profile_id, key, belief_id)
    if belief.status == "replaced" or fingerprint(belief) != digest:
        raise HTTPException(409, "This idea changed. Reload its evidence before starting a check.")
    return belief


@router.get("/api/profiles/{profile_id}/bot/belief-evidence/{belief_id}/repair-checks")
def repair_history(profile_id: str, belief_id: str, topic: str = Query(min_length=3, max_length=80),
                   subject: Subject = ..., level: Level = ...):
    from . import memory
    key, _, _, _ = _key(topic, subject, level)
    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT * FROM belief_repair_checks WHERE profile_id=? AND topic_key=?
            AND belief_id=? ORDER BY created_at DESC, attempt_id DESC LIMIT 20""", (profile_id, key, belief_id))
        attempts = [_public(r) for r in rows]
        links = db.execute("""SELECT f.parent_id, f.child_id FROM belief_repair_followups f
            JOIN belief_repair_checks c ON c.profile_id=f.profile_id AND c.attempt_id=f.child_id
            WHERE c.profile_id=? AND c.topic_key=? AND c.belief_id=?
            ORDER BY c.created_at DESC LIMIT 20""", (profile_id, key, belief_id)).fetchall()
        parents = {r["parent_id"]: r["child_id"] for r in links}
        children = {r["child_id"]: r["parent_id"] for r in links}
        for attempt in attempts:
            ident = attempt["attempt_id"]
            attempt["followup_of"] = children.get(ident)
            attempt["followup_id"] = parents.get(ident)
            attempt["followup_due_at"] = (attempt["answered_at"] + FOLLOWUP_DELAY
                if attempt["status"] == "answered" and ident not in children else None)
        return {"attempts": attempts}


@router.post("/api/profiles/{profile_id}/bot/belief-evidence/{belief_id}/repair-checks")
def create_repair(profile_id: str, belief_id: str, body: RepairRequest,
                  topic: str = Query(min_length=3, max_length=80), subject: Subject = ..., level: Level = ...):
    from . import main, memory, profile_data

    if not body.consent:
        raise HTTPException(422, "Consent is required to send this idea to the AI service.")
    key, topic, subject, level = _key(topic, subject, level)
    attempt, token, now = str(body.attempt_id), uuid4().hex, time.time()
    with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        previous = [json.loads(r["question"])["prompt"] for r in db.execute("""SELECT question FROM belief_repair_checks
            WHERE profile_id=? AND topic_key=? AND belief_id=? AND question IS NOT NULL
            ORDER BY created_at DESC LIMIT 5""", (profile_id, key, belief_id))]
        old = _row(db, profile_id, attempt)
        if old:
            if (old["topic_key"], old["belief_id"], old["fingerprint"]) != (key, belief_id, body.fingerprint):
                raise HTTPException(409, "This attempt ID belongs to a different idea.")
            link = db.execute("SELECT parent_id FROM belief_repair_followups WHERE profile_id=? AND child_id=?",
                              (profile_id, attempt)).fetchone()
            if (link["parent_id"] if link else None) != (str(body.followup_of) if body.followup_of else None):
                raise HTTPException(409, "This attempt ID has a different follow-up link.")
            if old["status"] != "generating" or (old["lease_until"] or 0) > now:
                return JSONResponse(_public(old, db), status_code=202 if old["status"] == "generating" else 200)
            db.execute("DELETE FROM belief_repair_followups WHERE profile_id=? AND child_id=?", (profile_id, attempt))
            db.execute("DELETE FROM belief_repair_checks WHERE profile_id=? AND attempt_id=?", (profile_id, attempt))
        belief = _current(db, profile_id, key, belief_id, body.fingerprint)
        if body.followup_of:
            parent = _row(db, profile_id, body.followup_of)
            if not parent or (parent["topic_key"], parent["belief_id"], parent["fingerprint"]) != (key, belief_id, body.fingerprint):
                raise HTTPException(404, "The original check for this idea was not found.")
            if parent["status"] != "answered" or now < (parent["answered_at"] or now) + FOLLOWUP_DELAY:
                raise HTTPException(409, "This follow-up is not due yet.")
            if db.execute("SELECT 1 FROM belief_repair_followups WHERE profile_id=? AND (parent_id=? OR child_id=?)",
                          (profile_id, str(body.followup_of), str(body.followup_of))).fetchone():
                raise HTTPException(409, "This check already has a follow-up or is itself a follow-up.")
        if len(belief.text) > 4000:
            raise HTTPException(422, "This idea is too long for a focused check.")
        db.execute("""INSERT INTO belief_repair_checks
            (profile_id, attempt_id, topic_key, belief_id, fingerprint, belief_text, status, token, lease_until, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'generating', ?, ?, ?)""",
                   (profile_id, attempt, key, belief_id, body.fingerprint, belief.text, token, now + LEASE_SECONDS, now))
        if body.followup_of:
            db.execute("INSERT INTO belief_repair_followups VALUES (?, ?, ?)", (profile_id, str(body.followup_of), attempt))
    try:
        content = json.dumps({"topic": topic, "subject": subject, "level": level, "idea": belief.text,
                              "avoid_repeating": previous, "variation": token,
                              "purpose": "delayed independent follow-up" if body.followup_of else "focused practice"}, ensure_ascii=False)
        output = RepairQuestion.model_validate(main.llm.call("belief_repair", QUESTION_INSTRUCTIONS, content, RepairQuestion))
        if " ".join(output.prompt.casefold().split()) in {" ".join(q.casefold().split()) for q in previous}:
            raise HTTPException(502, "The AI repeated an earlier question. Please try again.")
        with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            _current(db, profile_id, key, belief_id, body.fingerprint)
            row = _row(db, profile_id, attempt)
            if not row or row["token"] != token:
                raise HTTPException(409, "This check expired. Please try again.")
            db.execute("""UPDATE belief_repair_checks SET status='ready', question=?, token=NULL, lease_until=NULL
                WHERE profile_id=? AND attempt_id=? AND token=?""", (output.model_dump_json(), profile_id, attempt, token))
            return _public(_row(db, profile_id, attempt), db)
    except Exception as exc:
        with closing(memory.connect()) as db, db:
            db.execute("""DELETE FROM belief_repair_followups WHERE profile_id=? AND child_id=? AND EXISTS
                (SELECT 1 FROM belief_repair_checks WHERE profile_id=? AND attempt_id=? AND token=?)""",
                       (profile_id, attempt, profile_id, attempt, token))
            db.execute("DELETE FROM belief_repair_checks WHERE profile_id=? AND attempt_id=? AND token=?",
                       (profile_id, attempt, token))
        if isinstance(exc, LLMError):
            raise HTTPException(503, str(exc)) from exc
        if isinstance(exc, ValueError):
            raise HTTPException(502, "The AI returned an invalid question. Please try again.") from exc
        raise


@router.post("/api/profiles/{profile_id}/bot/belief-evidence/{belief_id}/repair-checks/{attempt_id}/answer")
def answer_repair(profile_id: str, belief_id: str, attempt_id: UUID, body: RepairAnswer,
                  topic: str = Query(min_length=3, max_length=80), subject: Subject = ..., level: Level = ...):
    from . import main, memory, profile_data

    key, _, _, _ = _key(topic, subject, level)
    answer, token, now = body.answer.strip(), uuid4().hex, time.time()
    if not answer:
        raise HTTPException(422, "Write an answer before submitting.")
    with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _row(db, profile_id, attempt_id)
        if not row or row["topic_key"] != key or row["belief_id"] != belief_id:
            raise HTTPException(404, "This repair check was not found.")
        if row["status"] == "answered" or (row["status"] == "marking" and (row["lease_until"] or 0) > now):
            if row["answer"] != answer:
                raise HTTPException(409, "This check already has a different answer.")
            return JSONResponse(_public(row, db), status_code=202 if row["status"] == "marking" else 200)
        if row["status"] not in ("ready", "marking"):
            raise HTTPException(409, "This check is not ready.")
        _current(db, profile_id, key, belief_id, row["fingerprint"])
        question = json.loads(row["question"])
        db.execute("""UPDATE belief_repair_checks SET status='marking', answer=?, token=?, lease_until=?
            WHERE profile_id=? AND attempt_id=?""", (answer, token, now + LEASE_SECONDS, profile_id, str(attempt_id)))
    try:
        content = json.dumps({"question": question, "answer": answer}, ensure_ascii=False)
        feedback = RepairFeedback.model_validate(main.llm.call("belief_repair_mark", MARK_INSTRUCTIONS, content, RepairFeedback))
        with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = _row(db, profile_id, attempt_id)
            if not row or row["token"] != token:
                raise HTTPException(409, "This check expired. Please try again.")
            _current(db, profile_id, key, belief_id, row["fingerprint"])
            db.execute("""UPDATE belief_repair_checks SET status='answered', feedback=?, answered_at=?,
                token=NULL, lease_until=NULL WHERE profile_id=? AND attempt_id=? AND token=?""",
                       (json.dumps(checked_feedback(feedback, answer), ensure_ascii=False), time.time(), profile_id, str(attempt_id), token))
            return _public(_row(db, profile_id, attempt_id), db)
    except Exception as exc:
        with closing(memory.connect()) as db, db:
            db.execute("""UPDATE belief_repair_checks SET status='ready', answer=NULL, token=NULL, lease_until=NULL
                WHERE profile_id=? AND attempt_id=? AND token=?""", (profile_id, str(attempt_id), token))
        if isinstance(exc, LLMError):
            raise HTTPException(503, str(exc)) from exc
        if isinstance(exc, ValueError):
            raise HTTPException(502, "The AI returned invalid feedback. Please try again.") from exc
        raise


@router.post("/api/profiles/{profile_id}/bot/belief-evidence/{belief_id}/repair-checks/{attempt_id}/corrections")
def correct_interpretation(profile_id: str, belief_id: str, attempt_id: UUID, body: InterpretationCorrection,
                           topic: str = Query(min_length=3, max_length=80), subject: Subject = ..., level: Level = ...):
    from . import memory, profile_data

    key, _, _, _ = _key(topic, subject, level)
    text = body.text.strip()
    if not text:
        raise HTTPException(422, "Write a correction before saving.")
    with profile_data.operation(profile_id), closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _row(db, profile_id, attempt_id)
        if not row or row["topic_key"] != key or row["belief_id"] != belief_id:
            raise HTTPException(404, "This repair check was not found.")
        if row["status"] != "answered":
            raise HTTPException(409, "Complete the check before correcting its interpretation.")
        feedback = json.loads(row["feedback"])
        corrections = feedback.setdefault("learner_corrections", [])
        previous = next((item for item in corrections if item["id"] == str(body.correction_id)), None)
        if previous:
            if previous["text"] != text:
                raise HTTPException(409, "This correction was already saved with different text.")
        else:
            corrections.append({"id": str(body.correction_id), "text": text, "created_at": time.time()})
            db.execute("UPDATE belief_repair_checks SET feedback=? WHERE profile_id=? AND attempt_id=?",
                       (json.dumps(feedback, ensure_ascii=False), profile_id, str(attempt_id)))
        return _public(_row(db, profile_id, attempt_id), db)
