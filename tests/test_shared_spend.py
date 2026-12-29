"""Shared usage ledger integration and accounting failure behavior."""
import json
import multiprocessing
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app import spend_storage, storage
from app.llm import DEFAULT_MODEL, LLM, LLMError, Spend, USAGE_KEY
from tools.usage_report import summarize


def _record_from_worker(dsn, path, count):
    os.environ["LEARNER_DATABASE_URL"] = dsn
    try:
        spend = Spend("live", 100, path)
        for _ in range(count):
            spend.add("teaching_turn", DEFAULT_MODEL, {"promptTokenCount": 1000,
                      "cachedContentTokenCount": 200, "candidatesTokenCount": 90, "thoughtsTokenCount": 10})
    finally:
        storage.close_pools(dsn)


@pytest.fixture
def spend_postgres():
    dsn = os.getenv("TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip("Set TEST_POSTGRES_DSN to run shared ledger integration tests")
    psycopg = pytest.importorskip("psycopg")
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    name = "gotit_spend_test_" + uuid4().hex
    target = make_conninfo(dsn, dbname=name)
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            yield target
        finally:
            storage.close_pools(target)
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_multiple_processes_import_once_and_share_budget_and_usage(spend_postgres, tmp_path, monkeypatch):
    today = datetime.now(timezone.utc).date()
    old = today - timedelta(days=100)
    path = tmp_path / "legacy.json"
    path.write_text(json.dumps({"live": 1.25, USAGE_KEY: {
        today.isoformat(): {"live": {"chat": {DEFAULT_MODEL: {"responses": 1, "input_tokens": 1000,
        "cached_tokens": 0, "output_tokens": 100, "estimated_usd": 1.25}}}},
        old.isoformat(): {"live": {"chat": {DEFAULT_MODEL: {"responses": 1, "input_tokens": 0,
        "cached_tokens": 0, "output_tokens": 0, "estimated_usd": 0}}}}}}), encoding="utf-8")
    monkeypatch.setenv("LEARNER_DATABASE_URL", spend_postgres)
    # Each process independently initializes the ledger and attempts the import.
    with ProcessPoolExecutor(max_workers=3, mp_context=multiprocessing.get_context("spawn")) as pool:
        list(pool.map(_record_from_worker, [spend_postgres] * 3, [str(path)] * 3, [12] * 3))
    spend = Spend("live", 1.26, str(path))
    cost = ((800 * .30) + (200 * .03) + (100 * 2.50)) / 1e6
    assert spend.total == pytest.approx(1.25 + 36 * cost)
    assert spend.exhausted()
    snapshot = spend.ledger.snapshot()
    assert old.isoformat() not in snapshot[USAGE_KEY]
    report = summarize(snapshot, today, today, "live")
    assert report["totals"]["responses"] == 37
    assert report["totals"]["input_tokens"] == 37000
    assert report["totals"]["cached_tokens"] == 7200
    assert report["totals"]["output_tokens"] == 3700
    assert path.read_text(encoding="utf-8").count('"live"') >= 1  # Legacy file remains untouched.
    env = {**os.environ, "SPEND_PATH": str(path)}
    cli = subprocess.run([sys.executable, "-m", "tools.usage_report", "--from-date", today.isoformat(),
                          "--through-date", today.isoformat()], env=env, capture_output=True, text=True, check=True)
    assert json.loads(cli.stdout)["totals"]["responses"] == 37
    file_cli = subprocess.run([sys.executable, "-m", "tools.usage_report", "--ledger", str(path),
                              "--from-date", today.isoformat(), "--through-date", today.isoformat()],
                             env=env, capture_output=True, text=True, check=True)
    assert json.loads(file_cli.stdout)["totals"]["responses"] == 1


def test_shared_accounting_failure_stops_new_model_calls(monkeypatch, tmp_path):
    monkeypatch.setenv("LEARNER_DATABASE_URL", "postgresql://unused")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(spend_storage.PostgresLedger, "total", lambda *_: (_ for _ in ()).throw(spend_storage.LedgerError()))
    spend = Spend("live", 1, str(tmp_path / "legacy.json"))
    client = LLM(spend)
    assert not client.available
    with pytest.raises(LLMError, match="accounting"):
        client.call("chat", "instructions", "hello", object)
