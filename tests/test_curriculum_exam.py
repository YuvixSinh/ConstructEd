"""Exam generation uses the catalogue when an entry is available."""
import pytest

from app import engine
from app.models import Agreement, CompareOut, DraftQuestion, ExaminerOut, SolvedAnswer, SolverOut
from tests.test_engine import FakeLLM, QS, distinct_drafts


def test_exam_uses_catalogue_focus_and_objectives(monkeypatch):
    entry = {"topic": "Differentiation", "focus": "Power rule for polynomials", "objectives": ["Differentiate powers"],
             "level": "challenge", "subject": "maths", "aliases": [], "source": "Test curriculum"}
    monkeypatch.setattr(engine.curriculum, "lookup", lambda topic, subject, level: entry)
    question = DraftQuestion(text="Differentiate x squared", is_transfer=False, correct_answer="2x",
                             mark_scheme="2x", mark_points=[f"Point {i}" for i in range(5)])
    output = ExaminerOut(suitable=True, reason="", focus="A different focus", covers=["Powers"], assumed_skills=[],
                         questions=distinct_drafts(question))
    llm = FakeLLM(examiner=output, solver=SolverOut(answers=[SolvedAnswer(question_id=q, answer="2x") for q in QS]),
                  compare=CompareOut(results=[Agreement(question_id=q, agree=True, note="") for q in QS]))
    exam, _ = engine.write_exam(llm, "Differentiation", "challenge", "maths")
    context = next(content for role, content in llm.seen if role == "examiner")
    assert "Differentiate powers" in context and "Power rule for polynomials" in context
    assert exam.focus == entry["focus"]


def test_unlisted_topic_remains_available_for_generation(monkeypatch):
    monkeypatch.setattr(engine.curriculum, "lookup", lambda *args: None)
    llm = FakeLLM(examiner=ExaminerOut(suitable=False, reason="Unclear", focus="", covers=[],
                                      assumed_skills=[], questions=[]))
    with pytest.raises(engine.LLMError, match="Unclear"):
        engine.write_exam(llm, "Unlisted topic", "standard", "other")
    assert any(role == "examiner" for role, _ in llm.seen)
