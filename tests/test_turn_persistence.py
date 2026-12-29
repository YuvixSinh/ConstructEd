"""Teaching outbox, idempotent retries, and crash boundaries."""
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import brains, main, memory, turn_persistence
from tests.test_postgres_storage import postgres, postgres_url
from tests.test_quick_practice import QuickModel


@pytest.fixture(params=["sqlite", "postgres"])
def backend(request):
    if request.param == "postgres":
        request.getfixturevalue("postgres")


def setup_lesson(monkeypatch):
    model = QuickModel()
    model.available = True
    monkeypatch.setattr(main, "llm", model)
    main.sessions.clear()
    main.hits.clear()
    client = TestClient(main.app, raise_server_exceptions=False)
    profile = str(uuid4())
    response = client.post("/api/sessions", json={"topic": "Fractions", "subject": "maths",
                                                  "profile_id": profile, "practice_mode": "quick"})
    assert response.status_code == 202
    data = response.json()
    assert client.post(f"/api/sessions/{data['id']}/begin", json={}).status_code == 200
    return client, model, profile, data


def send(client, sid, turn_id, text="A fraction describes equal parts"):
    return client.post(f"/api/sessions/{sid}/messages", json={"turn_id": turn_id, "text": text})


def test_receipt_replays_before_state_and_deadline_checks(backend, monkeypatch):
    client, model, profile, data = setup_lesson(monkeypatch)
    sid, turn = data["id"], str(uuid4())
    first = send(client, sid, turn)
    assert first.status_code == 200
    assert client.post(f"/api/sessions/{sid}/quick-check", json={}).status_code == 200
    assert client.post(f"/api/sessions/{sid}/quick-reflection", json={}).status_code == 200
    calls = len(model.seen)
    replay = send(client, sid, turn, "  A fraction describes equal parts  ")
    assert replay.status_code == 200
    assert replay.json()["messages"] == first.json()["messages"]
    assert replay.json()["state"] == first.json()["state"] == "teaching"
    assert send(client, sid, turn, "Different content").status_code == 409
    assert send(client, sid, "not-a-uuid").status_code == 422
    assert len(model.seen) == calls
    assert not turn_persistence.has_pending(profile)


def test_saved_turn_survives_restart_before_memory_write(backend, monkeypatch):
    client, model, profile, data = setup_lesson(monkeypatch)
    turn = str(uuid4())
    response = send(client, data["id"], turn)
    assert response.status_code == 200
    assert turn_persistence.has_pending(profile)
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard") is None
    assert brains.resume(data["id"], 0).messages
    calls = len(model.seen)
    main.sessions.clear()  # Simulate losing process-local sessions.
    main.recover_turn(profile)
    assert not turn_persistence.has_pending(profile)
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard")["messages"]
    assert send(client, data["id"], turn).status_code == 200
    assert len(model.seen) == calls


def test_failed_memory_and_ack_are_retried_without_model_calls(backend, monkeypatch):
    client, model, profile, data = setup_lesson(monkeypatch)
    turn = str(uuid4())
    assert send(client, data["id"], turn).status_code == 200
    calls = len(model.seen)
    remember, acknowledge = memory.remember, turn_persistence.acknowledge

    def fail(*_):
        raise RuntimeError("injected failure")

    monkeypatch.setattr(memory, "remember", fail)
    with pytest.raises(RuntimeError):
        main.recover_turn(profile)
    assert turn_persistence.has_pending(profile)
    assert client.get(f"/api/profiles/{profile}/bot").status_code == 503
    assert send(client, data["id"], turn).status_code == 200
    monkeypatch.setattr(memory, "remember", remember)
    monkeypatch.setattr(turn_persistence, "acknowledge", fail)
    with pytest.raises(RuntimeError):
        main.recover_turn(profile)
    assert turn_persistence.has_pending(profile)
    saved = memory.restore(data["bot_id"], "Fractions", "maths", "standard")
    assert saved
    monkeypatch.setattr(turn_persistence, "acknowledge", acknowledge)
    main.recover_turn(profile)
    assert not turn_persistence.has_pending(profile)
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard") == saved
    assert len(model.seen) == calls


def test_failure_before_commit_does_not_publish_partial_session(backend, monkeypatch):
    client, model, profile, data = setup_lesson(monkeypatch)
    original = brains._index_summary
    turn = str(uuid4())

    def fail(*_):
        raise RuntimeError("injected before commit")

    monkeypatch.setattr(brains, "_index_summary", fail)
    assert send(client, data["id"], turn).status_code == 500
    assert not turn_persistence.has_pending(profile)
    assert not brains.resume(data["id"], 0).messages
    assert not main.find(data["id"])[0].messages
    assert turn_persistence.receipt(data["id"], turn, "unused") is None
    monkeypatch.setattr(brains, "_index_summary", original)
    assert send(client, data["id"], turn).status_code == 200
    assert len(model.seen) == 2  # No durable result existed before the retry.


def test_ambiguous_commit_is_recognised_without_duplicate_model_call(backend, monkeypatch):
    client, model, profile, data = setup_lesson(monkeypatch)
    original = brains.save

    def commit_then_fail(session, **kwargs):
        result = original(session, **kwargs)
        if kwargs.get("queue_memory"):
            raise RuntimeError("injected after commit")
        return result

    monkeypatch.setattr(brains, "save", commit_then_fail)
    turn = str(uuid4())
    assert send(client, data["id"], turn).status_code == 200
    assert send(client, data["id"], turn).status_code == 200
    assert len(model.seen) == 1
    assert turn_persistence.has_pending(profile)
    assert main.find(data["id"])[0].messages


def test_profile_read_and_reset_observe_pending_turn(backend, monkeypatch):
    client, model, profile, data = setup_lesson(monkeypatch)
    assert send(client, data["id"], str(uuid4())).status_code == 200
    assert turn_persistence.has_pending(profile)
    response = client.get(f"/api/profiles/{profile}/bot")
    assert response.status_code == 200
    assert response.json()["topic_count"] == 1
    assert not turn_persistence.has_pending(profile)
    assert client.post(f"/api/profiles/{profile}/bot/reset", json={}).status_code == 200
    main.recover_turn(profile)
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard") is None


def test_closing_lesson_removes_receipts_after_draining(backend, monkeypatch):
    client, model, profile, data = setup_lesson(monkeypatch)
    turn = str(uuid4())
    assert send(client, data["id"], turn).status_code == 200
    assert turn_persistence.receipt(data["id"], turn, turn_persistence.fingerprint(
        "A fraction describes equal parts", None))
    closed = client.post(f"/api/brains/{data['brain_id']}/close", params={"profile_id": profile}, json={})
    assert closed.status_code == 200
    assert not turn_persistence.has_pending(profile)
    assert turn_persistence.receipt(data["id"], turn, "unused") is None
    assert send(client, data["id"], turn).status_code == 404
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard")


def test_expired_receipts_are_pruned_in_bounded_batches(backend, monkeypatch):
    client, _, _, data = setup_lesson(monkeypatch)
    for _ in range(2):
        assert send(client, data["id"], str(uuid4())).status_code == 200
    with closing(brains.connect()) as db, db:
        db.execute("UPDATE teaching_receipts SET expires_at=? WHERE session_id=?", (0, data["id"]))
    turn_persistence.prune_receipts(limit=1)
    with closing(brains.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM teaching_receipts WHERE session_id=?", (data["id"],)).fetchone()[0] == 1
    turn_persistence.prune_receipts()
    with closing(brains.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM teaching_receipts WHERE session_id=?", (data["id"],)).fetchone()[0] == 0


def test_request_returns_before_background_memory_write(backend, monkeypatch):
    client, model, profile, data = setup_lesson(monkeypatch)
    entered, release = Event(), Event()
    original = memory.remember

    def slow(session):
        entered.set()
        assert release.wait(15)
        return original(session)

    monkeypatch.setattr(memory, "remember", slow)
    with TestClient(main.app) as running, ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(send, running, data["id"], str(uuid4()))
        try:
            assert future.result(timeout=10).status_code == 200
            assert entered.wait(10)
            assert turn_persistence.has_pending(profile)
        finally:
            release.set()
        deadline = time.monotonic() + 10
        while turn_persistence.has_pending(profile) and time.monotonic() < deadline:
            time.sleep(0.05)
        assert not turn_persistence.has_pending(profile)
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard")
