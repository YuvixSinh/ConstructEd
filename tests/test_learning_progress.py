"""Progress is read-only, profile-scoped, bounded and separates result types."""
from contextlib import closing
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import authored_practice, brains, learning_progress, memory, topic_practice
from app.models import Belief, Session
from tests.test_postgres_storage import postgres, postgres_url


def seed():
    profile, other = str(uuid4()), str(uuid4())
    bot = memory.ensure_bot(profile)["bot_id"]
    other_bot = memory.ensure_bot(other)["bot_id"]
    for ident, topic in ((profile, "Fractions"), (profile, "Geometry"), (other, "Private topic")):
        owner = bot if ident == profile else other_bot
        memory.remember(Session(profile_id=ident, bot_id=owner, topic=topic, subject="maths",
            notebook=[Belief(id="b1", text="A taught idea about " + topic, origin="taught")]))
    fraction = memory.topic_key("Fractions", "maths", "standard")[0]
    geometry = memory.topic_key("Geometry", "maths", "standard")[0]
    with closing(memory.connect()) as db, db:
        topic_practice.initialize(db)
        learning_progress.initialize(db)
        db.execute("UPDATE topics SET updated_at=100 WHERE bot_id=?", (bot,))
        db.execute("UPDATE review_schedule SET due_at=150 WHERE bot_id=?", (bot,))
        db.execute("""INSERT INTO review_attempts VALUES (?, ?, ?, ?, ?, ?, ?)""",
                   (str(uuid4()), bot, fraction, "hard", "private recall", 200, 400))
        db.execute("""UPDATE review_schedule SET due_at=400, last_reviewed=200
            WHERE bot_id=? AND topic_key=?""", (bot, fraction))
        for key, stamp, score in ((fraction, 300, 4), (fraction, 500, 3), (geometry, 450, 5),
                                  (fraction, 900, 5)):
            owner = other_bot if stamp == 900 else bot
            db.execute("INSERT INTO topic_practice_attempts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (str(uuid4()), owner, key, "f" * 64, "00000", score, 5, stamp, 1))
    with closing(brains.connect()) as db, db:
        db.execute("INSERT INTO topic_scores VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (profile, fraction, bot, "brain", "Fractions", "maths", "standard", 32, 50, 350))
        db.execute("INSERT INTO leaderboard_totals VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                   (profile, "all", 32, 1, 32, "Fractions", "standard", 350))
    return profile, other, fraction, geometry


def check_overview():
    profile, other, fraction, geometry = seed()
    data = learning_progress.overview(profile, limit=2, recent=5, now=350)
    assert data["summary"] == {"saved_topics": 2, "reviews_due": 1, "reviews_completed": 1,
        "practice_attempts": 3, "practiced_topics": 2, "worked_practice_attempts": 0,
        "worked_practice_topics": 0, "bot_assessed_topics": 1, "bot_points": 32}
    assert [t["topic_key"] for t in data["topics"]] == [fraction, geometry]
    first = data["topics"][0]
    assert first["practice"] == {"attempts": 2, "latest": {"score": 3, "total": 5, "completed_at": 500}}
    assert first["review"]["last_rating"] == "hard" and not first["review"]["due"]
    assert first["bot_assessment"] == {"best_score": 32, "total": 50, "at": 350}
    assert data["next_review"]["topic_key"] == geometry and data["next_review"]["due"]
    assert [e["kind"] for e in data["activity"][:3]] == ["learner_practice", "learner_practice", "bot_assessment"]
    assert not data["has_more"]
    assert learning_progress.overview(profile, limit=1, recent=1, now=350)["has_more"]
    assert learning_progress.overview(other, now=350)["summary"]["practice_attempts"] == 1
    empty = learning_progress.overview(str(uuid4()), now=350)
    assert not empty["topics"] and not empty["activity"] and empty["next_review"] is None
    assert empty["summary"]["practice_attempts"] == 0
    # A completed bot check can outlive the corresponding saved notebook.
    # It must never imply that notes or learner practice can be opened.
    score_only = "maths:standard:algebra"
    with closing(brains.connect()) as db, db:
        db.execute("INSERT INTO topic_scores VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (profile, score_only, "bot", "brain2", "Algebra", "maths", "standard", 40, 50, 600))
    bounded = learning_progress.overview(profile, limit=1, recent=1, now=350)
    assert len(bounded["topics"]) == len(bounded["activity"]) == 1 and bounded["has_more"]
    assert bounded["topics"][0]["topic_key"] == score_only
    assert bounded["topics"][0]["taught_at"] is None
    assert bounded["topics"][0]["bot_assessment"]["best_score"] == 40
    app = FastAPI()
    app.include_router(learning_progress.router)
    with TestClient(app) as client:
        path = f"/api/profiles/{profile}/learning-progress"
        assert client.get(path).status_code == 200
        assert client.get(path + "?limit=51").status_code == 422
        assert client.get(path + "?recent=0").status_code == 422


def test_progress_sqlite():
    check_overview()


def test_progress_postgres(postgres):
    check_overview()


def check_worked_practice_without_notebook():
    profile, other = str(uuid4()), str(uuid4())
    topic = authored_practice.bank()["topics"][0]
    selected = authored_practice._questions(topic, None)
    with closing(memory.connect()) as db, db:
        for owner, stamp, score in ((profile, 100, 2), (profile, 200, 3), (other, 300, 4)):
            db.execute("INSERT INTO authored_practice_attempts VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                       (owner, str(uuid4()), topic["id"], "{}", "{}", score, len(selected), stamp))
    data = learning_progress.overview(profile, now=350)
    assert data["summary"]["worked_practice_attempts"] == 2
    assert data["summary"]["worked_practice_topics"] == 1
    assert data["summary"]["saved_topics"] == 0
    row = data["topics"][0]
    assert row["topic"] == "Differentiation" and row["taught_at"] is None
    assert row["worked_practice"]["attempts"] == 2
    assert row["worked_practice"]["latest"]["score"] == 3
    assert data["activity"][0]["kind"] == "worked_practice"
    assert learning_progress.overview(other, now=350)["summary"]["worked_practice_attempts"] == 1


def test_worked_practice_appears_without_a_taught_notebook():
    check_worked_practice_without_notebook()


def test_worked_practice_appears_without_a_taught_notebook_postgres(postgres):
    check_worked_practice_without_notebook()


def test_older_worked_practice_is_included_for_a_recently_taught_topic():
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)["bot_id"]
    memory._store(bot, "Differentiation", "maths", "challenge",
                  [Belief(id="older", text="A derivative gives a gradient.", origin="taught")], [])
    topics = authored_practice.bank()["topics"]
    with closing(memory.connect()) as db, db:
        for index, topic in enumerate(topics):
            db.execute("INSERT INTO authored_practice_attempts VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                       (profile, str(uuid4()), topic["id"], "{}", "{}", 2, 4, index + 1))
    data = learning_progress.overview(profile, limit=1)
    assert data["topics"][0]["topic"] == "Differentiation"
    assert data["topics"][0]["worked_practice"]["latest"]["score"] == 2
