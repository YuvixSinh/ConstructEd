"""PostgreSQL-backed active lesson coordination across independent connections."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import closing
from threading import BoundedSemaphore, Event
import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from fastapi import HTTPException

from app import brains, engine, main, memory, session_runtime, spend_storage
from app.models import Session
from tests.test_postgres_storage import postgres, postgres_url
from tests.test_quick_practice import QuickModel


def client(monkeypatch):
    model = QuickModel()
    model.available = True
    monkeypatch.setattr(main, "llm", model)
    main.hits.clear()
    return TestClient(main.app)


def start(c):
    profile = str(uuid4())
    response = c.post("/api/sessions", json={"topic": "Fractions", "subject": "maths",
                                            "profile_id": profile, "practice_mode": "quick"})
    assert response.status_code == 202, response.text
    data = response.json()
    assert c.post(f"/api/sessions/{data['id']}/begin", json={}).status_code == 200
    return profile, data


def test_shared_turns_reload_and_reject_overlap(postgres, monkeypatch):
    c = client(monkeypatch)
    profile, data = start(c)
    sid = data["id"]
    stale, stale_lock = main.find(sid)
    entered, release = Event(), Event()
    original = engine.teach

    def slow(model, session, text, *args, **kwargs):
        if text == "First teaching turn":
            entered.set()
            assert release.wait(10)
        return original(model, session, text, *args, **kwargs)

    monkeypatch.setattr(engine, "teach", slow)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(c.post, f"/api/sessions/{sid}/messages", json={"text": "First teaching turn"})
        try:
            assert entered.wait(10)
            other = TestClient(main.app)
            assert other.post(f"/api/sessions/{sid}/messages", json={"text": "Overlapping turn"}).status_code == 409
            assert other.get(f"/api/sessions/{sid}").status_code == 200
            # Another profile can progress while the first profile is busy.
            _, independent = start(other)
            assert other.post(f"/api/sessions/{independent['id']}/messages", json={"text": "Independent turn"}).status_code == 200
        finally:
            release.set()
        assert first.result(timeout=10).status_code == 200
    # A lock obtained before the turn must reload the latest committed snapshot.
    with stale_lock:
        assert any(m.text == "First teaching turn" for m in stale.messages)
    assert c.post(f"/api/sessions/{sid}/messages", json={"text": "Second teaching turn"}).status_code == 200
    assert [m.text for m in brains.resume(sid, 0).messages if m.role == "teacher"] == [
        "First teaching turn", "Second teaching turn"]
    assert memory.restore(data["bot_id"], "Fractions", "maths", "standard")


@pytest.mark.parametrize("operation", ["close", "reset"])
def test_close_and_reset_wait_for_inflight_turn(postgres, monkeypatch, operation):
    c = client(monkeypatch)
    profile, data = start(c)
    sid = data["id"]
    entered, release, closing_started = Event(), Event(), Event()
    original = engine.teach

    def slow(*args, **kwargs):
        entered.set()
        assert release.wait(10)
        return original(*args, **kwargs)

    def close_or_reset():
        closing_started.set()
        if operation == "close":
            return c.post(f"/api/brains/{data['brain_id']}/close", params={"profile_id": profile}, json={})
        return c.post(f"/api/profiles/{profile}/bot/reset", json={})

    monkeypatch.setattr(engine, "teach", slow)
    with ThreadPoolExecutor(max_workers=2) as pool:
        turn = pool.submit(c.post, f"/api/sessions/{sid}/messages", json={"text": "Teaching before closing"})
        try:
            assert entered.wait(10)
            close = pool.submit(close_or_reset)
            assert closing_started.wait(10)
            with pytest.raises(TimeoutError):
                close.result(timeout=0.2)
        finally:
            release.set()
        assert turn.result(timeout=10).status_code == 200
        assert close.result(timeout=10).status_code == 200
    assert c.get(f"/api/sessions/{sid}").status_code == 404
    restored = memory.restore(data["bot_id"], "Fractions", "maths", "standard")
    assert bool(restored) == (operation == "close")


@pytest.mark.parametrize("step", ["preparing", "examining"])
def test_recovery_claims_step_once_and_skips_closed_sessions(postgres, monkeypatch, step):
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)
    session = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", state=step)
    brains.save(session)
    monkeypatch.setattr(session_runtime, "_RECOVERY_GRACE", -1)
    assert (session.id, step) in session_runtime.pending_steps()
    entered, release = Event(), Event()
    calls = []

    def finish(_model, s, *args):
        calls.append(s.id)
        entered.set()
        assert release.wait(10)
        s.state = "teaching" if step == "preparing" else "results"

    monkeypatch.setattr(engine, "prepare" if step == "preparing" else "finish", finish)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(main.recover_step, session.id, step)
        try:
            assert entered.wait(10)
            pool.submit(main.recover_step, session.id, step).result(timeout=5)
        finally:
            release.set()
        first.result(timeout=10)
    main.recover_step(session.id, step)
    assert calls == [session.id]
    assert brains.resume(session.id, 0).state == ("teaching" if step == "preparing" else "results")
    main.retire_brain(session.brain_id)
    main.recover_step(session.id, step)
    assert calls == [session.id]


def test_guard_capacity_and_reentrancy(postgres, monkeypatch):
    monkeypatch.setattr(session_runtime, "_slots", BoundedSemaphore(1))
    profile = str(uuid4())

    def attempt():
        try:
            with session_runtime.profile_guard(str(uuid4()), wait=False):
                return 200
        except HTTPException as exc:
            return exc.status_code

    with ThreadPoolExecutor(max_workers=1) as pool:
        with session_runtime.profile_guard(profile):
            # Nested work on the same profile consumes no additional connection.
            with session_runtime.profile_guard(profile):
                assert pool.submit(attempt).result(timeout=5) == 503
        assert pool.submit(attempt).result(timeout=5) == 200


def test_worker_recovers_unscheduled_persisted_step(postgres, monkeypatch):
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)
    session = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions")
    brains.save(session)
    monkeypatch.setattr(session_runtime, "_RECOVERY_GRACE", -1)
    calls = []

    def prepare(_model, s, _previous):
        calls.append(s.id)
        s.state = "teaching"

    monkeypatch.setattr(engine, "prepare", prepare)
    worker = session_runtime.start_worker(main.recover_step)
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if brains.resume(session.id, 0).state == "teaching":
                break
            time.sleep(0.05)
        else:
            pytest.fail("The restarted worker did not recover the persisted step")
    finally:
        session_runtime.stop_worker(worker)
    assert calls == [session.id]


def test_readiness_checks_shared_usage_ledger(postgres, monkeypatch):
    c = client(monkeypatch)
    assert c.get("/api/ready").status_code == 200

    def unavailable(*_):
        raise spend_storage.LedgerError("unavailable")

    monkeypatch.setattr(spend_storage.PostgresLedger, "total", unavailable)
    assert c.get("/api/ready").status_code == 503


def test_expiration_waits_for_active_guard_and_closes_persisted_session(postgres):
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)
    old = time.time() - main.SESSION_LIFE - 60
    session = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", created=old)
    brains.save(session)
    with closing(brains.connect()) as db, db:
        db.execute("UPDATE brains SET updated_at=? WHERE id=?", (old, session.brain_id))
    with ThreadPoolExecutor(max_workers=1) as pool:
        with session_runtime.profile_guard(profile):
            pool.submit(main.cleanup_shared).result(timeout=5)
            assert brains.resume(session.id, 0)
    main.cleanup_shared()
    assert brains.resume(session.id, 0) is None
