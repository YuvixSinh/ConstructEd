"""Repeated lessons generate a different live assessment for the same topic."""
from contextlib import closing
from uuid import uuid4

import pytest

from app import brains, engine, exam_history
from app.models import Belief, Session
from app.models import RewriteItem, RewriteOut
from tests.test_progressive_scoring import exam_model
from tests.test_engine import FakeLLM
from tests.fixture_exams import scored_exam
from tests.test_postgres_storage import postgres, postgres_url


def test_incomplete_transfer_coverage_is_retried_with_specific_feedback():
    fake = exam_model()
    good = fake.replies["examiner"]
    incomplete = good.model_copy(deep=True)
    for question in incomplete.questions:
        question.is_transfer = False
    fake.replies["examiner"] = [incomplete, good]
    exam, _ = engine.write_exam(fake, "Differentiation", "challenge", "maths")
    assert sum(q.is_transfer for q in exam.questions) >= 4
    contexts = [content for role, content in fake.seen if role == "examiner"]
    assert len(contexts) == 2 and "previous_attempt_issue" in contexts[1]


def test_incomplete_transfer_coverage_cannot_publish_after_retries():
    fake = exam_model()
    incomplete = fake.replies["examiner"].model_copy(deep=True)
    for question in incomplete.questions:
        question.is_transfer = False
    fake.replies["examiner"] = [incomplete.model_copy(deep=True) for _ in range(3)]
    with pytest.raises(engine.LLMError, match="balanced"):
        engine.write_exam(fake, "Differentiation", "challenge", "maths")
    assert sum(role == "examiner" for role, _ in fake.seen) == 3


def test_rewriting_cannot_reduce_transfer_coverage(monkeypatch):
    fake = exam_model()
    original = fake.replies["examiner"]
    original.questions[5].is_transfer = False  # exactly four remain
    replacement = original.questions[6].model_copy(update={"is_transfer": False})
    fake.replies["rewriter"] = RewriteOut(questions=[RewriteItem(question_id="q7", question=replacement)])
    checks = iter([[{"question_id": "q7"}], []])
    monkeypatch.setattr(engine, "check_exam", lambda *_: next(checks))
    with pytest.raises(engine.LLMError, match="complete"):
        engine.write_exam(fake, "Differentiation", "challenge", "maths")


def test_duplicate_generated_exam_is_replaced():
    fake = exam_model()
    first = fake.replies["examiner"]
    second = first.model_copy(deep=True)
    for question in second.questions:
        question.text += " Use a different example."
    fake.replies["examiner"] = [first, second]
    earlier = [q.text for q in first.questions]
    previous = {"signatures": {engine.exam_signature(earlier)}, "questions": earlier}
    exam, _ = engine.write_exam(fake, "Differentiation", "challenge", "maths", previous)
    assert engine.exam_signature([q.text for q in exam.questions]) != engine.exam_signature(earlier)
    assert sum(role == "examiner" for role, _ in fake.seen) == 2
    assert "previous_questions" in fake.seen[0][1]


def test_exam_history_is_scoped_by_profile_topic_and_level():
    session = Session(profile_id="learner-one", topic="Adding fractions", subject="maths", level="standard",
                      exam=scored_exam("Fractions"))
    brains.save(session)
    previous = brains.previous_exams("learner-one", "Fractions", "maths", "standard")
    assert len(previous["signatures"]) == 1 and len(previous["questions"]) == 10
    assert not brains.previous_exams("learner-two", "Fractions", "maths", "standard")["signatures"]
    assert not brains.previous_exams("learner-one", "Fractions", "maths", "challenge")["signatures"]


def test_one_repeated_question_is_rejected_even_when_the_set_is_different():
    fake = exam_model()
    first = fake.replies["examiner"]
    second = first.model_copy(deep=True)
    for question in second.questions:
        question.text += " A new scenario."
    earlier = first.questions[0].text
    second.questions[0].text = "  " + earlier.upper().rstrip(".?!") + "?  "
    third = second.model_copy(deep=True)
    third.questions[0].text += " Explain with a new example."
    fake.replies["examiner"] = [second, third]
    previous = {"signatures": set(), "questions": [], "question_hashes": {exam_history.question_hash(earlier)}}
    exam, _ = engine.write_exam(fake, "Differentiation", "challenge", "maths", previous)
    assert exam.questions[0].text == third.questions[0].text
    contexts = [content for role, content in fake.seen if role == "examiner"]
    assert len(contexts) == 2 and all("generation_id" in c for c in contexts)


def test_repeated_questions_fail_when_generation_retries_are_exhausted():
    fake = exam_model()
    first = fake.replies["examiner"]
    fake.replies["examiner"] = [first.model_copy(deep=True) for _ in range(3)]
    previous = {"signatures": set(), "questions": [first.questions[0].text]}
    with pytest.raises(engine.LLMError, match="fresh"):
        engine.write_exam(fake, "Differentiation", "challenge", "maths", previous)


def test_rewritten_question_cannot_reintroduce_an_old_question(monkeypatch):
    fake = exam_model()
    old = "A previously used question"
    replacement = fake.replies["examiner"].questions[0].model_copy(update={"text": old})
    fake.replies["rewriter"] = RewriteOut(questions=[RewriteItem(question_id="q1", question=replacement)])
    checks = iter([[{"question_id": "q1"}], []])
    monkeypatch.setattr(engine, "check_exam", lambda *_: next(checks))
    previous = {"signatures": set(), "questions": [old]}
    with pytest.raises(engine.LLMError, match="fresh"):
        engine.write_exam(fake, "Differentiation", "challenge", "maths", previous)


def test_history_indexes_all_questions_and_backfills_legacy_exams():
    profile = str(uuid4())
    lessons = [Session(profile_id=profile, topic="Fractions", subject="maths",
                       exam=scored_exam("Fractions")) for _ in range(4)]
    for i, lesson in enumerate(lessons):
        for question in lesson.exam.questions:
            question.text += f" Set {i}."
        brains.save(lesson)
    with closing(brains.connect()) as db, db:
        db.execute("DELETE FROM exam_question_index WHERE brain_id=?", (lessons[0].brain_id,))
        exam_history.initialize(db)
    previous = brains.previous_exams(profile, "Fractions", "maths", "standard")
    assert len(previous["questions"]) == 30
    assert len(previous["question_hashes"]) == 40
    assert exam_history.question_hash(lessons[0].exam.questions[0].text) in previous["question_hashes"]
    assert not brains.previous_exams(str(uuid4()), "Fractions", "maths", "standard")["question_hashes"]


def test_bounded_history_still_rejects_an_old_question():
    profile = str(uuid4())
    lessons = [Session(profile_id=profile, topic="Fractions", subject="maths",
                       exam=scored_exam("Fractions")) for _ in range(4)]
    for i, lesson in enumerate(lessons):
        lesson.created = 1_800_000_000 + i
        for question in lesson.exam.questions:
            question.text += f" Set {i}."
        brains.save(lesson)
    recent = brains.previous_exams(profile, "Fractions", "maths", "standard", bounded=True)
    oldest = lessons[0].exam.questions[0].text
    assert len(recent["signatures"]) == 3 and len(recent["question_hashes"]) == 30
    assert exam_history.question_hash(oldest) not in recent["question_hashes"]
    assert brains.has_previous_questions(recent["history_scope"], [oldest])
    assert not brains.has_previous_questions(recent["history_scope"], ["An unseen question"])
    fake = exam_model()
    first = fake.replies["examiner"]
    first.questions[0].text = oldest
    second = first.model_copy(deep=True)
    second.questions[0].text = "A genuinely new question"
    fake.replies["examiner"] = [first, second]
    exam, _ = engine.write_exam(fake, "Fractions", "standard", "maths", recent)
    assert exam.questions[0].text == "A genuinely new question"
    assert sum(role == "examiner" for role, _ in fake.seen) == 2


def test_final_exam_is_distinct_scoped_and_checkpointed_before_sitting():
    profile = str(uuid4())
    s = Session(profile_id=profile, topic="Fractions", subject="maths", level="standard")

    class FailOnce(FakeLLM):
        fail = True

        def call(self, role, *args, **kwargs):
            if role == "taker" and self.fail:
                self.fail = False
                raise engine.LLMError("Temporary marking failure")
            return super().call(role, *args, **kwargs)

    fake = FailOnce()
    engine.prepare(fake, s)
    initial = s.exam.model_copy(deep=True)
    s.notebook = [Belief(id="b3", text="A fraction names equal parts.", origin="taught")]
    s.state = "examining"
    with pytest.raises(engine.LLMError, match="Temporary"):
        engine.finish(fake, s)
    saved = brains.load(s.brain_id, profile)
    assert saved.initial_exam == initial
    assert saved.exam.focus == initial.focus and saved.exam.covers == initial.covers
    assert saved.exam.assumed_skills == initial.assumed_skills
    assert not ({exam_history.question_hash(q.text) for q in initial.questions}
                & {exam_history.question_hash(q.text) for q in saved.exam.questions})
    assert [q.id for q in saved.exam.questions] == [f"q{i}" for i in range(1, 11)]
    before_calls = sum(role == "examiner" for role, _ in fake.seen)
    engine.finish(fake, saved)
    assert sum(role == "examiner" for role, _ in fake.seen) == before_calls == 2
    assert saved.state == "results"
    brains.save(saved)
    history = brains.previous_exams(profile, "Fractions", "maths", "standard")
    assert len(history["signatures"]) == 2 and len(history["question_hashes"]) == 20
    with closing(brains.connect()) as db:
        ids = {row["brain_id"] for row in db.execute("SELECT brain_id FROM generated_exams WHERE profile_id=?", (profile,))}
    assert ids == {s.brain_id, s.brain_id + ":final"}


def test_final_exam_cannot_reuse_baseline_or_change_scope():
    fake = exam_model()
    first = fake.replies["examiner"]
    second = first.model_copy(deep=True)
    for question in second.questions:
        question.text += " Using a new example."
    second.focus, second.covers, second.assumed_skills = "Different focus", ["Different coverage"], ["Other skill"]
    fake.replies["examiner"] = [first, first.model_copy(deep=True), second]
    s = Session(profile_id=str(uuid4()), topic="Unlisted topic", subject="other")
    engine.prepare(fake, s)
    engine.finish(fake, s)
    assert s.exam.focus == s.initial_exam.focus and s.exam.covers == s.initial_exam.covers
    assert s.exam.assumed_skills == s.initial_exam.assumed_skills
    assert sum(role == "examiner" for role, _ in fake.seen) == 3
    contexts = [text for role, text in fake.seen if role == "examiner"]
    assert "fixed_scope" in contexts[1] and "previous_questions" in contexts[1]


def test_final_exam_checkpoint_and_history_postgres(postgres):
    test_final_exam_is_distinct_scoped_and_checkpointed_before_sitting()
