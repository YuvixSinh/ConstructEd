"""Exercise source-based checks on the optional PostgreSQL learner store."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory
from tests.test_learner_checks import Fake, SOURCE
from tests.test_postgres_storage import postgres, postgres_url


def test_postgres_reference_check_lifecycle(postgres, monkeypatch):
    fake = Fake()
    monkeypatch.setattr(main, "llm", fake)
    profile = str(uuid4())
    memory.ensure_bot(profile)
    with TestClient(main.app) as client:
        base = f"/api/profiles/{profile}/bot/materials"
        saved = client.post(base, json={"topic": "Fractions", "subject": "maths", "level": "standard",
                                        "title": "Course", "text": SOURCE})
        assert saved.status_code == 201
        material = saved.json()["id"]
        check = f"{base}/{material}/learner-check"
        generated = client.post(check, json={"version": 1, "consent": True})
        assert generated.status_code == 200, generated.text
        assert client.get(check).json() == generated.json()
        assert client.post(check + "/score", json={"version": 1, "answers": [0, 1, 2, 3, 0]}).json()["score"] == 5
        assert len(fake.calls) == 1
        assert client.delete(f"{base}/{material}").status_code == 200
        assert client.get(check).status_code == 404
