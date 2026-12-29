"""Rules enforced in code, so the bot cannot cheat even if a prompt fails."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from .models import Belief, Change, MarkedAnswer, Mark, Session, TakenAnswer, UpdaterOut

_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"})


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.translate(_QUOTES).casefold()).strip(" .,!?;:\"'")


def _belief_text(s: str) -> str:
    """Normalize whitespace only. Case and punctuation can carry mathematical meaning."""
    return re.sub(r"\s+", " ", s).strip()


def _words(s: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:/\d+)?|[+=*\u00d7\u00f7]", re.sub(r"<\s*/?\s*\w+\s*>", " ", s))


def quote_is_real(quote: str, message: str) -> bool:
    """True if the quote comes from the message. Tolerates markup, spacing and small copying slips."""
    q, m = _norm(quote), _norm(message)
    if not q:
        return False
    if q in m:
        return True
    a, b = _words(q), _words(m)
    if len(a) < 4:
        return "".join(a) in "".join(b) if a else False
    matched = sum(x.size for x in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    return matched / len(a) >= 0.9


def apply_changes(session: Session, out: UpdaterOut, message_id: str, text: str, has_drawing: bool) -> list[Change]:
    """Apply the updater's proposed changes, dropping any that break the rules."""
    book = {b.id: b for b in session.notebook}
    messages = {m.id: m for m in session.messages}
    applied: list[Change] = []

    def reject(why: str) -> None:
        session.rejected_changes.append(f"{message_id}: {why}")

    def new_belief(new_text: str, change: Change) -> Belief:
        b = Belief(
            id=f"b{len(session.notebook) + 1}", text=new_text, origin="taught",
            source_message_id=message_id, history=[change],
            confidence="low" if change.evidence_type == "answer_only" else "medium",
        )
        session.notebook.append(b)
        return b

    for p in out.changes:
        from_text = bool(text) and quote_is_real(p.quote, text)
        if not from_text and not has_drawing:
            reject(f"{p.op}: quote is not in the message: {p.quote!r}")
            continue
        op, new_text = p.op, (p.new_text or "").strip()
        target = book.get(p.belief_id or "")

        # Being told only an answer never touches an existing belief.
        if p.evidence_type == "answer_only" and op != "add":
            if op == "replace" and new_text:
                reject(f"answer_only cannot replace {p.belief_id}; stored as a separate fact")
                op, target = "add", None
            else:
                reject(f"answer_only cannot {op} {p.belief_id}")
                continue
        if op != "add" and (target is None or target.status == "replaced"):
            reject(f"{op}: no such current belief {p.belief_id!r}")
            continue
        if op in ("add", "replace") and not new_text:
            reject(f"{op}: no text")
            continue

        # A rewrite of the same statement is reinforcement, not a new belief.
        # Preserve genuinely new source evidence while avoiding chains of identical replacements.
        if op == "replace" and _belief_text(new_text) == _belief_text(target.text):
            op = "strengthen"

        change = Change(message_id=message_id, op=op, evidence_type=p.evidence_type,
                        quote=p.quote, from_drawing=not from_text)
        if op == "strengthen":
            def same_evidence(h: Change) -> bool:
                if (h.op not in ("add", "strengthen", "replace") or h.evidence_type != p.evidence_type
                        or h.from_drawing != change.from_drawing or _belief_text(h.quote) != _belief_text(p.quote)):
                    return False
                if h.message_id == message_id:
                    return True
                prior = messages.get(h.message_id)
                # The original turn remains saved. An identical text-only repetition adds no new evidence.
                return bool(not has_drawing and prior and prior.role == "teacher" and not prior.has_drawing
                            and _belief_text(prior.text) == _belief_text(text))

            if any(same_evidence(h) for h in target.history):
                continue
        if op == "add":
            if any(_belief_text(b.text) == _belief_text(new_text) and b.status == "active" for b in session.notebook):
                continue
            change.after = new_text
            new_belief(new_text, change)
        elif op == "strengthen":
            change.before = change.after = target.text
            target.confidence = "medium" if target.confidence == "low" else "high"
            target.status = "active"
            target.history.append(change)
        elif op == "doubt":
            if target.status == "doubted":
                continue
            change.before = target.text
            target.status, target.confidence = "doubted", "low"
            target.history.append(change)
        else:
            change.before, change.after = target.text, new_text
            fresh = next((b for b in session.notebook if b.id != target.id and b.origin == "taught"
                          and b.status == "active" and _belief_text(b.text) == _belief_text(new_text)), None)
            if fresh:
                fresh.history.append(change)
            else:
                fresh = new_belief(new_text, change)
            target.status, target.replaced_by = "replaced", fresh.id
            target.history.append(change)
        applied.append(change)
    return applied


def face_for(changes: list[Change]) -> str:
    ops = {c.op for c in changes}
    if "doubt" in ops:
        return "confused"
    return "gotit" if ops else "curious"


def final_mark(taken: TakenAnswer, marked: MarkedAnswer | None, notebook: list[Belief], max_score: int = 5) -> Mark:
    """Combine the answer and the marker's view. Code has the last word on the score."""
    status = {b.id: b.status for b in notebook}
    note = None
    if taken.dont_know:
        note = "Pip said it didn't know."
    elif not taken.cited_belief_ids:
        note = "No belief was cited, so this scores 0."
    elif any(status.get(i) != "active" for i in taken.cited_belief_ids):
        note = "The answer relied on a belief Pip does not currently hold, so this scores 0."
    elif marked is None:
        note = "This answer could not be marked, so it scores 0."
    supported = bool(marked and marked.supported and note is None)
    correct = bool(marked and marked.correct and not taken.dont_know)
    earned = set()
    if max_score == 1:
        score = int(supported and correct)
        if score:
            earned.add(0)
    else:
        earned = {i for i in marked.earned_points if 0 <= i < max_score} if supported else set()
        score = len(earned)
    return Mark(
        question_id=taken.question_id, answer="I don't know" if taken.dont_know else taken.answer,
        reasoning=taken.reasoning, cited_belief_ids=[i for i in taken.cited_belief_ids if i in status],
        dont_know=taken.dont_know, supported=supported, correct=correct,
        score=score, max_score=max_score, earned_points=sorted(earned),
        feedback=marked.feedback if marked else "", guard_note=note,
    )
