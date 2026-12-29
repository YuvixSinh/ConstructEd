"""A new learner can name their bot before reaching the lesson setup."""
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from tests.test_landing import markup


def test_welcome_has_a_labelled_name_and_explicit_create_action():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    labels = {attrs.get("for") for tag, attrs in elements if tag == "label"}
    assert ids["screen-welcome"][0] == "section"
    assert "hidden" not in ids["screen-welcome"][1]
    assert "hidden" in ids["screen-start"][1]
    assert ids["welcome-name"][1]["maxlength"] == "24"
    assert "welcome-name" in labels
    assert ids["welcome-form"][0] == "form"
    assert ids["welcome-status"][1]["role"] == "status"


def test_new_profile_has_no_bot_until_name_is_confirmed():
    profile = str(uuid4())
    path = f"/api/profiles/{profile}/bot"
    with TestClient(app) as client:
        assert client.get(path).status_code == 404
        created = client.post(path, json={"bot_name": "Nova"})
        assert created.status_code == 200
        assert created.json()["bot_name"] == "Nova"
        assert created.json()["topics"] == []
        assert client.get(path).json()["bot_name"] == "Nova"
