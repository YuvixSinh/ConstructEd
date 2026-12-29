import json
import os
import subprocess
import sys
from contextlib import closing
from datetime import date, datetime, timedelta, timezone

import pytest

from app import brains, memory, pilot_offers
from app.llm import DEFAULT_MODEL, Spend, USAGE_KEY
from app.models import Session
from tools.pilot_dashboard import Gates, build_report, read_postgres, read_sqlite
from tests.test_postgres_storage import postgres, postgres_url

NOW = datetime(2026, 12, 29, 12, tzinfo=timezone.utc)
START, END = NOW.date() - timedelta(days=29), NOW.date()


def report(data, gates=Gates()):
    return build_report(data, as_of=NOW, start=START, end=END, gates=gates)


def current_report(data):
    now = datetime.now(timezone.utc)
    return build_report(data, as_of=now, start=now.date(), end=now.date())


def empty():
    return {"feedback": [], "offers": [], "lessons": [], "ledger": {USAGE_KEY: {}}}


def test_missing_is_distinct_from_recorded_zero(tmp_path):
    paths = [tmp_path / name for name in ("memory.db", "brains.db", "spend.json")]
    missing = read_sqlite(*paths)
    assert all(value is None for value in missing.values())
    assert not any(path.exists() for path in paths)
    result = report(missing)
    assert result["decision"] == "collect_data"
    assert all(value == "insufficient_data" for value in result["gate_results"].values())
    assert result["feedback"]["status"] == "missing"
    zero = report(empty())
    assert zero["feedback"]["responses"] == 0
    assert zero["paid_pilot"]["offers"] == 0
    assert zero["usage"]["totals"]["responses"] == 0
    assert zero["lessons"]["profiles_with_lessons"] == 0
    legacy = report({**empty(), "ledger": {"live": 2.5}})
    assert legacy["usage"] == {"status": "legacy_only", "lifetime_estimated_usd": 2.5}
    assert legacy["gate_results"]["estimated_model_cost"] == "insufficient_data"


def test_complete_gates_and_privacy_preserving_outputs():
    data = empty()
    data["feedback"] = [{"usefulness": 5, "reuse": "yes", "monthly_price": "gbp_4_7",
                         "main_barrier": "none"} for _ in range(10)]
    data["offers"] = [{"price_pence": 400, "paid_pence": 400 if i < 10 else None,
                       "refunded_pence": 0} for i in range(20)]
    first = NOW.timestamp() - 20 * 86400
    for i in range(10):
        for days in (0, 8):
            data["lessons"].append({"profile_id": f"private-profile-{i}", "created": first + days * 86400,
                                    "updated_at": first + days * 86400 + 60, "mode": "quick", "completed": True})
    data["ledger"] = {"live": 0.2, USAGE_KEY: {END.isoformat(): {"live": {"chat": {"example": {
        "responses": 20, "input_tokens": 2000, "cached_tokens": 0, "output_tokens": 100, "estimated_usd": 0.2
    }}}}}}
    result = report(data)
    assert result["decision"] == "continue_pilot"
    assert set(result["gate_results"].values()) == {"pass"}
    assert result["paid_pilot"]["conversion"] == 0.5
    assert result["lessons"]["week_two_return_rate"] == 1
    assert result["usage"]["estimated_usd_per_response"] == 0.01
    assert "private-profile" not in json.dumps(result)
    data["offers"][0]["refunded_pence"] = 400
    assert report(data)["gate_results"]["refund_rate"] == "pass"
    data["offers"][1]["refunded_pence"] = 400
    assert report(data)["decision"] == "investigate"


def test_small_groups_are_suppressed_and_do_not_become_zero():
    data = empty()
    data["feedback"] = [{"usefulness": 4, "reuse": "yes", "monthly_price": "free_only", "main_barrier": "price"}]
    data["offers"] = [{"price_pence": 400, "paid_pence": 400, "refunded_pence": 0}]
    result = report(data)
    assert result["feedback"] == {"status": "suppressed", "responses": None}
    assert result["paid_pilot"] == {"status": "suppressed", "offers": None}
    assert result["decision"] == "collect_data"
    data["feedback"] *= 9
    data["feedback"].append({"usefulness": 2, "reuse": "no", "monthly_price": "free_only", "main_barrier": "price"})
    result = report(data)
    assert result["feedback"]["reuse"] is None
    assert result["feedback"]["mean_usefulness"] == 3.8


def populate_stores(tmp_path):
    profile = "private-profile"
    bot = memory.ensure_bot(profile)
    with closing(memory.connect()) as db, db:
        db.execute("INSERT INTO pilot_feedback VALUES (?, ?, ?, ?, ?, ?)",
                   (bot["bot_id"], 4, "yes", "gbp_4_7", "none", NOW.timestamp()))
    pilot_offers.offer("test-cohort", 400, END)
    lesson = Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", state="results", practice_mode="quick")
    brains.save(lesson)
    path = tmp_path / "spend.json"
    Spend("live", 10, str(path)).add("chat", DEFAULT_MODEL, {"promptTokenCount": 1000})
    return path


def test_sqlite_reader_uses_real_stores_without_identifiers(tmp_path):
    path = populate_stores(tmp_path)
    data = read_sqlite(memory.DB_PATH, brains.DB_PATH, path)
    assert len(data["feedback"]) == len(data["offers"]) == len(data["lessons"]) == 1
    result = current_report(data)
    assert result["usage"]["status"] == "suppressed"
    assert data["ledger"][USAGE_KEY]
    assert "private-profile" not in json.dumps(result)
    assert "test-cohort" not in json.dumps(result)
    cmd = [sys.executable, "-m", "tools.pilot_dashboard", "--backend", "sqlite",
           "--memory-db", str(memory.DB_PATH), "--brains-db", str(brains.DB_PATH), "--ledger", str(path)]
    run = subprocess.run(cmd, capture_output=True, text=True, check=True, env=os.environ.copy())
    assert json.loads(run.stdout)["decision"] == "collect_data"


def test_postgres_reader(postgres, tmp_path):
    path = populate_stores(tmp_path)
    # PostgreSQL stores model usage in the shared ledger.
    Spend("live", 10, str(path)).add("chat", DEFAULT_MODEL, {"promptTokenCount": 1000})
    data = read_postgres(postgres)
    assert len(data["feedback"]) == len(data["offers"]) == len(data["lessons"]) == 1
    assert current_report(data)["usage"]["status"] == "suppressed"
    assert data["ledger"][USAGE_KEY]


def test_invalid_gates_and_date_ranges():
    with pytest.raises(ValueError):
        report(empty(), Gates(min_group=10, min_feedback=5))
    with pytest.raises(ValueError):
        report(empty(), Gates(max_usd_per_response=float("nan")))
    with pytest.raises(ValueError):
        build_report(empty(), as_of=NOW, start=END, end=START)
