"""A new bot knows nothing about the topic until the teacher supplies it."""
from app import engine, views
from app.models import Exam, ExaminerOut, Question, Session
from tests.test_engine import FakeLLM


def test_examiner_does_not_generate_starting_beliefs():
    assert "beliefs" not in ExaminerOut.model_json_schema()["properties"]


def test_empty_notebook_has_zero_baseline_without_model_calls():
    class NoCalls:
        def call(self, *args, **kwargs):
            raise AssertionError("An empty brain cannot answer questions")

    exam = Exam(topic="Differentiation", assumed_skills=[], questions=[
        Question(id="q1", text="Differentiate x squared", is_transfer=False,
                 correct_answer="2x", mark_scheme="2x", misconception_answer=None)
    ])
    sitting = engine.sit_exam(NoCalls(), exam, [], final=False)
    assert sitting.score == 0 and sitting.marks[0].dont_know
    s = Session(topic="Differentiation", exam=exam, before=sitting, after=sitting, state="results")
    assert views.results(s)["misconception"] is None


def test_teacher_drawing_is_saved_with_the_session():
    s = Session(topic="Differentiation", state="teaching")
    image = "data:image/png;base64,aGVsbG8="
    engine.teach(FakeLLM(), s, "", image=image)
    restored = Session.model_validate_json(s.model_dump_json())
    assert restored.messages[0].drawing_png == image
    assert "drawing_png" not in views.public(restored)["messages"][0]
