"""The session flow. Each function builds the exact, limited input its model call may see."""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from uuid import uuid4

from . import curriculum, guards, prompts
from .exam_history import question_hash, signature as exam_signature
from .llm import LLMError
from .models import (Belief, CompareOut, Exam, ExaminerOut, Level, Mark, MarkerOut, Message, PendingDrawing, Question, RewriteOut,
                     Session, Sitting, SolverOut, Subject, TakerOut, TeachingTurnOut)

LEVEL_GUIDANCE = {
    "foundation": "UK Key Stage 3: introductory concepts, everyday examples and simple reasoning.",
    "standard": "UK GCSE: syllabus-level explanations, application and multi-step reasoning.",
    "challenge": "UK A-level: deeper mechanisms, quantitative or multi-step application where appropriate.",
}

EXAM_QUESTIONS = 10
MARKS_PER_QUESTION = 5


def valid_rubric(question) -> bool:
    points = [" ".join(p.casefold().split()) for p in question.mark_points]
    return len(points) == MARKS_PER_QUESTION and all(points) and len(set(points)) == MARKS_PER_QUESTION


def valid_questions(questions) -> bool:
    texts = [" ".join(q.text.casefold().split()) for q in questions]
    return (len(questions) == EXAM_QUESTIONS and all(texts) and len(set(texts)) == EXAM_QUESTIONS
            and sum(q.is_transfer for q in questions) >= 4
            and all(q.correct_answer.strip() and q.mark_scheme.strip() and valid_rubric(q) for q in questions))


def complete_answers(items, questions) -> bool:
    ids = [item.question_id for item in items]
    return len(ids) == len(questions) and set(ids) == {q.id for q in questions}


def block(tag: str, data) -> str:
    body = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"<{tag}>\n{body.replace('</', '< /')}\n</{tag}>"


def notebook_view(notebook: list[Belief]) -> list[dict]:
    """What the bot may see of its own notebook. No truth flags, and no replaced beliefs."""
    return [{"id": b.id, "belief": b.text, "confidence": b.confidence, "status": b.status}
            for b in notebook if b.status != "replaced"]


_CONTEXT_STOP = set("a an and are as at be by for from in is it of on or that the this to was with".split())


def _context_terms(text: str) -> set[str]:
    # Keep numbers and mathematical operators, including single-letter variables.
    return set(re.findall(r"[^\W_]+|[=+*/×÷−-]", text.casefold())) - _CONTEXT_STOP


def _excerpt(text: str, terms: set[str], limit: int = 1400) -> tuple[str, bool]:
    if len(text) <= limit:
        return text, False
    starts = [0, max(0, len(text) - limit)]
    for match in re.finditer(r"[^\W_]+|[=+*/×÷−-]", text.casefold()):
        if match.group() in terms:
            starts.append(max(0, min(len(text) - limit, match.start() - limit // 3)))
            if len(starts) >= 32:
                break
    start = max(starts, key=lambda i: (len(_context_terms(text[i:i + limit]) & terms), -i))
    return text[start:start + limit], True


def teaching_notebook(notebook: list[Belief], query: str, changed_ids: set[str] | None = None,
                      max_items: int = 24, max_chars: int = 10000) -> list[dict]:
    """Select a bounded, relevant working set for a teaching turn.

    Exams still receive the complete notebook. Changes are prioritised so the
    reply can refer to the latest explanation, and older related ideas are
    retrieved by word overlap. Output retains notebook order for consistency.
    """
    active = [(i, b) for i, b in enumerate(notebook) if b.status != "replaced"]
    if len(active) <= max_items and sum(len(b.text) for _, b in active) <= min(max_chars, 1400):
        return notebook_view([b for _, b in active])
    terms = _context_terms(query)
    changed_ids = changed_ids or set()
    words = {i: _context_terms(b.text) for i, b in active}
    frequency = Counter(word for group in words.values() for word in group if word in terms)
    weights = {word: math.log1p((len(active) + 1) / (frequency[word] + 1)) for word in terms}

    def priority(item):
        i, _ = item
        return (sum(weights[w] for w in words[i] & terms), i)

    def correction_order(item):
        i, b = item
        last = b.history[-1].message_id if b.history else ""
        return (int(last[1:]) if last.startswith("m") and last[1:].isdigit() else i, i)

    corrections = [(i, b) for i, b in active if b.status == "doubted" or
                   (b.history and b.history[-1].op in ("replace", "doubt"))]
    # Reserve space for the current turn, recent corrections and recent ideas.
    order = ([item for item in active if item[1].id in changed_ids] +
             sorted(corrections, key=correction_order, reverse=True)[:3] +
             active[-3:][::-1] + sorted(active, key=priority, reverse=True))
    selected, seen, size = [], set(), 2
    for i, belief in order:
        if i in seen:
            continue
        seen.add(i)
        if len(selected) >= max_items:
            break
        text, partial = _excerpt(belief.text, terms)
        entry = {"id": belief.id, "belief": text, "confidence": belief.confidence, "status": belief.status}
        if partial:
            entry["partial"] = True
        cost = len(json.dumps(entry, ensure_ascii=False, separators=(",", ":"))) + 1
        if size + cost > max_chars:
            continue
        selected.append((i, entry))
        size += cost
    return [entry for _, entry in sorted(selected, key=lambda pair: pair[0])]


def _history_context(messages: list[Message], max_chars: int = 1600, max_messages: int = 5,
                     preserve_last: bool = False) -> list[dict]:
    """Keep a bounded recent conversation, including short drawing descriptions."""
    selected, size = [], 2
    for index, message in enumerate(reversed(messages[-max_messages:])):
        limit = 600 if preserve_last and index == 0 else 500
        entry = {"from": message.role, "text": message.text[:limit]}
        if message.has_drawing and message.drawing_description:
            entry["drawing_shows"] = message.drawing_description[:250]
        cost = len(json.dumps(entry, ensure_ascii=False, separators=(",", ":"))) + 1
        if size + cost > max_chars:
            continue
        selected.append(entry)
        size += cost
    return selected[::-1]


def _recall_context(recalled: list[dict] | None, notebook: list[dict]) -> list[dict]:
    """Avoid repeating notebook text and bound supplementary cross-topic recall."""
    known = {" ".join(b["belief"].casefold().split()) for b in notebook if not b.get("partial")}
    result = []
    for item in recalled or []:
        text = item.get("text", "")
        normalized = " ".join(text.casefold().split())
        if not normalized or normalized in known:
            continue
        known.add(normalized)
        result.append({"text": text[:400], "topic": item.get("topic", "")[:80]})
        if len(result) == 4:
            break
    return result


# ---------- exam setup ----------
def check_exam(llm, exam: Exam) -> list[dict]:
    """Solve the questions blind, then compare with the mark scheme. Returns the disagreements."""
    solved = llm.call("solver", prompts.SOLVER,
                      block("questions", [{"question_id": q.id, "question": q.text} for q in exam.questions]), SolverOut)
    answers = {a.question_id: a.answer for a in solved.answers}
    pairs = [{"question_id": q.id, "question": q.text, "mark_points": q.mark_points, "answer_1": q.correct_answer,
              "answer_2": answers.get(q.id, "(no answer)")} for q in exam.questions]
    result = llm.call("compare", prompts.COMPARE, block("answers", pairs), CompareOut)
    agreed = {r.question_id for r in result.results if r.agree and answers.get(r.question_id, "").strip()}
    return [p for p in pairs if p["question_id"] not in agreed]


def write_exam(llm, topic: str, level: Level = "standard", subject: Subject = "other",
               previous: dict | None = None, *, scope: Exam | None = None) -> tuple[Exam, list[Belief]]:
    entry = (scope.curriculum.model_dump() if scope.curriculum else None) if scope else curriculum.lookup(topic, subject, level)
    if entry:
        subject = entry["subject"]
    parts = [block("topic", topic), block("subject", subject),
             block("level", {"id": level, "guidance": LEVEL_GUIDANCE[level]})]
    if entry:
        parts.append(block("curriculum", entry))
    if scope:
        parts.append(block("fixed_scope", {"focus": scope.focus, "covers": scope.covers,
                                            "assumed_skills": scope.assumed_skills}))
    previous = previous or {"signatures": set(), "questions": []}
    previous_hashes = set(previous.get("question_hashes", ()))
    previous_hashes.update(question_hash(q) for q in previous["questions"])
    def repeats(questions):
        texts = [q.text for q in questions]
        if (exam_signature(texts) in previous["signatures"]
                or any(question_hash(text) in previous_hashes for text in texts)):
            return True
        if previous.get("history_scope"):
            from . import brains
            return brains.has_previous_questions(previous["history_scope"], texts)
        return False

    if previous["questions"]:
        parts.append(block("previous_questions", previous["questions"]))
    parts.append(block("generation_id", uuid4().hex))
    retry_reason = None
    for attempt in range(3):
        retry = [block("previous_attempt_issue", retry_reason)] if retry_reason else []
        context = "\n".join(parts + retry + [block("generation_attempt", attempt + 1)])
        instructions = prompts.EXAMINER
        if subject in ("french", "spanish", "german"):
            instructions += ("\nFor this modern-language assessment, write clear instructions and explanations in "
                             "British English. Use accurate target-language examples and responses where the "
                             "objective requires them. Preserve accents, spelling and capitalisation. In each "
                             "mark scheme, allow valid equivalent target-language responses and distinguish "
                             "meaningful grammatical or spelling differences.")
        if scope:
            instructions += ("\nThis is the final assessment. Keep the supplied fixed scope, coverage headings and "
                             "assumed skills unchanged. Write new questions using different examples and scenarios.")
        out = llm.call("examiner", instructions, context, ExaminerOut)
        if not out.suitable:
            break
        if not valid_questions(out.questions):
            retry_reason = ("Return ten distinct complete questions with five distinct mark points each. "
                            "At least four must apply the idea in an unfamiliar situation and be marked is_transfer.")
            continue
        if not repeats(out.questions):
            break
        retry_reason = "The paper repeats a previously used question. Use new examples and scenarios throughout."
    else:
        if retry_reason and "repeats" in retry_reason:
            raise LLMError("The AI repeated a previous test. Please try preparing a fresh one.")
        raise LLMError("The AI couldn't prepare a complete, balanced 50-mark test. Please try again.")
    if not out.suitable:
        raise LLMError(out.reason or "I can't write a fair exam on that. Try a more specific topic.")
    if not valid_questions(out.questions):
        raise LLMError("The AI couldn't prepare a complete 50-mark test. Please try again.")
    focus = scope.focus if scope else entry["focus"] if entry else (out.focus.strip() or topic)
    exam = Exam(topic=topic, focus=focus, curriculum=entry,
                covers=scope.covers[:] if scope else out.covers[:4],
                assumed_skills=scope.assumed_skills[:] if scope else out.assumed_skills,
                questions=[Question(id=f"q{i}", **q.model_dump()) for i, q in enumerate(out.questions, 1)])
    disputed = check_exam(llm, exam)
    for _ in range(2):
        if not disputed:
            break
        bad = {d["question_id"] for d in disputed}
        content = "\n".join([
            block("topic", topic), block("focus", focus), block("level", LEVEL_GUIDANCE[level]), block("subject", subject),
            block("disputed", disputed),
            block("other_questions", [q.text for q in exam.questions if q.id not in bad]),
        ])
        fixed = {r.question_id: r.question for r in llm.call("rewriter", prompts.REWRITER, content, RewriteOut).questions
                 if valid_rubric(r.question)}
        exam.questions = [Question(id=q.id, **fixed[q.id].model_dump()) if q.id in bad and q.id in fixed else q
                          for q in exam.questions]
        disputed = check_exam(llm, exam)
    still_bad = {d["question_id"] for d in disputed}
    exam.questions = [q for q in exam.questions if q.id not in still_bad]
    if not valid_questions(exam.questions):
        raise LLMError("The AI couldn't verify a complete 50-mark test. Please try again.")
    if repeats(exam.questions):
        raise LLMError("The AI repeated a previous test. Please try preparing a fresh one.")
    return exam, []


# ---------- exam ----------
def sit_exam(llm, exam: Exam, notebook: list[Belief], final: bool, bot_name: str = "Pip") -> Sitting:
    book = [b.model_copy(deep=True) for b in notebook]
    if not book:
        return Sitting(notebook=[], marks=[Mark(
            question_id=q.id, answer="I don't know", reasoning="Nothing has been taught yet.",
            cited_belief_ids=[], dont_know=True, supported=False, correct=False, score=0,
            feedback="No explanation has been taught yet.", guard_note="No topic knowledge has been taught yet.",
            max_score=q.max_score,
        ) for q in exam.questions])
    taken = llm.call("taker", prompts.TAKER, "\n".join([
        block("notebook", notebook_view(book)), block("assumed_skills", exam.assumed_skills),
        block("questions", [{"question_id": q.id, "question": q.text} for q in exam.questions]),
    ]), TakerOut)
    if not complete_answers(taken.answers, exam.questions):
        raise LLMError("The student missed a question. Please try the exam again.")
    answers = {a.question_id: a for a in taken.answers}
    text = {b.id: b.text for b in book if b.status == "active"}
    to_mark = []
    for q in exam.questions:
        a = answers.get(q.id)
        if a is None:
            raise LLMError("Pip missed a question. Please try the exam again.")
        to_mark.append({
            "question_id": q.id, "question": q.text, "correct_answer": q.correct_answer, "mark_scheme": q.mark_scheme,
            "mark_points": q.mark_points,
            "student_answer": "(don't know)" if a.dont_know else a.answer, "student_reasoning": a.reasoning,
            "cited_beliefs": [text[i] for i in a.cited_belief_ids if i in text],
        })
    parts = [block("assumed_skills", exam.assumed_skills), block("answers", to_mark)]
    if final:
        parts.append(block("taught_beliefs", [{"belief_id": b.id, "belief": b.text} for b in book
                                              if b.origin == "taught" and b.status == "active"]))
    marked = llm.call("marker", prompts.MARKER.replace("Pip", bot_name) + (prompts.MARKER_FINAL if final else prompts.MARKER_FIRST),
                      "\n".join(parts), MarkerOut)
    if not complete_answers(marked.marks, exam.questions):
        raise LLMError("The AI couldn't mark every question. Please try the exam again.")
    if any(not m.correct and set(range(5)).issubset(m.earned_points) for m in marked.marks):
        raise LLMError("The AI returned inconsistent marks. Please try the exam again.")
    by_id = {m.question_id: m for m in marked.marks}
    taught = {b.id for b in book if b.origin == "taught"}
    return Sitting(
        marks=[guards.final_mark(answers[q.id], by_id.get(q.id), book, q.max_score) for q in exam.questions],
        corrections=[c for c in marked.corrections if final and c.belief_id in taught], notebook=book,
    )


# ---------- session steps ----------
def prepare(llm, s: Session, previous: dict | None = None) -> None:
    if s.exam is None:
        if previous and previous["signatures"]:
            s.exam, _ = write_exam(llm, s.topic, s.level, s.subject, previous)
        else:
            s.exam, _ = write_exam(llm, s.topic, s.level, s.subject)
    if s.exam.curriculum:
        s.subject = s.exam.curriculum.subject
    s.before = sit_exam(llm, s.exam, s.notebook, final=False, bot_name=s.bot_name)
    s.state = "teaching"


def teach(llm, s: Session, text: str, image: str | None = None, recalled: list[dict] | None = None,
          confirmed_description: str | None = None) -> Message | None:
    """One teaching turn: update the notebook, then let Pip reply."""
    mid = f"m{len(s.messages) + 1}"
    last = next((m.text[:500] for m in reversed(s.messages) if m.role == "pip"), "")
    query = f"{text} {last}"
    working = teaching_notebook(s.notebook, query, max_items=16, max_chars=5600)
    input_parts = [block("notebook", working), block("pips_last_message", last),
                   block("recalled_context", _recall_context(recalled, working)),
                   block("teacher_message", text or "(no text, only a drawing)")]
    previous = s.messages[:-1] if s.messages and s.messages[-1].role == "pip" else s.messages
    confirmed = [block("confirmed_drawing_description", confirmed_description)] if confirmed_description else []
    out = llm.call("teaching_turn", prompts.TEACHING_TURN.replace("Pip", s.bot_name), "\n".join([
        *input_parts, block("topic", s.topic),
        block("focus", (s.exam.focus if s.exam and s.exam.focus else s.topic)[:160]),
        block("subject", s.subject), block("study_level", LEVEL_GUIDANCE[s.level]),
        block("conversation", _history_context(previous, max_chars=1000, max_messages=3)),
        *confirmed,
    ]), TeachingTurnOut, image=None if confirmed_description else image)

    if image and out.drawing_needs_confirmation and not confirmed_description:
        focus = out.drawing_focus
        if not (focus and len(focus) == 4 and 0 <= focus[0] < focus[2] <= 1 and 0 <= focus[1] < focus[3] <= 1
                and (focus[2] - focus[0]) * (focus[3] - focus[1]) >= 0.01):
            focus = None
        s.pending_drawing = PendingDrawing(text=text, image=image,
            description=(out.drawing_description or "Please describe the unclear labels or relationships.")[:600], focus=focus)
        return None

    draft = s.model_copy(deep=True)  # commit only if Pip's reply also succeeds
    # A replacement based on an excerpt could discard unseen parts of a belief.
    partial_ids = {entry["id"] for entry in working if entry.get("partial")}
    unsafe = [change for change in out.changes if change.op == "replace" and change.belief_id in partial_ids]
    if unsafe:
        draft.rejected_changes.append(f"{mid}: cannot replace a partial belief")
        out = out.model_copy(update={"changes": [change for change in out.changes if change not in unsafe]})
    changes = guards.apply_changes(draft, out, mid, text, bool(image))
    msg = Message(id=mid, lesson_id=s.brain_id, role="teacher", text=text, has_drawing=bool(image),
                  drawing_png=image, drawing_description=(confirmed_description or out.drawing_description) if image else None)
    draft.messages.append(msg)
    # A proposed reply may rely on a change rejected by the notebook rules.
    reply_text = ("Could you explain that idea another way?" if len(draft.rejected_changes) > len(s.rejected_changes)
                  else out.reply.strip()[:600] or "What would be a good example?")
    pip = Message(id=f"m{len(draft.messages) + 1}", lesson_id=s.brain_id, role="pip", text=reply_text,
                  face=guards.face_for(changes))
    s.notebook, s.rejected_changes = draft.notebook, draft.rejected_changes
    s.messages = draft.messages + [pip]
    s.pending_drawing = None
    return pip


def finish(llm, s: Session) -> None:
    if s.exam is None:
        raise LLMError("The initial test is unavailable. Please start a new lesson.")
    if s.initial_exam is None:
        from . import brains

        previous = brains.previous_exams(s.profile_id, s.topic, s.subject, s.level, bounded=True)
        baseline = [q.text for q in s.exam.questions]
        previous["signatures"].add(exam_signature(baseline))
        previous["question_hashes"].update(question_hash(q) for q in baseline)
        previous["questions"] = list(dict.fromkeys(baseline + previous["questions"]))[:30]
        final, _ = write_exam(llm, s.exam.topic, s.level, s.subject, previous, scope=s.exam)
        s.initial_exam, s.exam = s.exam, final
        # Persist the new paper before taking it. A failed marking request or
        # worker restart resumes this paper without another generation call.
        if s.state == "examining":
            brains.save(s)
    s.after = sit_exam(llm, s.exam, s.notebook, final=True, bot_name=s.bot_name)
    s.state = "results"
