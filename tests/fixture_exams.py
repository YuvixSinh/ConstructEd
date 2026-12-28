"""Small synthetic objects for unit tests. Never used by the application."""
from app.models import Belief, Exam, Question


def load_exam(name: str):
    topic = "Adding fractions" if name == "fractions" else "Forces and motion"
    questions = [
        Question(id=f"q{i}", text=f"Test question {i}", is_transfer=i > 3,
                 correct_answer=f"Test answer {i}", mark_scheme=f"Test mark {i}",
                 misconception_answer=None)
        for i in range(1, 6)
    ]
    beliefs = [
        Belief(id="b1", text="A basic idea"),
        Belief(id="b2", text="Another basic idea"),
        Belief(id="b3", text="An initial mistaken idea", is_misconception=True),
    ]
    return Exam(topic=topic, focus=topic, covers=["Test coverage"],
                assumed_skills=["Test prerequisite"], questions=questions), beliefs
