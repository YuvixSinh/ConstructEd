import json
from datetime import date, datetime, timedelta, timezone

from app.llm import DEFAULT_MODEL, USAGE_KEY, Spend
from tools.usage_report import summarize


def test_usage_rollups_keep_legacy_spend_and_report_only_requested_period(tmp_path):
    path = tmp_path / "spend.json"
    today = datetime.now(timezone.utc).date()
    old = today - timedelta(days=100)
    path.write_text(json.dumps({"live": 1.0, USAGE_KEY: {old.isoformat(): {}}}))
    spend = Spend("live", 10, str(path))
    usage = {"promptTokenCount": 1000, "cachedContentTokenCount": 200,
             "candidatesTokenCount": 100, "thoughtsTokenCount": 50}
    spend.add("teaching_turn", DEFAULT_MODEL, usage)
    spend.add("teaching_turn", DEFAULT_MODEL, usage)
    spend.add("chat", DEFAULT_MODEL, usage)
    ledger = json.loads(path.read_text())
    assert old.isoformat() not in ledger[USAGE_KEY]
    assert spend.total == ledger["live"] and spend.total > 1
    result = summarize(ledger, today, today, "live")
    assert result["totals"]["responses"] == 3
    assert result["totals"]["input_tokens"] == 3000
    assert result["totals"]["cached_tokens"] == 600
    assert result["totals"]["output_tokens"] == 450
    assert [row["role"] for row in result["by_role_and_model"]] == ["chat", "teaching_turn"]
    assert summarize(ledger, old, old, "live")["totals"]["responses"] == 0
    assert summarize(ledger, today, today, "other")["totals"]["responses"] == 0


def test_empty_legacy_ledger_does_not_invent_usage():
    result = summarize({"live": 2.0}, date(2026, 1, 1), date(2026, 1, 2), "live")
    assert result["lifetime_estimated_usd"] == 2.0
    assert result["totals"]["responses"] == 0
