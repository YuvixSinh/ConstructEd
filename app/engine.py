"""The session flow. Each function builds the exact, limited input its model call may see."""
from __future__ import annotations

import json

from . import curriculum, guards, memory_graph, prompts
from .exam_history import signature as exam_signature
from .llm import LLMError
from .models import (Belief, ChatOut, CompareOut, Exam, ExaminerOut, Level, Mark, MarkerOut, Message, Question, RewriteOut,
                     Session, Sitting, SolverOut, Subject, TakerOut, TeachingTurnOut, UpdaterOut)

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


def teaching_notebook(notebook: list[Belief], query: str, changed_ids: set[str] | None = None) -> list[dict]:
    """Select a bounded, relevant working set for a teaching turn.

    Exams still receive the complete notebook. Changes are prioritised so the
    reply can refer to the latest explanation, and older related ideas are
    retrieved by word overlap. Output retains notebook order for consistency.
    """
    active = [(i, b) for i, b in enumerate(notebook) if b.status != "replaced"]
    if len(active) <= 24 and sum(len(b.text) for _, b in active) <= 10000:
        return notebook_view([b for _, b in active])
    terms = memory_graph._terms(query)
    changed_ids = changed_ids or set()

    def priority(item):
        i, belief = item
        words = memory_graph._terms(belief.text)
        overlap = len(terms & words) / max(1, len(terms))
        return (belief.id in changed_ids, overlap, i)

    selected = []
    size = 0
    for i, belief in sorted(active, key=priority, reverse=True):
        if len(selected) >= 24:
            break
        if size + len(belief.text) > 10000 and selected:
            continue
        selected.append((i, belief))
        size += len(belief.text)
    return notebook_view([b for _, b in sorted(selected, key=lambda pair: pair[0])])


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
               previous: dict | None = None) -> tuple[Exam, list[Belief]]:
    entry = curriculum.lookup(topic, subject, level)
    if entry:
        subject = entry["subject"]
    parts = [block("topic", topic), block("subject", subject),
             block("level", {"id": level, "guidance": LEVEL_GUIDANCE[level]})]
    if entry:
        parts.append(block("curriculum", entry))
    previous = previous or {"signatures": set(), "questions": []}
    if previous["questions"]:
        parts.append(block("previous_questions", previous["questions"]))
    for attempt in range(3):
        context = "\n".join(parts + [block("generation_attempt", attempt + 1)])
        out = llm.call("examiner", prompts.EXAMINER, context, ExaminerOut)
        if not out.suitable or not valid_questions(out.questions):
            break
        if exam_signature([q.text for q in out.questions]) not in previous["signatures"]:
            break
    else:
        raise LLMError("The AI repeated a previous test. Please try preparing a fresh one.")
    if not out.suitable:
        raise LLMError(out.reason or "I can't write a fair exam on that. Try a more specific topic.")
    if not valid_questions(out.questions):
        raise LLMError("The AI couldn't prepare a complete 50-mark test. Please try again.")
    focus = entry["focus"] if entry else (out.focus.strip() or topic)
    exam = Exam(topic=topic, focus=focus, curriculum=entry, covers=out.covers[:4], assumed_skills=out.assumed_skills,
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
    if exam_signature([q.text for q in exam.questions]) in previous["signatures"]:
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


def teach(llm, s: Session, text: str, image: str | None = None, recalled: list[dict] | None = None) -> Message:
    """One teaching turn: update the notebook, then let Pip reply."""
    mid = f"m{len(s.messages) + 1}"
    last = next((m.text for m in reversed(s.messages) if m.role == "pip"), "")
    query = f"{text} {last}"
    input_parts = [block("notebook", teaching_notebook(s.notebook, query)), block("pips_last_message", last),
                   block("recalled_context", recalled or []),
                   block("teacher_message", text or "(no text, only a drawing)")]
    if s.practice_mode == "quick":
        out = llm.call("teaching_turn", prompts.TEACHING_TURN.replace("Pip", s.bot_name), "\n".join([
            *input_parts, block("topic", s.topic), block("subject", s.subject),
            block("study_level", LEVEL_GUIDANCE[s.level]),
            block("conversation", [{"from": m.role, "text": m.text} for m in s.messages[-12:]]),
        ]), TeachingTurnOut, image=image)
    else:
        out = llm.call("updater", prompts.UPDATER, "\n".join(input_parts), UpdaterOut, image=image)

    draft = s.model_copy(deep=True)  # commit only if Pip's reply also succeeds
    changes = guards.apply_changes(draft, out, mid, text, bool(image))
    msg = Message(id=mid, lesson_id=s.brain_id, role="teacher", text=text, has_drawing=bool(image),
                  drawing_png=image, drawing_description=out.drawing_description if image else None)
    draft.messages.append(msg)
    changed_ids = {b.id for b in draft.notebook if any(h.message_id == mid for h in b.history)}
    if s.practice_mode == "quick":
        # A proposed reply may rely on a change rejected by the notebook rules.
        reply_text = ("Could you explain that idea another way?" if len(draft.rejected_changes) > len(s.rejected_changes)
                      else out.reply.strip()[:600] or "What would be a good example?")
    else:
        reply = llm.call("chat", prompts.CHAT.replace("Pip", s.bot_name), "\n".join([
            block("topic", s.topic), block("focus", s.exam.focus if s.exam and s.exam.focus else s.topic),
            block("subject", s.subject), block("study_level", LEVEL_GUIDANCE[s.level]),
            block("recalled_context", recalled or []),
            block("notebook", teaching_notebook(draft.notebook, query, changed_ids)),
            block("just_changed", [{"change": c.op, "before": c.before, "after": c.after} for c in changes] or "nothing"),
            block("conversation", [{"from": m.role, "text": m.text, **({"drawing_shows": m.drawing_description} if m.has_drawing else {})}
                                   for m in draft.messages[-12:]]),
        ]), ChatOut)
        reply_text = reply.reply
    pip = Message(id=f"m{len(draft.messages) + 1}", lesson_id=s.brain_id, role="pip", text=reply_text,
                  face=guards.face_for(changes))
    s.notebook, s.rejected_changes = draft.notebook, draft.rejected_changes
    s.messages = draft.messages + [pip]
    return pip


def finish(llm, s: Session) -> None:
    s.after = sit_exam(llm, s.exam, s.notebook, final=True, bot_name=s.bot_name)
    s.state = "results"
