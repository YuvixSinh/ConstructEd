from fastapi.testclient import TestClient

from app import brains, main
from app.models import Mark, Session, Sitting


def sitting(score: int) -> Sitting:
    mark = Mark(question_id="q1", answer="An answer", reasoning="Reason",
                cited_belief_ids=[], dont_know=False, supported=True,
                correct=bool(score), score=score, feedback="Feedback")
    return Sitting(marks=[mark], notebook=[])


def test_history_and_leaderboard_only_use_real_completed_sessions():
    session = Session(profile_id="learner-one", bot_name="Nova", topic="Rates", state="teaching")
    brains.save(session)
    with TestClient(main.app) as client:
        assert client.get("/api/leaderboard").json()["entries"] == []
        history = client.get("/api/profiles/learner-one/history").json()["brains"]
        assert len(history) == 1 and history[0]["bot_name"] == "Nova"
        assert client.get("/api/profiles/learner-two/history").json()["brains"] == []
        assert client.get(f"/api/brains/{session.brain_id}?profile_id=learner-two").status_code == 404

        session.state = "results"
        session.after = sitting(1)
        brains.save(session)
        entries = client.get("/api/leaderboard").json()["entries"]
        assert len(entries) == 1 and (entries[0]["bot_name"], entries[0]["score"]) == ("Nova", 1)


def test_close_archives_history_without_publishing_an_unfinished_bot():
    session = Session(profile_id="learner-one", bot_name="Orbit", topic="Cells", state="teaching")
    brains.save(session)
    with TestClient(main.app) as client:
        response = client.post(f"/api/brains/{session.brain_id}/close?profile_id=learner-one")
        assert response.status_code == 200
        history = client.get("/api/profiles/learner-one/history").json()["brains"]
        assert history[0]["state"] == "closed"
        assert client.get("/api/leaderboard").json()["entries"] == []
