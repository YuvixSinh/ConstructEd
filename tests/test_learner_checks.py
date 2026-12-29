import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import learner_checks, main, memory
from app.llm import LLMError


SOURCE = " ".join(f"Concept {i} has a distinct explanation in this reference." for i in range(5))


def output(source=SOURCE):
    return learner_checks.CheckOutput(questions=[{
        "question": f"What does concept {i} describe?",
        "options": ["First choice", "Second choice", "Third choice", "Fourth choice"],
        "correct_option": i % 4,
        "quote": f"Concept {i} has a distinct explanation in this reference.",
    } for i in range(5)])


class Fake:
    def __init__(self):
        self.calls = []
        self.result = output()

    def call(self, role, prompt, content, schema):
        self.calls.append((role, content, schema))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.fixture
def setup(monkeypatch):
    fake = Fake()
    monkeypatch.setattr(main, "llm", fake)
    profile = str(uuid4())
    memory.ensure_bot(profile)
    with TestClient(main.app) as client:
        base = f"/api/profiles/{profile}/bot/materials"
        body = {"topic": "Fractions", "subject": "maths", "level": "standard", "title": "Course", "text": SOURCE}
        response = client.post(base, json=body)
        assert response.status_code == 201
        material = response.json()["id"]
        yield client, fake, base, material, body, profile


def test_opt_in_cached_generation_and_deterministic_score(setup):
    client, fake, base, material, _, _ = setup
    url = f"{base}/{material}/learner-check"
    assert client.get(url).json()["status"] == "missing"
    assert client.post(url, json={"version": 1}).status_code == 422
    assert client.post(url, json={"version": 1, "consent": False}).status_code == 422
    assert not fake.calls
    generated = client.post(url, json={"version": 1, "consent": True})
    assert generated.status_code == 200
    result = generated.json()
    assert result["status"] == "ready" and len(result["questions"]) == 5
    assert result["source_chars"] == len(SOURCE) and result["max_source_chars"] == 12000
    assert set(result["questions"][0]) == {"question", "options"}
    assert client.get(url).json() == result
    assert client.post(url, json={"version": 1, "consent": True}).json() == result
    assert fake.calls == [("learner_check", SOURCE, learner_checks.CheckOutput)]
    scored = client.post(url + "/score", json={"version": 1, "answers": [0, 1, 2, 3, 2]}).json()
    assert scored["score"] == 4 and scored["total"] == 5
    assert scored["results"][4] == {"correct": False, "correct_option": 0,
                                     "quote": "Concept 4 has a distinct explanation in this reference."}
    assert len(fake.calls) == 1
    assert client.post(url + "/score", json={"version": 1, "answers": [0]}).status_code == 422
    assert client.post(url + "/score", json={"version": 1, "answers": [0, 1, 2, 3, 4]}).status_code == 422
    assert client.post(url + "/score", json={"version": 1, "answers": [True, 1, 2, 3, 0]}).status_code == 422


def test_invalid_source_quote_and_duplicate_options_do_not_cache(setup):
    client, fake, base, material, _, _ = setup
    url = f"{base}/{material}/learner-check"
    fake.result.questions[0].quote = "This quote is absent from the source."
    assert client.post(url, json={"version": 1, "consent": True}).status_code == 502
    assert client.get(url).json()["status"] == "missing"
    fake.result = output()
    fake.result.questions[0].options = ["one", "ONE", "three", "four"]
    assert client.post(url, json={"version": 1, "consent": True}).status_code == 502
    fake.result = output()
    fake.result.questions[1].question = fake.result.questions[0].question
    assert client.post(url, json={"version": 1, "consent": True}).status_code == 502
    fake.result = LLMError("Unavailable")
    assert client.post(url, json={"version": 1, "consent": True}).status_code == 503
    assert client.get(url).json()["status"] == "missing"


def test_versioned_snapshot_and_deletion(setup):
    client, fake, base, material, body, _ = setup
    url = f"{base}/{material}/learner-check"
    first = client.post(url, json={"version": 1, "consent": True}).json()
    updated = client.put(f"{base}/{material}", json={**body, "text": SOURCE + " Updated.", "version": 1})
    assert updated.json()["version"] == 2
    assert client.get(url).json()["status"] == "missing"
    assert client.get(url + "?version=1").json() == first
    assert client.post(url, json={"version": 1, "consent": True}).status_code == 409
    assert client.post(url + "/score", json={"version": 1, "answers": [0, 1, 2, 3, 0]}).json()["score"] == 5
    assert client.post(url, json={"version": 2, "consent": True}).json()["version"] == 2
    assert len(fake.calls) == 2
    assert client.delete(f"{base}/{material}").status_code == 200
    assert client.get(url + "?version=1").status_code == 404
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM learner_checks WHERE material_id=?", (material,)).fetchone()[0] == 0


def test_reference_bound_and_other_profile(setup):
    client, fake, base, material, body, _ = setup
    other = str(uuid4())
    memory.ensure_bot(other)
    other_url = f"/api/profiles/{other}/bot/materials/{material}/learner-check"
    assert client.get(other_url).status_code == 404
    assert client.post(other_url, json={"version": 1, "consent": True}).status_code == 404
    client.put(f"{base}/{material}", json={**body, "text": "a" * 12001, "version": 1})
    assert client.post(f"{base}/{material}/learner-check", json={"version": 2, "consent": True}).status_code == 422
    assert not fake.calls


def test_structured_output_requires_valid_indices_and_option_counts():
    data = output().model_dump()
    data["questions"][0]["correct_option"] = 4
    with pytest.raises(ValidationError):
        learner_checks.CheckOutput.model_validate(data)
    data = output().model_dump()
    data["questions"][0]["options"] = ["one", "two"]
    with pytest.raises(ValidationError):
        learner_checks.CheckOutput.model_validate(data)


def test_attempt_history_is_versioned_and_retries_are_idempotent(setup):
    client, fake, base, material, _, _ = setup
    url = f"{base}/{material}/learner-check"
    client.post(url, json={"version": 1, "consent": True})
    attempt = {"version": 1, "answers": [0, 1, 2, 3, 0], "attempt_id": str(uuid4())}
    first = client.post(url + "/score", json=attempt).json()
    assert first["score"] == 5 and first["attempts"] == 1
    assert client.post(url + "/score", json=attempt).json() == first
    assert client.post(url + "/score", json={**attempt, "answers": [1, 1, 2, 3, 0]}).status_code == 409
    progress = client.get(url).json()["progress"]
    assert progress["attempts"] == 1 and progress["latest"]["score"] == 5
    assert client.post(url + "/score", json={**attempt, "attempt_id": str(uuid4()),
                                            "answers": [1, 1, 2, 3, 0]}).json()["attempts"] == 2
    assert client.get(url).json()["progress"]["latest"]["score"] == 4
    client.delete(f"{base}/{material}")
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM learner_check_attempts WHERE material_id=?", (material,)).fetchone()[0] == 0


def test_parallel_requests_share_one_generation(setup, monkeypatch):
    client, fake, base, material, _, _ = setup
    entered, release = threading.Event(), threading.Event()
    original = fake.call

    def slow(*args):
        entered.set()
        assert release.wait(timeout=5)
        return original(*args)

    monkeypatch.setattr(fake, "call", slow)
    url = f"{base}/{material}/learner-check"
    request = {"version": 1, "consent": True}
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(client.post, url, json=request)
        try:
            assert entered.wait(timeout=5)
            assert client.get(url).json()["status"] == "generating"
            assert client.post(url, json=request).json()["status"] == "generating"
        finally:
            release.set()
        assert first.result(timeout=5).json()["status"] == "ready"
    assert len(fake.calls) == 1


def test_expired_generation_can_be_retried_only_on_explicit_request(setup):
    client, fake, base, material, _, _ = setup
    with closing(memory.connect()) as db, db:
        bot = db.execute("SELECT bot_id FROM study_materials WHERE id=?", (material,)).fetchone()[0]
        db.execute("""INSERT INTO learner_checks VALUES (?, 1, ?, 'Course', ?, 'generating', 'old', 0, NULL)""",
                   (material, bot, SOURCE))
    url = f"{base}/{material}/learner-check"
    assert client.get(url).json()["status"] == "missing"
    assert not fake.calls
    assert client.post(url, json={"version": 1, "consent": True}).json()["status"] == "ready"
    assert len(fake.calls) == 1
