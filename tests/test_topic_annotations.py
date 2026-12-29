from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory
from app.models import Belief, Session


class NoProvider:
    def call(self, *args, **kwargs):
        raise AssertionError("Annotations must not call a model")


def test_annotations_append_to_notes_and_survive_an_older_lesson_save(monkeypatch):
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)["bot_id"]
    lesson = Session(profile_id=profile, bot_id=bot, topic="Fractions", subject="maths",
                     notebook=[Belief(id="b1", text="A denominator counts equal parts.", origin="taught")])
    memory.remember(lesson)
    monkeypatch.setattr(main, "llm", NoProvider())
    selection = {"topic": "Fractions", "subject": "maths", "level": "standard"}
    annotation = {**selection, "annotation_id": str(uuid4()), "text": "Add numerators when denominators match."}
    path = f"/api/profiles/{profile}/bot/notes"
    with TestClient(main.app) as client:
        first = client.get(path + "/overview", params=selection).json()
        response = client.post(path + "/annotations", json=annotation)
        assert response.status_code == 200
        result = response.json()
        assert result["revision"]["revision"]["sections"][0]["points"][0] == first["revision"]["revision"]["sections"][0]["points"][0]
        assert client.post(path + "/annotations", json=annotation).json() == result
        assert client.post(path + "/annotations", json={**annotation, "text": "Different text"}).status_code == 409
        assert client.post(path + "/annotations", json={**annotation, "text": "   "}).status_code == 422
        memory.remember(lesson)
        restored = memory.restore(bot, "Fractions", "maths", "standard")
        assert [b.text for b in restored["notebook"]] == [lesson.notebook[0].text, annotation["text"]]
        assert client.get(path + "/overview", params=selection).json() == result
        assert client.get(path + "/overview", params={**selection, "level": "challenge"}).json()["notes"] == []
