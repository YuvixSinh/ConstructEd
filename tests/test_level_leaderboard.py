"""Leaderboard totals can be restricted to a curriculum level."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app import brains, main, memory
from app.models import Session
from tests.fixture_exams import scored_exam, scored_sitting


def test_level_filter_recomputes_points_and_topic_count():
    profile = str(uuid4())
    bot = memory.ensure_bot(profile, "Nova")
    for topic, level, score in [("Fractions", "foundation", 20), ("Fractions", "standard", 30),
                                ("Differentiation", "standard", 15), ("Algebra", "challenge", 40)]:
        brains.save(Session(profile_id=profile, bot_id=bot["bot_id"], bot_name="Nova", topic=topic,
                            subject="maths", level=level, state="results", exam=scored_exam(topic),
                            after=scored_sitting(score)))
    with TestClient(main.app) as client:
        all_levels = client.get("/api/leaderboard").json()["entries"][0]
        standard = client.get("/api/leaderboard", params={"level": "standard"}).json()["entries"][0]
        assert (all_levels["points"], all_levels["topics_completed"]) == (105, 4)
        assert (standard["points"], standard["topics_completed"], standard["best_score"]) == (45, 2, 30)
        assert client.get("/api/leaderboard", params={"level": "invalid"}).status_code == 422
