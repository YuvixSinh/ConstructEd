"""What the browser is allowed to see at each stage."""
from __future__ import annotations

import time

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
    current = s.messages[s.round_start_messages:]
    turns = sum(m.role == "teacher" for m in current)
    scope = s.exam.curriculum if s.exam else s.quick_scope
    return {
        "id": s.id, "brain_id": s.brain_id, "bot_id": s.bot_id, "round_start_messages": s.round_start_messages,
        "mode": s.mode, "practice_mode": s.practice_mode, "state": s.state, "topic": s.topic,
        "error": s.error, "failed_step": s.failed_step,
        "bot_name": s.bot_name, "level": s.level, "subject": s.subject,
        "teaching_minutes": s.teaching_minutes, "teaching_started_at": s.teaching_started_at,
        "teaching_deadline": s.teaching_deadline, "server_time": time.time(),
        "focus": (s.exam.focus or s.exam.topic) if s.exam else scope.topic if scope else s.topic if s.practice_mode == "quick" else None,
        "curriculum": scope.model_dump() if scope else None,
        "beliefs": [b.text for b in s.before.notebook if b.status == "active"] if s.before else [],
        "remembered_count": sum(b.origin == "taught" and b.status == "active" for b in s.notebook),
        "before": {"score": s.before.score, "total": s.before.total} if s.before else None,
        "covers": s.exam.covers if s.before else scope.objectives if scope and s.practice_mode == "quick" else [],
        "brain": brain(s),
        "pending_drawing": s.pending_drawing.model_dump() if s.pending_drawing else None,
        "messages": [{"id": m.id, "role": m.role, "text": m.text.replace("Pip", s.bot_name) if m.role == "pip" else m.text, "has_drawing": m.has_drawing, "face": m.face}
                     for m in current],
        "turns_left": MAX_TURNS - turns,
    }


def quick_results(s: Session) -> dict:
    """A self-review of the taught record, without claiming a verified score."""
    return {
        "practice_mode": "quick", "topic": s.topic, "focus": s.quick_scope.topic if s.quick_scope else s.topic,
        "bot_name": s.bot_name, "subject": s.subject, "level": s.level,
        "reflection": s.reflection or "",
        "ideas": [{"text": b.text, "status": b.status} for b in s.notebook
                  if b.origin == "taught" and b.status != "replaced"],
    }


def _source(b: Belief, s: Session) -> dict:
    """Where a belief came from: a starting idea, or a particular message or drawing."""
    if b.origin == "starting":
        return {"kind": "starting"}
    m = next(m for m in s.messages if m.id == b.source_message_id)
    made = next((h for h in b.history if h.op in ("add", "replace")), None)
    by_drawing = bool(made and made.from_drawing)
    lesson_id = m.lesson_id or s.brain_id
    return {"kind": "drawing" if by_drawing else "message", "message_id": m.id, "number": _number(m.id, s),
            "previous": lesson_id != s.brain_id, "lesson_id": lesson_id,
            "quote": made.quote if made else m.text}


def _number(message_id: str, s: Session) -> int:
    message = next(m for m in s.messages if m.id == message_id)
    return [m.id for m in s.messages if m.role == "teacher" and m.lesson_id == message.lesson_id].index(message_id) + 1


def results(s: Session) -> dict:
    now = {b.id: b for b in s.notebook}
    old = {b.id: b for b in s.before.notebook}
    before = {m.question_id: m for m in s.before.marks}
    initial_questions = {q.id: q for q in (s.initial_exam or s.exam).questions}
    questions = []
    for q, m in zip(s.exam.questions, s.after.marks):
        first = before[q.id]
        questions.append({
            "text": q.text, "is_transfer": q.is_transfer, "correct_answer": q.correct_answer,
            "max_score": q.max_score, "mark_points": q.mark_points,
            "before": {**({"text": initial_questions[q.id].text} if s.initial_exam else {}),
                       "answer": first.answer, "score": first.score, "max_score": first.max_score,
                       "earned_points": first.earned_points,
                       "beliefs": [old[i].text for i in first.cited_belief_ids]},
            "after": {"answer": m.answer, "score": m.score, "max_score": m.max_score,
                      "earned_points": m.earned_points, "reasoning": m.reasoning,
                      "feedback": m.feedback.replace("Pip", s.bot_name),
                      "note": m.guard_note or (f"The answer was right, but {s.bot_name}'s beliefs don't fully support it, so it doesn't count."
                                               if m.correct and not m.supported else None),
                      "beliefs": [{"text": now[i].text, "source": _source(now[i], s)} for i in m.cited_belief_ids]},
        })
    lessons = []
    for m in (m for m in s.messages[s.round_start_messages:] if m.role == "teacher"):
        seen, changes = set(), []
        for b in s.notebook:
            for h in b.history:
                key = (h.op, h.before, h.after)
                if h.message_id == m.id and key not in seen:
                    seen.add(key)
                    changes.append({"op": h.op, "before": h.before, "after": h.after, "from_drawing": h.from_drawing})
        lessons.append({"id": m.id, "number": _number(m.id, s), "text": m.text, "has_drawing": m.has_drawing,
                        "drawing_png": m.drawing_png, "drawing_description": m.drawing_description, "changes": changes})
    return {
        "mode": s.mode, "topic": s.topic, "bot_id": s.bot_id, "bot_name": s.bot_name, "level": s.level, "subject": s.subject,
        "focus": s.exam.focus or s.exam.topic, "curriculum": s.exam.curriculum.model_dump() if s.exam.curriculum else None,
        "total": s.after.total, "before": s.before.score, "after": s.after.score,
        "distinct_exams": bool(s.initial_exam),
        "progression": s.progression.model_dump() if s.progression else None,
        "questions": questions, "lessons": lessons,
        "misconception": None,
        "corrections": [{"belief": now[c.belief_id].text, "correct_version": c.correct_version, "why": c.why,
                         "source": _source(now[c.belief_id], s)} for c in s.after.corrections],
    }
