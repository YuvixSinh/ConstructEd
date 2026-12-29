"""Topic practice uses only active taught ideas, with no provider calls on reads."""
import threading
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main, memory, topic_practice
from app.learner_checks import CheckOutput
from app.llm import LLMError
from app.models import Belief, Session
from tests.test_postgres_storage import postgres, postgres_url


IDEAS = [
    "A fraction represents a part of a whole.",
    "The numerator counts the selected equal parts.",
    "The denominator describes the number of equal parts.",
    "Equivalent fractions have the same value.",
    "Multiplying both terms by the same number preserves value.",
]


class Fake:
    def __init__(self):
        self.calls = []
        self.error = None

    def call(self, role, prompt, source, schema):
        self.calls.append((role, prompt, source, schema))
        if self.error:
            raise self.error
        lines = source.splitlines()
        return CheckOutput(questions=[{
            "question": f"Which description matches idea number {i + 1}?",
            "options": ["One", "Two", "Three", "Four"],
            "correct_option": i % 4,
            "quote": lines[i % len(lines)][:180],
        } for i in range(5)])


def seed(profile, ideas=IDEAS):
    bot = memory.ensure_bot(profile)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", subject="maths",
                     notebook=[Belief(id=f"b{i}", text=text, origin="taught") for i, text in enumerate(ideas)])
    memory.remember(lesson)
    return bot, lesson


def save(lesson):
    memory.remember(lesson)


@pytest.fixture
def setup(monkeypatch):
    fake = Fake()
    monkeypatch.setattr(main, "llm", fake)
    with closing(memory.connect()) as db:
        topic_practice.initialize(db)
    profile = str(uuid4())
    bot, lesson = seed(profile)
    app = FastAPI()
    app.include_router(topic_practice.router)
    with TestClient(app) as client:
        yield client, fake, profile, bot, lesson


def url(profile):
    return f"/api/profiles/{profile}/bot/topic-practice"


PARAMS = {"topic": "Fractions", "subject": "maths", "level": "standard"}


def get(client, profile):
    return client.get(url(profile), params=PARAMS).json()


def generate(client, profile, fingerprint, consent=True):
    return client.post(url(profile), params=PARAMS, json={"fingerprint": fingerprint, "consent": consent})


def score(client, profile, fingerprint, attempt, answers=None):
    return client.post(url(profile) + "/score", params=PARAMS, json={
        "fingerprint": fingerprint, "attempt_id": attempt, "answers": answers or [0, 1, 2, 3, 0]})


def test_opt_in_cache_score_and_isolation(setup):
    client, fake, profile, _, _ = setup
    initial = get(client, profile)
    assert initial["status"] == "missing" and initial["idea_count"] == 5
    assert initial["source_chars"] == len("\n".join(IDEAS))
    fp = initial["fingerprint"]
    assert not fake.calls
    assert generate(client, profile, fp, False).status_code == 422
    assert client.post(url(profile), params=PARAMS, json={"fingerprint": fp}).status_code == 422
    ready = generate(client, profile, fp).json()
    assert ready["status"] == "ready" and len(ready["questions"]) == 5
    assert all(set(q) == {"question", "options"} for q in ready["questions"])
    assert ready["progress"] == {"attempts": 0, "latest": None}
    assert fake.calls[0][0] == "learner_check" and fake.calls[0][2] == "\n".join(IDEAS)
    assert "may contain errors" in fake.calls[0][1]
    assert generate(client, profile, fp).json() == get(client, profile) == ready
    attempt = str(uuid4())
    first = score(client, profile, fp, attempt).json()
    assert first["score"] == first["total"] == 5 and first["attempts"] == 1
    assert first["results"][0]["quote"] == IDEAS[0]
    assert score(client, profile, fp, attempt).json() == first
    assert score(client, profile, fp, attempt, [1, 1, 2, 3, 0]).status_code == 409
    assert score(client, profile, fp, str(uuid4()), [1, 1, 2, 3, 0]).json()["score"] == 4
    assert get(client, profile)["progress"]["attempts"] == 2
    other = str(uuid4())
    assert get(client, other)["status"] == "unavailable"
    assert score(client, other, fp, str(uuid4())).status_code == 409
    assert len(fake.calls) == 1


def test_active_distinct_taught_ideas_and_bounds(setup):
    client, fake, profile, _, lesson = setup
    lesson.notebook = [Belief(id="a", text=IDEAS[0], origin="taught"),
                       Belief(id="b", text=IDEAS[0].upper(), origin="taught"),
                       Belief(id="c", text=IDEAS[1], origin="taught", status="doubted"),
                       Belief(id="d", text=IDEAS[2], origin="starting"),
                       Belief(id="e", text=IDEAS[3], origin="taught", status="replaced")]
    save(lesson)
    result = get(client, profile)
    assert result["status"] == "unavailable" and result["idea_count"] == 1
    assert result["fingerprint"] is None and not fake.calls
    lesson.notebook = [Belief(id=f"b{i}", text=f"Idea {i}: " + "x" * 290, origin="taught") for i in range(70)]
    save(lesson)
    result = get(client, profile)
    assert result["status"] == "missing" and result["idea_count"] <= 40 and result["source_chars"] <= 12000
    assert generate(client, profile, result["fingerprint"]).status_code == 200
    assert len(fake.calls[0][2]) <= 12000


def test_changed_snapshot_rejects_old_generation_and_scores(setup):
    client, fake, profile, _, lesson = setup
    fp = get(client, profile)["fingerprint"]
    assert generate(client, profile, fp).status_code == 200
    lesson.notebook[0].text += " Updated."
    save(lesson)
    new = get(client, profile)
    assert new["status"] == "missing" and new["fingerprint"] != fp
    assert generate(client, profile, fp).status_code == 409
    assert score(client, profile, fp, str(uuid4())).status_code == 409
    assert len(fake.calls) == 1
    assert generate(client, profile, new["fingerprint"]).status_code == 200
    assert len(fake.calls) == 2


def test_concurrent_generation_and_source_change(setup, monkeypatch):
    client, fake, profile, _, lesson = setup
    fp = get(client, profile)["fingerprint"]
    entered, release = threading.Event(), threading.Event()
    original = fake.call

    def slow(*args):
        entered.set()
        assert release.wait(5)
        return original(*args)

    monkeypatch.setattr(fake, "call", slow)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(generate, client, profile, fp)
        try:
            assert entered.wait(5)
            assert get(client, profile)["status"] == "generating"
            assert generate(client, profile, fp).json()["status"] == "generating"
            lesson.notebook[0].text += " Changed during generation."
            save(lesson)
        finally:
            release.set()
        assert future.result(5).status_code == 409
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM topic_practice_checks WHERE fingerprint=?", (fp,)).fetchone()[0] == 0
    assert get(client, profile)["status"] == "missing"


def test_errors_and_expired_reservations_are_retryable(setup):
    client, fake, profile, bot, _ = setup
    fp = get(client, profile)["fingerprint"]
    fake.error = LLMError("Provider unavailable")
    assert generate(client, profile, fp).status_code == 503
    assert get(client, profile)["status"] == "missing"
    fake.error = None
    with closing(memory.connect()) as db, db:
        key = memory.topic_key("Fractions", "maths", "standard")[0]
        db.execute("INSERT INTO topic_practice_checks VALUES (?, ?, ?, 'generating', 'old', 0, NULL)",
                   (bot["bot_id"], key, fp))
    assert get(client, profile)["status"] == "missing"
    assert generate(client, profile, fp).json()["status"] == "ready"


def test_invalid_quotes_are_not_cached(setup, monkeypatch):
    client, fake, profile, _, _ = setup
    fp = get(client, profile)["fingerprint"]
    original = fake.call

    def invalid(*args):
        result = original(*args)
        result.questions[0].quote = "A quote absent from the taught notes."
        return result

    monkeypatch.setattr(fake, "call", invalid)
    assert generate(client, profile, fp).status_code == 502
    assert get(client, profile)["status"] == "missing"


def test_reset_clears_practice_for_only_the_reset_bot(setup):
    from app import memory_api

    client, _, profile, bot, _ = setup
    other = str(uuid4())
    other_bot, _ = seed(other)
    fp = get(client, profile)["fingerprint"]
    other_fp = get(client, other)["fingerprint"]
    assert generate(client, profile, fp).status_code == 200
    assert generate(client, other, other_fp).status_code == 200
    assert score(client, profile, fp, str(uuid4())).status_code == 200
    assert score(client, other, other_fp, str(uuid4())).status_code == 200
    memory_api.reset_bot(profile)
    assert get(client, profile)["status"] == "unavailable"
    assert get(client, other)["status"] == "ready"
    with closing(memory.connect()) as db:
        for table in ("topic_practice_checks", "topic_practice_attempts"):
            assert db.execute(f"SELECT COUNT(*) FROM {table} WHERE bot_id=?", (bot["bot_id"],)).fetchone()[0] == 0
            assert db.execute(f"SELECT COUNT(*) FROM {table} WHERE bot_id=?", (other_bot["bot_id"],)).fetchone()[0] == 1


def test_old_development_schema_drops_duplicate_source():
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE topic_practice_checks (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, fingerprint TEXT NOT NULL,
            status TEXT NOT NULL, generation_id TEXT NOT NULL, started_at REAL NOT NULL,
            source TEXT NOT NULL, payload TEXT, PRIMARY KEY(bot_id, topic_key, fingerprint))""")
        db.execute("INSERT INTO topic_practice_checks VALUES ('bot', 'topic', 'fp', 'ready', 'gen', 1, 'old source', '{}')")
        topic_practice.initialize(db)
        topic_practice.initialize(db)
        assert "source" not in {r["name"] for r in db.execute("PRAGMA table_info(topic_practice_checks)")}
        assert db.execute("SELECT payload FROM topic_practice_checks").fetchone()[0] == "{}"


def test_postgres_topic_practice_round_trip(postgres, monkeypatch):
    fake = Fake()
    monkeypatch.setattr(main, "llm", fake)
    with closing(memory.connect()) as db:
        topic_practice.initialize(db)
    profile = str(uuid4())
    seed(profile)
    app = FastAPI()
    app.include_router(topic_practice.router)
    with TestClient(app) as client:
        fp = get(client, profile)["fingerprint"]
        assert generate(client, profile, fp).json()["status"] == "ready"
        attempt = str(uuid4())
        result = score(client, profile, fp, attempt).json()
        assert result["score"] == 5 and score(client, profile, fp, attempt).json() == result
        assert get(client, profile)["progress"]["attempts"] == 1
