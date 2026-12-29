"""A profile can be deleted while optional model work is in progress."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import main, memory
from tests import test_learner_checks, test_revision_notes, test_topic_practice


@pytest.mark.parametrize("kind", ["reference", "topic", "revision"])
def test_generation_cannot_publish_after_profile_deletion(kind, monkeypatch):
    profile = str(uuid4())
    test_topic_practice.seed(profile)
    entered, release = Event(), Event()

    class BlockingModel:
        def call(self, role, prompt, source, schema):
            if kind == "reference":
                result = test_learner_checks.output()
            elif kind == "topic":
                result = test_topic_practice.Fake().call(role, prompt, source, schema)
            else:
                result = schema.model_validate(test_revision_notes.revision_payload())
            entered.set()
            assert release.wait(10)
            return result

    monkeypatch.setattr(main, "llm", BlockingModel())
    base = f"/api/profiles/{profile}/bot"
    with TestClient(main.app) as client, ThreadPoolExecutor(max_workers=2) as pool:
        if kind == "reference":
            saved = client.post(base + "/materials", json={**test_topic_practice.PARAMS, "title": "Course",
                                                           "text": test_learner_checks.SOURCE})
            assert saved.status_code == 201
            def generate():
                return client.post(base + f"/materials/{saved.json()['id']}/learner-check",
                                   json={"version": 1, "consent": True})
        elif kind == "topic":
            fp = client.get(base + "/topic-practice", params=test_topic_practice.PARAMS).json()["fingerprint"]
            def generate():
                return client.post(base + "/topic-practice", params=test_topic_practice.PARAMS,
                                   json={"fingerprint": fp, "consent": True})
        else:
            def generate():
                return client.post(base + "/notes/revision", json=test_topic_practice.PARAMS)
        pending = pool.submit(generate)
        assert entered.wait(5)
        deletion = pool.submit(client.post, f"/api/profiles/{profile}/data/delete", json={"confirm": True})
        try:
            assert deletion.result(5).json() == {"ok": True}
        finally:
            release.set()
        assert pending.result(5).status_code == 410
    with closing(memory.connect()) as db:
        for table in ("bots", "topics", "learner_checks", "topic_practice_checks", "revision_notes"):
            assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
