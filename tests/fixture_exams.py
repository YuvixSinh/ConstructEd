"""Small synthetic objects for unit tests. Never used by the application."""
from app.models import Belief, Exam, Mark, Question, Sitting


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


def scored_exam(topic):
    return Exam(topic=topic, assumed_skills=[], questions=[
        Question(id=f"q{i}", text=f"Explain example {i}.", is_transfer=i > 5,
                 correct_answer="A reason", mark_scheme="One mark per criterion.",
                 mark_points=[f"Criterion {j}" for j in range(1, 6)])
        for i in range(1, 11)
    ])


def scored_sitting(score):
    return Sitting(notebook=[], marks=[
        Mark(question_id=f"q{i + 1}", answer="An answer", reasoning="Reason",
             cited_belief_ids=[], dont_know=False, supported=True, correct=True,
             score=min(5, max(0, score - 5 * i)), max_score=5, feedback="Feedback")
        for i in range(10)
    ])
