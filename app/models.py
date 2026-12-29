"""Data models. The *Out classes are the structured outputs the AI model must return."""
from __future__ import annotations

import time
import uuid
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Confidence = Literal["low", "medium", "high"]
Op = Literal["add", "strengthen", "doubt", "replace"]
Evidence = Literal["answer_only", "rule", "reason", "example", "counterexample"]
Level = Literal["foundation", "standard", "challenge"]
Subject = Literal["maths", "science", "biology", "chemistry", "physics", "computing", "english", "history", "geography",
                  "business", "economics", "psychology", "sociology", "religious_studies", "french", "spanish", "german", "other"]
TeachingMinutes = Literal[5, 10, 15]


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
    history: list[Change] = Field(default_factory=list)


class Question(BaseModel):
    id: str
    text: str
    is_transfer: bool
    correct_answer: str
    mark_scheme: str
    mark_points: list[str] = Field(default_factory=list)

    @property
    def max_score(self) -> int:
        return len(self.mark_points) or 1


class CurriculumMatch(BaseModel):
    topic: str
    subject: Subject
    level: Level
    focus: str
    objectives: list[str]
    aliases: list[str] = Field(default_factory=list)
    source: str


class Exam(BaseModel):
    topic: str
    focus: str = ""  # bounded scope of the generated lesson
    curriculum: CurriculumMatch | None = None
    covers: list[str] = Field(default_factory=list)  # shown to the teacher, never to the bot
    assumed_skills: list[str]
    questions: list[Question]


class Message(BaseModel):
    id: str
    lesson_id: str | None = None
    role: Literal["teacher", "pip"]
    text: str
    has_drawing: bool = False
    drawing_png: str | None = None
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
    max_score: int = 5
    earned_points: list[int] = Field(default_factory=list)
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

    @model_validator(mode="before")
    @classmethod
    def legacy_scale(cls, value):
        # Older saved sittings used one mark per question and had no max_score.
        if isinstance(value, dict) and isinstance(value.get("marks"), list) and len(value["marks"]) <= 5:
            value = {**value, "marks": [{"max_score": 1, **m} if isinstance(m, dict) else m for m in value["marks"]]}
        return value

    @property
    def score(self) -> int:
        return sum(m.score for m in self.marks)

    @property
    def total(self) -> int:
        return sum(m.max_score for m in self.marks)


class Progression(BaseModel):
    previous_best: int
    best_score: int
    points_gained: int
    points: int
    topics_completed: int
    total: int = 50


class PendingDrawing(BaseModel):
    text: str = ""
    image: str
    description: str
    focus: list[float] | None = None


class Session(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    brain_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    bot_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    profile_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    round_start_messages: int = 0
    created: float = Field(default_factory=time.time)
    mode: Literal["live"] = "live"
    practice_mode: Literal["quick", "exam"] = "exam"
    state: Literal["preparing", "teaching", "reflecting", "examining", "results", "error"] = "preparing"
    error: str | None = None
    failed_step: Literal["preparing", "examining"] | None = None
    topic: str
    bot_name: str = "Pip"
    level: Level = "standard"
    subject: Subject = "other"
    teaching_minutes: TeachingMinutes = 10
    teaching_started_at: float | None = None
    teaching_deadline: float | None = None
    exam: Exam | None = None
    initial_exam: Exam | None = None  # preserved baseline when a fresh final exam is generated
    quick_scope: CurriculumMatch | None = None
    reflection: str | None = None
    notebook: list[Belief] = Field(default_factory=list)
    messages: list[Message] = Field(default_factory=list)
    pending_drawing: PendingDrawing | None = None
    before: Sitting | None = None
    after: Sitting | None = None
    progression: Progression | None = None
    rejected_changes: list[str] = Field(default_factory=list)


# ---------- structured outputs ----------
class DraftQuestion(BaseModel):
    text: str
    is_transfer: bool
    correct_answer: str
    mark_scheme: str
    mark_points: list[str] = Field(description="Five distinct, independently assessable one-mark criteria")


class ExaminerOut(BaseModel):
    suitable: bool
    reason: str
    focus: str
    covers: list[str]
    assumed_skills: list[str]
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


class TeachingTurnOut(UpdaterOut):
    reply: str
    drawing_needs_confirmation: bool
    drawing_focus: list[float] | None = None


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
    earned_points: list[int] = Field(description="Zero-based indices of criteria earned by the supported answer")


class MarkerOut(BaseModel):
    marks: list[MarkedAnswer]
    corrections: list[Correction]
