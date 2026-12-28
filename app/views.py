"""What the browser is allowed to see at each stage."""
from __future__ import annotations

from . import demo
from .models import Belief, Session

MAX_TURNS = 12


def brain(s: Session) -> list[dict]:
    """Shape of what Pip was taught, for the 3D brain. No belief text, and nothing about right or wrong."""
    out = []
    for b in s.notebook:
        if b.origin == "taught" and b.status != "replaced":
            lone = all(h.evidence_type == "answer_only" for h in b.history)
            out.append({"id": b.id, "kind": "doubted" if b.status == "doubted" else "fact" if lone else "idea"})
    return out


def public(s: Session) -> dict:
    """Before the results: never the exam, the answers, or anything about the misconception."""
    turns = sum(m.role == "teacher" for m in s.messages)
    return {
        "id": s.id, "mode": s.mode, "state": s.state, "topic": s.topic, "error": s.error, "failed_step": s.failed_step,
        "bot_name": s.bot_name, "level": s.level, "subject": s.subject,
        "beliefs": [b.text for b in s.notebook if b.origin == "starting" and not b.is_misconception] if s.before else [],
        "before": {"score": s.before.score, "total": len(s.before.marks)} if s.before else None,
        "covers": s.exam.covers if s.before else [],
        "brain": brain(s),
        "messages": [{"id": m.id, "role": m.role, "text": m.text.replace("Pip", s.bot_name) if m.role == "pip" else m.text, "has_drawing": m.has_drawing, "face": m.face}
                     for m in s.messages],
        "turns_left": MAX_TURNS - turns,
        "demo_next": demo.next_lesson(s) if s.mode == "demo" else None,
    }


def _source(b: Belief, s: Session) -> dict:
    """Where a belief came from: a starting idea, or a particular message or drawing."""
    if b.origin == "starting":
        return {"kind": "starting"}
    m = next(m for m in s.messages if m.id == b.source_message_id)
    made = next((h for h in b.history if h.op in ("add", "replace")), None)
    by_drawing = bool(made and made.from_drawing)
    return {"kind": "drawing" if by_drawing else "message", "message_id": m.id, "number": _number(m.id, s),
            "quote": made.quote if made else m.text}


def _number(message_id: str, s: Session) -> int:
    return [m.id for m in s.messages if m.role == "teacher"].index(message_id) + 1


def results(s: Session) -> dict:
    now = {b.id: b for b in s.notebook}
    old = {b.id: b for b in s.before.notebook}
    before = {m.question_id: m for m in s.before.marks}
    questions = []
    for q, m in zip(s.exam.questions, s.after.marks):
        first = before[q.id]
        questions.append({
            "text": q.text, "is_transfer": q.is_transfer, "correct_answer": q.correct_answer,
            "before": {"answer": first.answer, "score": first.score,
                       "beliefs": [old[i].text for i in first.cited_belief_ids]},
            "after": {"answer": m.answer, "score": m.score, "reasoning": m.reasoning,
                      "feedback": m.feedback.replace("Pip", s.bot_name),
                      "note": m.guard_note or (f"The answer was right, but {s.bot_name}'s beliefs don't fully support it, so it doesn't count."
                                               if m.correct and not m.supported else None),
                      "beliefs": [{"text": now[i].text, "source": _source(now[i], s)} for i in m.cited_belief_ids]},
        })
    wrong = next(b for b in s.notebook if b.is_misconception)
    lessons = []
    for m in (m for m in s.messages if m.role == "teacher"):
        seen, changes = set(), []
        for b in s.notebook:
            for h in b.history:
                key = (h.op, h.before, h.after)
                if h.message_id == m.id and key not in seen:
                    seen.add(key)
                    changes.append({"op": h.op, "before": h.before, "after": h.after, "from_drawing": h.from_drawing})
        lessons.append({"id": m.id, "number": _number(m.id, s), "text": m.text, "has_drawing": m.has_drawing,
                        "drawing_description": m.drawing_description, "changes": changes})
    last = next((h for h in reversed(wrong.history) if h.op in ("doubt", "replace")), None)
    return {
        "mode": s.mode, "topic": s.topic, "bot_name": s.bot_name, "level": s.level, "subject": s.subject,
        "total": len(s.after.marks), "before": s.before.score, "after": s.after.score,
        "questions": questions, "lessons": lessons,
        "misconception": {"text": wrong.text, "status": wrong.status, "now": now[wrong.replaced_by].text if wrong.replaced_by else None,
                          "changed_by": _number(last.message_id, s) if last else None},
        "corrections": [{"belief": now[c.belief_id].text, "correct_version": c.correct_version, "why": c.why,
                         "source": _source(now[c.belief_id], s)} for c in s.after.corrections],
    }
