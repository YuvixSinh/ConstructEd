"""Data models. The *Out classes are the structured outputs the AI model must return."""
from __future__ import annotations

import time
import uuid
from typing import Literal

from pydantic import BaseModel, Field

Confidence = Literal["low", "medium", "high"]
Op = Literal["add", "strengthen", "doubt", "replace"]
Evidence = Literal["answer_only", "rule", "reason", "example", "counterexample"]
Level = Literal["foundation", "standard", "challenge"]
Subject = Literal["maths", "science", "other"]


# ---------- stored state ----------
class Change(BaseModel):
    message_id: str
    op: Op
    before: str | None = None
    after: str | None = None
    evidence_type: Evidence
    quote: str
    from_drawing: bool = False


class Belief(BaseModel):
    id: str
    text: str
    confidence: Confidence = "medium"
    status: Literal["active", "doubted", "replaced"] = "active"
    origin: Literal["starting", "taught"] = "starting"
    source_message_id: str | None = None
    replaced_by: str | None = None
    is_misconception: bool = False  # server only: never sent to the updater, chat or exam taker
    history: list[Change] = Field(default_factory=list)


class Question(BaseModel):
    id: str
    text: str
    is_transfer: bool
    correct_answer: str
    mark_scheme: str
    misconception_answer: str | None


class Exam(BaseModel):
    topic: str
    covers: list[str] = Field(default_factory=list)  # shown to the teacher, never to the bot
    assumed_skills: list[str]
    questions: list[Question]


class Message(BaseModel):
    id: str
    role: Literal["teacher", "pip"]
    text: str
    has_drawing: bool = False
    drawing_description: str | None = None
    face: Literal["curious", "confused", "gotit"] | None = None


class Mark(BaseModel):
    question_id: str
    answer: str
    reasoning: str
    cited_belief_ids: list[str]
    dont_know: bool
    supported: bool
    correct: bool
    score: int
    feedback: str
    guard_note: str | None = None


class Correction(BaseModel):
    belief_id: str
    correct_version: str
    why: str


class Sitting(BaseModel):
    marks: list[Mark]
    corrections: list[Correction] = Field(default_factory=list)
    notebook: list[Belief]  # snapshot at the time of the exam

    @property
    def score(self) -> int:
        return sum(m.score for m in self.marks)


class Session(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    created: float = Field(default_factory=time.time)
    mode: Literal["live", "demo"] = "live"
    state: Literal["preparing", "teaching", "examining", "results", "error"] = "preparing"
    error: str | None = None
    failed_step: Literal["preparing", "examining"] | None = None
    topic: str
    bot_name: str = "Pip"
    level: Level = "standard"
    subject: Subject = "other"
    featured: str | None = None
    exam: Exam | None = None
    notebook: list[Belief] = Field(default_factory=list)
    messages: list[Message] = Field(default_factory=list)
    before: Sitting | None = None
    after: Sitting | None = None
    rejected_changes: list[str] = Field(default_factory=list)


# ---------- structured outputs ----------
class DraftBelief(BaseModel):
    text: str
    is_misconception: bool


class DraftQuestion(BaseModel):
    text: str
    is_transfer: bool
    correct_answer: str
    mark_scheme: str
    misconception_answer: str | None


class ExaminerOut(BaseModel):
    suitable: bool
    reason: str
    covers: list[str]
    assumed_skills: list[str]
    beliefs: list[DraftBelief]
    questions: list[DraftQuestion]


class SolvedAnswer(BaseModel):
    question_id: str
    answer: str


class SolverOut(BaseModel):
    answers: list[SolvedAnswer]


class Agreement(BaseModel):
    question_id: str
    agree: bool
    note: str


class CompareOut(BaseModel):
    results: list[Agreement]


class RewriteItem(BaseModel):
    question_id: str
    question: DraftQuestion


class RewriteOut(BaseModel):
    questions: list[RewriteItem]


class ProposedChange(BaseModel):
    op: Op
    belief_id: str | None
    new_text: str | None
    evidence_type: Evidence
    quote: str


class UpdaterOut(BaseModel):
    drawing_description: str | None
    changes: list[ProposedChange]


class ChatOut(BaseModel):
    reply: str


class TakenAnswer(BaseModel):
    question_id: str
    reasoning: str
    cited_belief_ids: list[str]
    dont_know: bool
    answer: str


class TakerOut(BaseModel):
    answers: list[TakenAnswer]


class MarkedAnswer(BaseModel):
    question_id: str
    supported: bool
    correct: bool
    feedback: str


class MarkerOut(BaseModel):
    marks: list[MarkedAnswer]
    corrections: list[Correction]
