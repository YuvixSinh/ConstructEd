from contextlib import closing
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory
from app.models import Belief


def test_annotation_lifecycle_and_topic_isolation():
    profile, other = str(uuid4()), str(uuid4())
    query = {"topic": "Fractions", "subject": "maths", "level": "standard"}
    base = f"/api/profiles/{profile}/bot/note-annotations"
    other_base = f"/api/profiles/{other}/bot/note-annotations"
    with TestClient(main.app) as client:
        assert client.get(base, params=query).json() == {"annotations": []}
        assert client.post(base, params=query, json={"text": "   "}).status_code == 422
        created = client.post(base, params=query, json={"kind": "correction", "text": "  Use a common denominator.  "})
        assert created.status_code == 201
        item = created.json()["annotation"]
        assert item["text"] == "Use a common denominator." and item["version"] == 1
        assert client.get(base, params=query).json()["annotations"] == [item]
        assert client.get(other_base, params=query).json()["annotations"] == []
        assert client.put(f"{other_base}/{item['id']}", json={"text": "x", "version": 1}).status_code == 404
        url = f"{base}/{item['id']}"
        edited = client.put(url, json={"kind": "explanation", "text": "My explanation", "version": 1})
        assert edited.json()["annotation"]["version"] == 2
        assert client.put(url, json={"text": "stale", "version": 1}).status_code == 409
        assert client.delete(url, params={"version": 1}).status_code == 409
        topics = client.get(base + "/topics", params={"subject": "maths", "level": "standard"}).json()["topics"]
        assert len(topics) == 1 and topics[0]["topic"] == "Fractions"
        assert client.delete(url, params={"version": 2}).status_code == 200
        assert client.get(base + "/topics", params={"subject": "maths", "level": "standard"}).json()["topics"] == []


def test_annotations_do_not_modify_taught_evidence_or_call_model(monkeypatch):
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)["bot_id"]
    belief = Belief(id="b1", text="A fraction has a numerator.", origin="taught")
    memory._store(bot, "Fractions", "maths", "standard", [belief], [])
    class NoCalls:
        def call(self, *args):
            raise AssertionError("Annotations must not call the model")
    monkeypatch.setattr(main, "llm", NoCalls())
    query = {"topic": "Fractions", "subject": "maths", "level": "standard"}
    with TestClient(main.app) as client:
        url = f"/api/profiles/{profile}/bot/note-annotations"
        assert client.post(url, params=query, json={"kind": "correction", "text": "My correction"}).status_code == 201
        assert client.get(url, params=query).status_code == 200
    assert memory.restore(bot, "Fractions", "maths", "standard")["notebook"] == [belief]
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM note_annotations WHERE profile_id=?", (profile,)).fetchone()[0] == 1
