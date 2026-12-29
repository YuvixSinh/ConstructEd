from uuid import uuid4

from fastapi.testclient import TestClient

from app import main
from tests.test_study_plan import save_review


def test_planned_review_opens_only_the_selected_profile_topic():
    profile, other = str(uuid4()), str(uuid4())
    save_review(profile, "fractions", "2030-01-01")
    save_review(other, "algebra", "2030-01-01")
    with TestClient(main.app) as client:
        base = f"/api/profiles/{profile}/bot/reviews/item"
        item = client.get(base, params={"topic_key": "fractions"})
        assert item.status_code == 200 and item.json()["topic"] == "Fractions"
        assert client.get(base, params={"topic_key": "algebra"}).status_code == 404
        assert client.get(base, params={"topic_key": "missing"}).status_code == 404
