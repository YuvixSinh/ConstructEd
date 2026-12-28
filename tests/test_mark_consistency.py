"""Contradictory full-credit marking must be retried before publishing."""
import pytest

from app import engine
from app.models import Belief, MarkedAnswer, MarkerOut
from tests.fixture_exams import scored_exam
from tests.test_engine import FakeLLM, QS


def test_full_credit_with_incorrect_verdict_requires_retry():
    marker = MarkerOut(marks=[MarkedAnswer(
        question_id=q, supported=True, correct=False, feedback="Incomplete.", earned_points=list(range(5)),
    ) for q in QS], corrections=[])
    with pytest.raises(engine.LLMError, match="mark"):
        engine.sit_exam(FakeLLM(marker=marker), scored_exam("Fractions"),
                        [Belief(id="b3", text="A taught idea", origin="taught")], final=True)


def test_partial_credit_with_incorrect_verdict_is_allowed():
    marker = MarkerOut(marks=[MarkedAnswer(
        question_id=q, supported=True, correct=False, feedback="Partial.", earned_points=[0, 2],
    ) for q in QS], corrections=[])
    sitting = engine.sit_exam(FakeLLM(marker=marker), scored_exam("Fractions"),
                              [Belief(id="b3", text="A taught idea", origin="taught")], final=True)
    assert sitting.score == 20 and sitting.total == 50
