"""Exercise local references, scheduled recall and bounded history."""
from contextlib import closing
from uuid import uuid4

from fastapi.testclient import TestClient

from app import brains, main, materials, memory, review, storage
from app.models import Belief, Message, Session


def seed(profile, topic="Adding fractions"):
    bot = memory.ensure_bot(profile, "Nova")
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic=topic, subject="maths",
                     notebook=[Belief(id="b1", text="Equal denominators name equal parts.", origin="taught")])
    memory.remember(lesson)
    return lesson


def test_review_queue_ratings_conflicts_and_reset():
    profile = str(uuid4())
    seed(profile)
    path = f"/api/profiles/{profile}/bot"
    with TestClient(main.app) as client:
        queue = client.get(path + "/reviews").json()
        assert queue["due_count"] == 1
        item = queue["items"][0]
        prompt = client.get(path + "/reviews/prompt", params={"topic_key": item["topic_key"]}).json()["prompt"]
        assert "____" in prompt and "denominators" not in prompt.casefold()
        rating = {"topic_key": item["topic_key"], "version": item["version"],
                  "rating": "good", "recall_text": "Equal parts"}
        saved = client.post(path + "/reviews/rate", json=rating)
        assert saved.status_code == 200 and saved.json()["interval_days"] == 3
        assert client.post(path + "/reviews/rate", json=rating).status_code == 409
        assert client.get(path + "/reviews").json()["due_count"] == 0
        early = client.get(path + "/reviews", params={"include_upcoming": "true"}).json()["items"][0]
        assert early["version"] == 1
        rating.update(version=1, rating="again")
        assert client.post(path + "/reviews/rate", json=rating).json()["interval_days"] < .01
        assert client.post(path + "/reset", json={}).status_code == 200
        assert client.get(path + "/reviews", params={"include_upcoming": "true"}).json()["items"] == []
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM review_attempts").fetchone()[0] == 0


def test_materials_are_scoped_editable_and_separate_from_taught_ideas():
    profile, other = str(uuid4()), str(uuid4())
    lesson = seed(profile)
    seed(other)
    path = f"/api/profiles/{profile}/bot/materials"
    scope = {"topic": "Adding fractions", "subject": "maths", "level": "standard"}
    body = {**scope, "title": "Chapter 2", "text": "A denominator names equal parts. " * 80}
    with TestClient(main.app) as client:
        created = client.post(path, json=body)
        assert created.status_code == 201
        ident = created.json()["id"]
        assert len(client.get(path, params=scope).json()["materials"]) == 1
        assert client.get(path.replace(profile, other) + "/" + ident).status_code == 404
        excerpts = client.get(path + "/excerpts", params={**scope, "query": "denominator equal parts"}).json()
        assert 1 <= len(excerpts["excerpts"]) <= 4
        assert excerpts["excerpts"][0]["title"] == "Chapter 2"
        assert len(excerpts["excerpts"][0]["body"]) <= 900
        assert client.get(path.replace(profile, other) + "/excerpts", params=scope).json()["excerpts"] == []
        changed = {**body, "text": "A numerator counts selected parts.", "version": 1}
        assert client.put(path + "/" + ident, json=changed).json()["version"] == 2
        assert client.put(path + "/" + ident, json=changed).status_code == 409
        assert client.get(path + "/" + ident).json()["text"] == changed["text"]
        assert client.delete(path + "/" + ident).status_code == 200
        assert client.get(path, params=scope).json()["materials"] == []
    assert [b.id for b in memory.restore(lesson.bot_id, lesson.topic, "maths", "standard")["notebook"]] == ["b1"]
    assert all(len(part) <= 900 for part in materials.chunks("x" * 5000))


def test_history_cursor_and_compressed_snapshots():
    profile = str(uuid4())
    for index in range(5):
        lesson = seed(profile, f"Custom topic {index}")
        brains.save(lesson)
        assert brains.load(lesson.brain_id, profile).topic == lesson.topic
    with TestClient(main.app) as client:
        path = f"/api/profiles/{profile}/history"
        first = client.get(path, params={"limit": 2}).json()
        second = client.get(path, params={"limit": 2, "cursor": first["next"]}).json()
        third = client.get(path, params={"limit": 2, "cursor": second["next"]}).json()
        ids = [b["brain_id"] for page in (first, second, third) for b in page["brains"]]
        assert len(ids) == len(set(ids)) == 5 and third["next"] is None
        assert client.get(path, params={"cursor": "bad"}).status_code == 400
    with closing(brains.connect()) as db:
        snapshot = db.execute("SELECT snapshot FROM brains LIMIT 1").fetchone()[0]
        assert isinstance(snapshot, bytes)


def test_open_session_recovers_after_restart_but_closed_session_does_not():
    profile = str(uuid4())
    lesson = seed(profile)
    lesson.state = "teaching"
    brains.save(lesson)
    main.sessions.clear()
    with TestClient(main.app) as client:
        recovered = client.get(f"/api/sessions/{lesson.id}")
        assert recovered.status_code == 200 and recovered.json()["state"] == "teaching"
        assert client.post(f"/api/brains/{lesson.brain_id}/close", params={"profile_id": profile}, json={}).status_code == 200
        assert client.get(f"/api/sessions/{lesson.id}").status_code == 404


def test_interrupted_background_step_is_reported_after_restart():
    profile = str(uuid4())
    lesson = seed(profile)
    lesson.state = "examining"
    brains.save(lesson)
    main.sessions.clear()
    with TestClient(main.app) as client:
        response = client.get(f"/api/sessions/{lesson.id}").json()
        assert response["state"] == "error" and response["failed_step"] == "examining"


def test_cloze_avoids_empty_or_trivial_prompts():
    assert review.cloze("Photosynthesis", "Photosynthesis") is None
    assert review.cloze("Plants absorb sunlight for energy.", "Plants") == "Plants absorb ____ for energy."


def test_snapshot_parts_are_shared_and_unused_parts_are_removed():
    profile = str(uuid4())
    first = seed(profile)
    first.messages = [Message(id="m1", role="teacher", text="An explanation")]
    second = Session(profile_id=profile, bot_id=first.bot_id, topic=first.topic, subject=first.subject,
                     notebook=[b.model_copy(deep=True) for b in first.notebook],
                     messages=[m.model_copy(deep=True) for m in first.messages])
    brains.save(first)
    brains.save(second)
    with closing(brains.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM snapshot_parts").fetchone()[0] == 2
        assert db.execute("SELECT COUNT(*) FROM brain_parts").fetchone()[0] == 4
    first.notebook[0].text = "A corrected explanation."
    brains.save(first)
    assert brains.load(second.brain_id).notebook[0].text != first.notebook[0].text
    second.notebook[0].text = first.notebook[0].text
    brains.save(second)
    with closing(brains.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM snapshot_parts").fetchone()[0] == 2


def test_legacy_inline_snapshot_still_loads():
    lesson = seed(str(uuid4()))
    brains.save(lesson)
    with closing(brains.connect()) as db, db:
        db.execute("UPDATE brains SET snapshot=? WHERE id=?",
                   (storage.pack_json(lesson.model_dump_json()), lesson.brain_id))
    assert brains.load(lesson.brain_id).notebook[0].text == lesson.notebook[0].text
