"""Generated exams and leaderboard scores use a 50-mark topic scale."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import brains, engine, guards, main, memory
from app.models import (Agreement, Belief, CompareOut, DraftQuestion, ExaminerOut, Mark, MarkedAnswer, MarkerOut,
                        RewriteItem, RewriteOut, Session, Sitting, SolvedAnswer, SolverOut, TakerOut)
from tests.test_engine import FakeLLM, taken
from tests.fixture_exams import scored_exam, scored_sitting


def exam_model(disputed=False):
    ids = [f"q{i}" for i in range(1, 11)]
    questions = [DraftQuestion(
        text=f"Explain example {i}.", is_transfer=i > 5, correct_answer="A reason",
        mark_scheme="One mark per valid point.", mark_points=[f"Criterion {j}" for j in range(1, 6)],
    ) for i in range(1, 11)]
    return FakeLLM(
        examiner=ExaminerOut(suitable=True, reason="", focus="Power rule", covers=["Powers"],
                             assumed_skills=[], questions=questions),
        solver=SolverOut(answers=[SolvedAnswer(question_id=q, answer="A reason") for q in ids]),
        compare=CompareOut(results=[Agreement(question_id=q, agree=not (disputed and q == "q1"), note="") for q in ids]),
        rewriter=RewriteOut(questions=[RewriteItem(question_id="q1", question=questions[0])]),
    )


def test_generated_exam_contains_fifty_rubric_marks():
    fake = exam_model()
    exam, _ = engine.write_exam(fake, "Differentiation", "challenge", "maths")
    assert len(exam.questions) == 10
    assert all(len(q.mark_points) == 5 for q in exam.questions)
    assert sum(len(q.mark_points) for q in exam.questions) == 50
    context = next(content for role, content in fake.seen if role == "examiner")
    assert "Differentiation" in context and "A-level" in context


def test_unresolved_dispute_cannot_publish_a_short_exam():
    with pytest.raises(engine.LLMError):
        engine.write_exam(exam_model(disputed=True), "Differentiation", "challenge", "maths")


def test_partial_credit_counts_unique_valid_supported_points():
    belief = Belief(id="b1", text="A taught idea", origin="taught")
    answer = taken("q1", cites=("b1",))
    marked = MarkedAnswer(question_id="q1", supported=True, correct=True, feedback="",
                          earned_points=[0, 1, 1, -1, 5, 99])
    result = guards.final_mark(answer, marked, [belief])
    assert result.max_score == 5 and result.score == 2
    unsupported = marked.model_copy(update={"supported": False})
    assert guards.final_mark(answer, unsupported, [belief]).score == 0
    assert guards.final_mark(taken("q1", cites=("missing",)), marked, [belief]).score == 0


@pytest.mark.parametrize("stage", ["taker", "marker"])
@pytest.mark.parametrize("problem", ["missing", "duplicate", "unknown"])
def test_incomplete_exam_responses_cannot_publish_results(stage, problem):
    exam = scored_exam("Fractions")
    answers = [taken(q.id, cites=("b1",)) for q in exam.questions]
    marks = [MarkedAnswer(question_id=q.id, supported=True, correct=True, feedback="",
                          earned_points=list(range(5))) for q in exam.questions]
    items = answers if stage == "taker" else marks
    if problem == "missing":
        items.pop()
    elif problem == "duplicate":
        items[-1] = items[0]
    else:
        items[-1] = items[-1].model_copy(update={"question_id": "q99"})
    fake = FakeLLM(taker=TakerOut(answers=answers), marker=MarkerOut(marks=marks, corrections=[]))
    with pytest.raises(engine.LLMError):
        engine.sit_exam(fake, exam, [Belief(id="b1", text="A taught idea", origin="taught")], final=True)


def test_best_per_topic_accumulates_without_repeat_farming_and_reset_clears():
    profile, other = str(uuid4()), str(uuid4())
    bot = memory.ensure_bot(profile, "Nova")
    other_bot = memory.ensure_bot(other, "Orbit")

    def complete(profile_id, identity, topic, level, score):
        session = Session(profile_id=profile_id, bot_id=identity["bot_id"], bot_name=identity["bot_name"],
                          topic=topic, subject="maths", level=level, state="results",
                          exam=scored_exam(topic), after=scored_sitting(score))
        brains.save(session)

    with TestClient(main.app) as client:
        def entry(bot_id):
            return next(r for r in client.get("/api/leaderboard").json()["entries"] if r["bot_id"] == bot_id)

        complete(profile, bot, "Adding fractions", "standard", 30)
        assert entry(bot["bot_id"])["points"] == 30
        complete(profile, bot, "Fractions", "standard", 20)
        assert entry(bot["bot_id"])["points"] == 30
        complete(profile, bot, "Fractions", "standard", 40)
        assert entry(bot["bot_id"])["points"] == 40
        complete(profile, bot, "Differentiation", "challenge", 25)
        row = entry(bot["bot_id"])
        assert (row["points"], row["topics_completed"], row["best_score"], row["total"]) == (65, 2, 40, 50)
        complete(other, other_bot, "Fractions", "standard", 15)
        assert entry(other_bot["bot_id"])["points"] == 15
        progression = client.get(f"/api/profiles/{profile}/bot").json()["progression"]
        assert sorted(r["best_score"] for r in progression) == [25, 40]
        assert client.post(f"/api/profiles/{profile}/bot/reset", json={}).status_code == 200
        rows = client.get("/api/leaderboard").json()["entries"]
        assert [r["bot_id"] for r in rows] == [other_bot["bot_id"]]
        assert client.get(f"/api/profiles/{profile}/bot").json()["progression"] == []


def test_incomplete_or_non_fifty_mark_results_do_not_publish():
    profile = str(uuid4())
    bot = memory.ensure_bot(profile, "Nova")
    exam = scored_exam("Fractions")
    sitting = scored_sitting(30)
    sitting.marks.pop()
    session = Session(profile_id=profile, bot_id=bot["bot_id"], bot_name=bot["bot_name"],
                      topic="Fractions", subject="maths", state="results", exam=exam, after=sitting)
    brains.save(session)
    assert brains.leaderboard()["entries"] == []
    session.after = scored_sitting(30)
    session.exam.questions[0].mark_points = ["Only one point"]
    brains.save(session)
    assert brains.leaderboard()["entries"] == []
