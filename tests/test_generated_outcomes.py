import json
from contextlib import closing
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import generated_outcomes, main, memory, outcome_checks
from tests.test_postgres_storage import postgres, postgres_url


class Model:
    available = True

    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def call(self, role, instructions, content, schema):
        self.calls.append((role, content))
        if role == "outcome_draft":
            return schema(questions=[{"prompt": f"Original question {i}?", "options": ["Correct", "Other", "Another"],
                                      "correct_index": 0, "explanation": "Explanation."} for i in range(9)])
        blind = json.loads(content)
        assert len(blind) == 9 and all(set(q) == {"prompt", "options"} for q in blind)
        return schema(answers=[{"correct_index": 0, "ambiguous": self.fail and i == 0} for i in range(9)])


def workflow(monkeypatch):
    model = Model()
    monkeypatch.setattr(main, "llm", model)
    scope = {"topic": "Photosynthesis", "subject": "biology", "level": "standard"}
    profile = str(uuid4())
    with TestClient(main.app) as client:
        resolve = client.get("/api/outcome-checks/resolve", params=scope).json()
        assert resolve["status"] == "prepare"
        prepared = client.post("/api/outcome-checks/prepare", params=scope)
        assert prepared.status_code == 200, prepared.text
        ident = prepared.json()["id"]
        assert prepared.json()["status"] == "ready" and len(model.calls) == 2
        assert client.post("/api/outcome-checks/prepare", params=scope).json()["id"] == ident
        assert len(model.calls) == 2
        path = f"/api/profiles/{profile}/outcome-checks/{ident}"
        start = client.post(path + "/start", json={"method": "usual"}).json()
        assert start["topic"]["basis"] == "ai_checked" and len(start["questions"]) == 3
        assert all(set(q) == {"id", "prompt", "options"} for q in start["questions"])
        with closing(memory.connect()) as db:
            form = start["questions"][0]["id"][0]
            private = generated_outcomes.questions(db, ident, form)
        answers = [{"question_id": q["id"], "option_index": q["correct_index"]} for q in private]
        result = client.post(path + "/submit", json={"submission_id": str(uuid4()), "stage": "baseline",
                                                    "answers": answers}).json()
        assert result["phase"] == "study" and result["scores"]["baseline"]["score"] == 3
        assert client.get("/api/outcome-checks/resolve", params=scope).json()["status"] == "ready"


def test_generated_sqlite(monkeypatch):
    workflow(monkeypatch)


@pytest.mark.parametrize("subject", ["business", "economics", "psychology", "sociology", "religious_studies"])
@pytest.mark.parametrize("level", ["foundation", "standard", "challenge"])
def test_new_subject_checks_can_start_without_model_calls(monkeypatch, subject, level):
    from app import curriculum, outcome_bank

    model = Model()
    monkeypatch.setattr(main, "llm", model)
    topic, = [entry["topic"] for entry in outcome_bank.TOPICS.values()
              if entry["subject"] == subject and entry["level"] == level]
    assert curriculum.lookup(topic, subject, level)
    params = {"topic": topic, "subject": subject, "level": level}
    with TestClient(main.app) as client:
        catalogue = client.get("/api/outcome-checks/catalogue").json()["topics"]
        matches = [entry for entry in catalogue if all(entry[k] == v for k, v in params.items())]
        assert len(matches) == 1 and matches[0]["basis"] == "authored"
        ident = matches[0]["id"]
        start = client.post(f"/api/profiles/{uuid4()}/outcome-checks/{ident}/start", json={"method": "get_it"})
        assert start.status_code == 200, start.text
        assert start.json()["topic"]["subject"] == subject
        assert start.json()["topic"]["level"] == level and len(start.json()["questions"]) == 3
        assert model.calls == []


@pytest.mark.parametrize("subject", ["business", "economics", "psychology", "sociology", "religious_studies"])
@pytest.mark.parametrize("level", ["foundation", "standard", "challenge"])
def test_other_new_subject_topics_can_still_be_prepared(monkeypatch, subject, level):
    from app import curriculum, outcome_bank

    model = Model()
    monkeypatch.setattr(main, "llm", model)
    authored = {entry["topic"] for entry in outcome_bank.TOPICS.values()
                if entry["subject"] == subject and entry["level"] == level}
    topic = next(entry["topic"] for entry in curriculum.topics(subject, level)
                 if entry["topic"] not in authored)
    with TestClient(main.app) as client:
        prepared = client.post("/api/outcome-checks/prepare",
                               params={"topic": topic, "subject": subject, "level": level})
        assert prepared.status_code == 200, prepared.text
        assert prepared.json()["status"] == "ready"
        assert len(model.calls) == 2


def test_generated_postgres(monkeypatch, postgres):
    workflow(monkeypatch)


def test_rejected_generation_releases_lease(monkeypatch):
    monkeypatch.setattr(main, "llm", Model(fail=True))
    params = {"topic": "Photosynthesis", "subject": "biology", "level": "standard"}
    with TestClient(main.app) as client:
        assert client.post("/api/outcome-checks/prepare", params=params).status_code == 503
        assert client.get("/api/outcome-checks/resolve", params=params).json()["status"] == "prepare"
        assert client.get("/api/outcome-checks/resolve", params={**params, "topic": "Unlisted topic xyz"}).json()["status"] == "unsupported"
        assert client.post("/api/outcome-checks/prepare", params={**params, "topic": "Unlisted topic xyz"}).status_code == 404
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM outcome_generated_banks").fetchone()[0] == 0
