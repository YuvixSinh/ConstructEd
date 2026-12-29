from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import main, memory, pilot_trial, profile_data
from tests.test_engine import FakeLLM
from tests.test_postgres_storage import postgres, postgres_url


def test_trial_disabled(monkeypatch):
    monkeypatch.delenv("PILOT_TRIAL_ENABLED", raising=False)
    assert pilot_trial.status(str(uuid4())) == {"enabled": False}


def trial_workflow(monkeypatch):
    monkeypatch.setenv("PILOT_TRIAL_ENABLED", "true")
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    profile = str(uuid4())
    main.sessions.clear()
    main.hits.clear()
    body = {"profile_id": profile, "topic": "Fractions", "subject": "maths",
            "level": "standard", "practice_mode": "quick", "teaching_minutes": 15}
    with TestClient(main.app) as client:
        path = f"/api/profiles/{profile}/pilot-trial"
        assert client.get(path).json()["remaining"] == 3
        assert client.post("/api/sessions", json={**body, "teaching_minutes": 10}).status_code == 422
        abandoned = client.post("/api/sessions", json=body).json()["id"]
        assert client.get(path).json()["remaining"] == 3
        for count in range(3):
            sid = abandoned if count == 0 else client.post("/api/sessions", json=body).json()["id"]
            assert client.post(f"/api/sessions/{sid}/begin").status_code == 200
            assert client.post(f"/api/sessions/{sid}/begin").status_code == 200
            assert client.get(path).json()["remaining"] == 2 - count
        assert client.post("/api/sessions", json=body).status_code == 402
        assert len(profile_data.export(profile)["memory"]["pilot_trial_sessions"]) == 3
        assert profile_data.delete(profile)["ok"]
        with closing(memory.connect()) as db:
            assert db.execute("SELECT COUNT(*) FROM pilot_trial_sessions WHERE profile_id=?", (profile,)).fetchone()[0] == 0


def test_trial_sqlite(monkeypatch):
    trial_workflow(monkeypatch)


def test_trial_postgres(monkeypatch, postgres):
    trial_workflow(monkeypatch)


def test_concurrent_trial_starts_do_not_exceed_allowance(monkeypatch):
    monkeypatch.setenv("PILOT_TRIAL_ENABLED", "true")
    profile = str(uuid4())
    def start_one(_):
        try:
            pilot_trial.start(profile, str(uuid4()), 15)
            return True
        except HTTPException as error:
            assert error.status_code == 402
            return False
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(start_one, range(8))) == 3
    assert pilot_trial.status(profile)["used"] == 3
