"""Functional coverage for the shared, curriculum-only study guide cache."""
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event, Lock
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory, study_guides
from app.llm import LLMError
from app.models import Belief, Session
from tests.test_postgres_storage import postgres, postgres_url  # noqa: F401


GUIDE = {
    "title": "Fractions",
    "sections": [{"heading": "Equal parts", "points": ["A denominator counts equal parts."]},
                 {"heading": "Adding", "points": ["Use a common denominator."]}],
    "worked_example": {"question": "What is 1/4 + 2/4?", "steps": ["Add the numerators."], "answer": "3/4"},
    "common_mistake": {"mistake": "Adding the denominators.", "correction": "Keep the common denominator."},
}
SCOPE = {"topic": "Fractions", "subject": "maths", "level": "standard"}
URL = "/api/study-guides"


class GuideModel:
    def __init__(self):
        self.calls = []
        self.error = None
        self.started = None
        self.release = None
        self.lock = Lock()

    def call(self, role, instructions, content, schema, **kwargs):
        with self.lock:
            self.calls.append((role, instructions, content))
        if self.started:
            self.started.set()
            assert self.release.wait(10), "Timed out waiting for the test to release generation"
        if self.error:
            raise self.error
        return schema.model_validate(GUIDE)


def check_shared_cache(client, model):
    profile = str(uuid4())
    bot = memory.ensure_bot(profile, "PrivateName")
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions",
                     subject="maths", level="standard",
                     notebook=[Belief(id="private-idea", text="Private learner note 8192", origin="taught")])
    memory.remember(lesson)
    alias = {**SCOPE, "topic": "adding fractions"}

    before = client.get(URL, params=alias)
    assert before.status_code == 200, before.text
    assert before.json()["topic"] == "Fractions"
    assert before.json()["status"] == "empty"
    assert not model.calls

    first = client.post(URL, params=alias)
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "ready"
    assert first.json()["guide"] == GUIDE
    assert first.json()["cached"] is False
    assert len(model.calls) == 1
    role, instructions, content = model.calls[0]
    assert role == "study_guide"
    sent = instructions + content
    assert set(json.loads(content)) <= {"topic", "subject", "level", "objectives", "focus"}
    assert {"topic", "subject", "level", "objectives"} <= set(json.loads(content))
    for private in (profile, bot["bot_id"], "PrivateName", "private-idea", "Private learner note 8192"):
        assert private not in sent
    assert "Fractions" in content

    for method in (client.get, client.post):
        response = method(URL, params=SCOPE)
        assert response.status_code == 200, response.text
        assert response.json()["guide"] == GUIDE
        assert response.json()["cached"] is True
    assert len(model.calls) == 1


def test_canonical_aliases_share_cache_without_sending_learner_data(monkeypatch):
    model = GuideModel()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        check_shared_cache(client, model)


def test_unknown_topics_never_generate(monkeypatch):
    model = GuideModel()
    monkeypatch.setattr(main, "llm", model)
    unknown = {**SCOPE, "topic": "Unlisted curriculum topic 8192"}
    with TestClient(main.app) as client:
        response = client.get(URL, params=unknown)
        assert response.status_code == 200 and response.json()["status"] == "unsupported"
        assert client.post(URL, params=unknown).status_code == 404
    assert not model.calls


def test_provider_failure_can_be_retried(monkeypatch):
    model = GuideModel()
    model.error = LLMError("Temporary provider failure")
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        failed = client.post(URL, params=SCOPE)
        assert failed.status_code == 503, failed.text
        assert client.get(URL, params=SCOPE).json()["status"] == "empty"
        model.error = None
        retry = client.post(URL, params=SCOPE)
        assert retry.status_code == 200, retry.text
        assert retry.json()["status"] == "ready" and retry.json()["cached"] is False
        assert len(model.calls) == 2


def test_concurrent_generation_uses_one_provider_call(monkeypatch):
    model = GuideModel()
    model.started, model.release = Event(), Event()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client, ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(client.post, URL, params=SCOPE)
        try:
            assert model.started.wait(10)
            pending = client.get(URL, params=SCOPE)
            assert pending.json()["status"] == "generating"
            second = client.post(URL, params={**SCOPE, "topic": "adding fractions"})
            assert second.status_code == 202, second.text
            assert second.json()["status"] == "generating"
        finally:
            model.release.set()
        assert first.result(timeout=10).status_code == 200
        assert client.get(URL, params=SCOPE).json()["status"] == "ready"
    assert len(model.calls) == 1


def test_expired_lease_can_be_reclaimed(monkeypatch):
    model = GuideModel()
    monkeypatch.setattr(main, "llm", model)
    scope = study_guides._scope(**SCOPE)
    pending, old_token = study_guides._reserve(scope)
    assert pending["status"] == "generating" and old_token
    with closing(memory.connect()) as db, db:
        db.execute("UPDATE study_guides SET lease_until=? WHERE scope_key=?",
                   (1, study_guides._key(scope)))
    assert study_guides.read(scope)["status"] == "empty"
    pending, new_token = study_guides._reserve(scope)
    assert pending["status"] == "generating" and new_token != old_token
    study_guides._release(study_guides._key(scope), old_token)
    assert study_guides.read(scope)["status"] == "generating"
    study_guides._release(study_guides._key(scope), new_token)
    with TestClient(main.app) as client:
        response = client.post(URL, params=SCOPE)
        assert response.status_code == 200 and response.json()["status"] == "ready"
    assert len(model.calls) == 1


def test_postgres_shared_cache(postgres, monkeypatch):  # noqa: F811
    model = GuideModel()
    monkeypatch.setattr(main, "llm", model)
    with TestClient(main.app) as client:
        check_shared_cache(client, model)
