from contextlib import closing
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory, pilot_feedback
from tests.test_postgres_storage import postgres, postgres_url


def test_feedback_is_optional_editable_removable_and_profile_scoped():
    profile, other = str(uuid4()), str(uuid4())
    url = f"/api/profiles/{profile}/bot/pilot-feedback"
    other_url = f"/api/profiles/{other}/bot/pilot-feedback"
    body = {"usefulness": 4, "reuse": "yes", "monthly_price": "gbp_1_3", "main_barrier": "accuracy"}
    with TestClient(main.app) as client:
        assert client.get(url).status_code == 404
        memory.ensure_bot(profile)
        memory.ensure_bot(other)
        assert client.get(url).json() == {"feedback": None}
        assert client.put(url, json=body).json() == {"feedback": body}
        assert client.get(other_url).json() == {"feedback": None}
        changed = {**body, "usefulness": 2, "reuse": "maybe", "monthly_price": "free_only"}
        assert client.put(url, json=changed).status_code == 200
        assert client.get(url).json()["feedback"] == changed
        assert client.put(url, json={**body, "usefulness": 6}).status_code == 422
        assert client.put(url, json={**body, "monthly_price": "anything"}).status_code == 422
        assert client.put(url, json={**body, "name": "not requested"}).status_code == 422
        with closing(memory.connect()) as db:
            rows = [dict(r) for r in db.execute("SELECT usefulness, reuse, monthly_price, main_barrier FROM pilot_feedback")]
        assert pilot_feedback.aggregate(rows) == {
            "responses": 1, "mean_usefulness": 2.0, "reuse": {"maybe": 1},
            "monthly_price": {"free_only": 1}, "main_barrier": {"accuracy": 1}}
        assert client.delete(url).json() == {"feedback": None}
        assert client.get(url).json() == {"feedback": None}


def test_empty_feedback_report_has_no_inferred_score():
    assert pilot_feedback.aggregate([]) == {"responses": 0, "mean_usefulness": None,
                                            "reuse": {}, "monthly_price": {}, "main_barrier": {}}


def test_postgres_feedback_lifecycle(postgres):
    profile = str(uuid4())
    memory.ensure_bot(profile)
    url = f"/api/profiles/{profile}/bot/pilot-feedback"
    body = {"usefulness": 5, "reuse": "yes", "monthly_price": "gbp_4_7", "main_barrier": "none"}
    with TestClient(main.app) as client:
        assert client.put(url, json=body).json()["feedback"] == body
        assert client.get(url).json()["feedback"] == body
        assert client.delete(url).json()["feedback"] is None
