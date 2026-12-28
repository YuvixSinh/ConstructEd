"""The server owns the teaching deadline, including resumed sessions."""
import pytest
from fastapi.testclient import TestClient

from app import main
from tests.test_engine import FakeLLM


@pytest.fixture
def timed(monkeypatch):
    clock = [1_000.0]
    monkeypatch.setattr(main.time, "time", lambda: clock[0])
    fake = FakeLLM()
    fake.available = True
    monkeypatch.setattr(main, "llm", fake)
    main.sessions.clear()
    main.hits.clear()
    with TestClient(main.app) as client:
        yield client, clock


def create(client, **options):
    response = client.post("/api/sessions", json={"topic": "Adding fractions", **options})
    assert response.status_code == 202
    return response.json()


def test_timer_starts_on_begin_and_does_not_reset_on_resume(timed):
    client, clock = timed
    s = create(client, teaching_minutes=5)
    assert s["teaching_minutes"] == 5 and s["teaching_deadline"] is None
    sid = s["id"]
    assert client.post(f"/api/sessions/{sid}/messages", json={"text": "hello"}).status_code == 409
    clock[0] += 50
    begun = client.post(f"/api/sessions/{sid}/begin", json={}).json()
    assert begun["teaching_started_at"] == 1050 and begun["teaching_deadline"] == 1350
    assert begun["server_time"] == 1050
    clock[0] += 25
    assert client.get(f"/api/sessions/{sid}").json()["teaching_deadline"] == 1350
    assert client.post(f"/api/sessions/{sid}/begin", json={}).json()["teaching_deadline"] == 1350


def test_expired_live_session_rejects_messages_but_allows_exam(timed):
    client, clock = timed
    sid = create(client)["id"]
    assert client.post(f"/api/sessions/{sid}/begin", json={}).json()["teaching_minutes"] == 10
    clock[0] += 600
    assert client.post(f"/api/sessions/{sid}/messages", json={"text": "hello"}).status_code == 409
    assert client.post(f"/api/sessions/{sid}/exam", json={}).status_code == 202
    assert client.get(f"/api/sessions/{sid}/results").status_code == 200


def test_fifteen_minute_deadline_is_enforced(timed):
    client, clock = timed
    sid = create(client, teaching_minutes=15)["id"]
    begun = client.post(f"/api/sessions/{sid}/begin", json={}).json()
    assert begun["teaching_deadline"] - begun["teaching_started_at"] == 900
    clock[0] += 900
    assert client.post(f"/api/sessions/{sid}/messages", json={"text": "hello"}).status_code == 409
    assert client.post(f"/api/sessions/{sid}/exam", json={}).status_code == 202


def test_invalid_duration_is_rejected(timed):
    client, _ = timed
    assert client.post("/api/sessions", json={"topic": "Fractions", "teaching_minutes": 7}).status_code == 422
