from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, outcome_checks, profile_data
from tests.test_outcome_checks import answers_for
from tests.test_postgres_storage import postgres, postgres_url  # noqa: F401


def reflection_workflow(monkeypatch):
    clock = [1_800_000_000.0]
    monkeypatch.setattr(outcome_checks, "now", lambda: clock[0])
    profile, topic = str(uuid4()), "gcse-fractions"
    path = f"/api/profiles/{profile}/outcome-checks/{topic}"
    with TestClient(main.app) as client:
        first = client.post(path + "/start", json={"method": "usual"}).json()
        answers = answers_for(topic, first)
        answers[0].update(confidence="low", reason="  I used a common denominator.  ")
        body = {"submission_id": str(uuid4()), "stage": "baseline", "answers": answers}
        assert client.post(path + "/submit", json={**body, "answers": [
            {**a, "confidence": "certain"} for a in answers]}).status_code == 422
        assert client.post(path + "/submit", json={**body, "answers": [
            {**a, "reason": "x" * 501} for a in answers]}).status_code == 422
        result = client.post(path + "/submit", json=body)
        assert result.status_code == 200
        assert result.json()["scores"]["baseline"]["score"] == len(answers)
        assert client.post(path + "/submit", json=body).status_code == 200
        changed = [{**a, "reason": "Changed"} if i == 0 else a for i, a in enumerate(answers)]
        assert client.post(path + "/submit", json={**body, "answers": changed}).status_code == 409
        second = client.post(path + "/begin-immediate").json()
        for stage, view in (("immediate", second), ("delayed", None)):
            if view is None:
                clock[0] += outcome_checks.DELAY_SECONDS
                view = client.get(path).json()
            submitted = client.post(path + "/submit", json={"submission_id": str(uuid4()),
                "stage": stage, "answers": answers_for(topic, view)})
            assert submitted.status_code == 200
        complete = submitted.json()
        first_id = answers[0]["question_id"]
        review = next(q for q in complete["review"]["baseline"] if q["id"] == first_id)
        assert review["confidence"] == "low" and review["reason"] == "I used a common denominator."
        assert all("confidence" not in q for q in complete["review"]["immediate"])
        exported = profile_data.export(profile)["memory"]["outcome_submissions"]
        assert any(answer.get("reason") == "I used a common denominator."
                   for row in exported for answer in row["answers"])
        assert profile_data.delete(profile)["ok"]


def test_reflection_workflow(monkeypatch):
    reflection_workflow(monkeypatch)


def test_reflection_workflow_postgres(monkeypatch, postgres):
    reflection_workflow(monkeypatch)
