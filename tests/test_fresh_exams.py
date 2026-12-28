"""Repeated lessons generate a different live assessment for the same topic."""
from app import brains, engine
from app.models import Session
from tests.test_progressive_scoring import exam_model
from tests.fixture_exams import scored_exam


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
