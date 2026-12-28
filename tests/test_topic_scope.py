"""Broad topics should produce a focused, level-appropriate exam."""
import pytest

from app import engine, prompts, views
from app.models import (Agreement, CompareOut, DraftQuestion, ExaminerOut,
                        Session, SolvedAnswer, SolverOut)
from tests.test_engine import FakeLLM, QS, distinct_drafts


def test_examiner_must_return_a_focus_field():
    assert "focus" in ExaminerOut.model_json_schema()["required"]


def test_differentiation_is_scoped_and_exposed_to_teacher():
    question = DraftQuestion(text="Find the derivative of x squared.", is_transfer=False,
                             correct_answer="2x", mark_scheme="One mark for 2x.",
                             mark_points=[f"Point {i}" for i in range(5)])
    output = ExaminerOut(suitable=True, reason="", focus="Differentiating simple powers of x",
                         covers=["Power rule"], assumed_skills=["Arithmetic"], questions=distinct_drafts(question))
    llm = FakeLLM(examiner=output,
                  solver=SolverOut(answers=[SolvedAnswer(question_id=q, answer="2x") for q in QS]),
                  compare=CompareOut(results=[Agreement(question_id=q, agree=True, note="") for q in QS]))
    exam, _ = engine.write_exam(llm, "Differentiation", "challenge", "maths")
    assert exam.focus == "Power rule for polynomials"  # the catalogue supplies the bounded scope
    assert views.public(Session(topic="Differentiation", exam=exam))["focus"] == exam.focus
    assert "broad" in prompts.EXAMINER.lower() and "narrow" in prompts.EXAMINER.lower()


def test_genuinely_unsuitable_topic_still_fails():
    output = ExaminerOut(suitable=False, reason="That topic is unclear.", focus="", covers=[],
                         assumed_skills=[], questions=[])
    with pytest.raises(engine.LLMError, match="unclear"):
        engine.write_exam(FakeLLM(examiner=output), "asdf qwer")
