"""Read-only aggregate pilot decision report for operators."""
from __future__ import annotations

import argparse
import json
import math
import os
import sqlite3
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Gates:
    min_group: int = 5
    min_feedback: int = 10
    min_offers: int = 20
    min_purchases: int = 5
    min_retention: int = 10
    min_responses: int = 20
    min_usefulness: float = 4.0
    min_conversion: float = 0.20
    max_refund_rate: float = 0.10
    min_week_two_return: float = 0.30
    max_usd_per_response: float = 0.03

    def validate(self):
        if min(self.min_group, self.min_feedback, self.min_offers, self.min_purchases,
               self.min_retention, self.min_responses) < 1:
            raise ValueError("All minimum sample sizes must be positive.")
        if min(self.min_feedback, self.min_offers, self.min_purchases,
               self.min_retention, self.min_responses) < self.min_group:
            raise ValueError("Sample sizes must be at least the minimum group size.")
        if not all(math.isfinite(value) for value in (self.min_usefulness, self.min_conversion,
                self.max_refund_rate, self.min_week_two_return, self.max_usd_per_response)):
            raise ValueError("Decision thresholds must be finite.")
        if not 1 <= self.min_usefulness <= 5 or not all(
            0 <= value <= 1 for value in (self.min_conversion, self.max_refund_rate, self.min_week_two_return)
        ) or self.max_usd_per_response <= 0:
            raise ValueError("Decision thresholds are outside their allowed ranges.")


def _lesson_metadata(rows):
    from app import storage

    records = []
    for row in rows:
        snapshot = json.loads(storage.unpack_json(row["snapshot"]))
        session = snapshot["session"] if snapshot.get("_snapshot_format") == "parts-v1" else snapshot
        records.append({"profile_id": row["profile_id"], "created": session["created"],
                        "updated_at": row["updated_at"], "mode": session.get("practice_mode", "exam"),
                        "completed": session["state"] == "results"})
    return records


def _read_table(db, name, columns, *, postgres=False):
    # Names and columns come exclusively from the fixed queries below.
    exists = (db.execute("SELECT to_regclass(%s) AS name", (name,)).fetchone()["name"] is not None
              if postgres else bool(db.execute(
                  "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()))
    if not exists:
        return None
    return [dict(row) for row in db.execute(f"SELECT {columns} FROM {name}")]


def _memory_tables(db, prefix="", *, postgres=False):
    feedback = _read_table(db, prefix + "pilot_feedback", "usefulness, reuse, monthly_price, main_barrier",
                           postgres=postgres)
    offers = _read_table(db, prefix + "pilot_offers", "price_pence, paid_pence, refunded_pence", postgres=postgres)
    return feedback, offers


def _brain_table(db, prefix="", *, postgres=False):
    rows = _read_table(db, prefix + "brains", "profile_id, snapshot, updated_at", postgres=postgres)
    return None if rows is None else _lesson_metadata(rows)


def _sqlite_read(path, reader):
    if not path.is_file():
        return None
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        return reader(db)


def read_sqlite(memory_path: Path, brains_path: Path, ledger_path: Path):
    memory = _sqlite_read(memory_path, _memory_tables)
    lessons = _sqlite_read(brains_path, _brain_table)
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.is_file() else None
    return {"feedback": memory[0] if memory else None, "offers": memory[1] if memory else None,
            "lessons": lessons, "ledger": ledger}


def read_postgres(dsn: str):
    import psycopg
    from psycopg.rows import dict_row
    from app.spend_storage import USAGE_KEY

    with psycopg.connect(dsn, row_factory=dict_row) as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        feedback, offers = _memory_tables(db, "constructed_memory.", postgres=True)
        lessons = _brain_table(db, "constructed_brains.", postgres=True)
        daily = _read_table(db, "constructed_usage.usage_daily",
                            "day, purpose, role, model, responses, input_tokens, cached_tokens, output_tokens, estimated_usd",
                            postgres=True)
        totals = _read_table(db, "constructed_usage.spend_totals", "purpose, estimated_usd", postgres=True)
        ledger = None
        if totals is not None:
            ledger = {row["purpose"]: float(row["estimated_usd"]) for row in totals}
            if daily is not None:
                history = ledger[USAGE_KEY] = {}
                for row in daily:
                    usage = {key: row[key] for key in ("responses", "input_tokens", "cached_tokens", "output_tokens")}
                    usage["estimated_usd"] = float(row["estimated_usd"])
                    history.setdefault(row["day"].isoformat(), {}).setdefault(row["purpose"], {}).setdefault(
                        row["role"], {})[row["model"]] = usage
    return {"feedback": feedback, "offers": offers, "lessons": lessons, "ledger": ledger}


def _safe_counts(counts, minimum):
    return all(count == 0 or count >= minimum for count in counts)


def _feedback(rows, minimum):
    from app.pilot_feedback import aggregate

    if rows is None:
        return {"status": "missing"}, None
    raw = aggregate(rows)
    if 0 < raw["responses"] < minimum:
        return {"status": "suppressed", "responses": None}, raw
    result = {"status": "available", **raw}
    for field in ("reuse", "monthly_price", "main_barrier"):
        if not _safe_counts(raw[field].values(), minimum):
            result[field] = None
    return result, raw


def _offer_totals(rows):
    purchases = sum(row["paid_pence"] is not None for row in rows)
    refunded = sum(row["refunded_pence"] > 0 for row in rows)
    gross = sum(row["paid_pence"] or 0 for row in rows)
    refunds = sum(row["refunded_pence"] for row in rows)
    return {"offers": len(rows), "purchases": purchases, "refunded_purchases": refunded,
            "gross_pence": gross, "refunded_pence": refunds, "net_pence": gross - refunds,
            "conversion": round(purchases / len(rows), 4) if rows else None,
            "refund_rate": round(refunded / purchases, 4) if purchases else None}


def _safe_offers(totals, minimum):
    return _safe_counts((totals["offers"], totals["purchases"], totals["offers"] - totals["purchases"],
                         totals["refunded_purchases"], totals["purchases"] - totals["refunded_purchases"]), minimum)


def _offers(rows, minimum):
    if rows is None:
        return {"status": "missing"}, None
    raw = _offer_totals(rows)
    if 0 < raw["offers"] < minimum:
        return {"status": "suppressed", "offers": None}, raw
    result = {"status": "available", "offers": raw["offers"], "currency": "GBP"}
    if _safe_offers(raw, minimum):
        result.update(raw)
    else:
        result["outcomes_suppressed"] = True
    by_price = {}
    for row in rows:
        by_price.setdefault(row["price_pence"], []).append(row)
    groups = [{"price_pence": price, **_offer_totals(group)} for price, group in sorted(by_price.items())]
    result["by_price"] = groups if all(_safe_offers(group, minimum) for group in groups) else None
    return result, raw


def _lessons(rows, as_of, minimum):
    from tools.pilot_report import summarize

    if rows is None:
        return {"status": "missing"}, None
    raw = summarize(rows, as_of.timestamp())
    if 0 < raw["profiles_with_lessons"] < minimum:
        return {"status": "suppressed"}, raw
    result = {key: raw[key] for key in ("profiles_with_lessons", "lessons", "profiles_with_completed_lesson",
                                       "completed_lessons", "median_minutes_to_completion",
                                       "week_two_eligible_profiles", "week_two_returning_profiles", "week_two_return_rate")}
    if not _safe_counts((raw["profiles_with_completed_lesson"],
                         raw["profiles_with_lessons"] - raw["profiles_with_completed_lesson"]), minimum):
        for key in ("profiles_with_completed_lesson", "completed_lessons", "median_minutes_to_completion"):
            result[key] = None
    if not _safe_counts((raw["week_two_eligible_profiles"], raw["week_two_returning_profiles"],
                         raw["week_two_eligible_profiles"] - raw["week_two_returning_profiles"]), minimum):
        for key in ("week_two_eligible_profiles", "week_two_returning_profiles", "week_two_return_rate"):
            result[key] = None
    return {"status": "available", **result}, raw


def _usage(ledger, start, end, purpose, minimum):
    from tools.usage_report import summarize
    from app.spend_storage import USAGE_KEY

    if ledger is None:
        return {"status": "missing"}, None
    if USAGE_KEY not in ledger:
        return {"status": "legacy_only", "lifetime_estimated_usd": ledger.get(purpose, 0)}, None
    raw = summarize(ledger, start, end, purpose)
    n = raw["totals"]["responses"]
    if 0 < n < minimum:
        return {"status": "suppressed", "responses": None}, raw
    result = {"status": "available", **raw}
    if any(0 < group["responses"] < minimum for group in raw["by_role_and_model"]):
        result["by_role_and_model"] = None
    result["estimated_usd_per_response"] = round(raw["totals"]["estimated_usd"] / n, 6) if n else None
    return result, raw


def _gate(enough, passes):
    return "insufficient_data" if not enough else "pass" if passes else "review"


def build_report(data, *, as_of, start, end, purpose="live", gates=Gates()):
    gates.validate()
    if as_of.tzinfo is None or start > end or end > as_of.astimezone(timezone.utc).date():
        raise ValueError("Use a timezone-aware observation time and a valid usage date range.")
    feedback, f = _feedback(data["feedback"], gates.min_group)
    offers, o = _offers(data["offers"], gates.min_group)
    lessons, l = _lessons(data["lessons"], as_of, gates.min_group)
    usage, u = _usage(data["ledger"], start, end, purpose, gates.min_group)
    if start < as_of.astimezone(timezone.utc).date() - timedelta(days=89):
        usage["coverage_warning"] = "The app retains approximately 90 days of detailed usage; older records may be absent."
    cost = u["totals"] if u else None
    feedback_mean = (sum(row["usefulness"] for row in data["feedback"]) / len(data["feedback"])
                     if data["feedback"] else None)
    decisions = {
        "usefulness": _gate(f is not None and f["responses"] >= gates.min_feedback,
                            feedback_mean is not None and feedback_mean >= gates.min_usefulness),
        "paid_conversion": _gate(o is not None and o["offers"] >= gates.min_offers,
                                 bool(o and o["offers"] and o["purchases"] / o["offers"] >= gates.min_conversion)),
        "refund_rate": _gate(o is not None and o["purchases"] >= gates.min_purchases,
                             bool(o and o["purchases"] and o["refunded_purchases"] / o["purchases"] <= gates.max_refund_rate)),
        "week_two_return": _gate(l is not None and l["week_two_eligible_profiles"] >= gates.min_retention,
                                bool(l and l["week_two_return_rate"] is not None and
                                     l["week_two_returning_profiles"] / l["week_two_eligible_profiles"] >= gates.min_week_two_return)),
        "estimated_model_cost": _gate(cost is not None and cost["responses"] >= gates.min_responses and cost["estimated_usd"] > 0,
                                      bool(cost and cost["responses"] and
                                           cost["estimated_usd"] / cost["responses"] <= gates.max_usd_per_response)),
    }
    decision = ("investigate" if "review" in decisions.values() else
                "collect_data" if "insufficient_data" in decisions.values() else "continue_pilot")
    return {"generated_at_utc": as_of.astimezone(timezone.utc).isoformat(), "decision": decision,
            "suggested_gates": asdict(gates), "gate_results": decisions,
            "scopes": {"feedback": "Current latest voluntary response per bot",
                       "offers": "All currently recorded offers, payments and cumulative refunds; no offer expiry is tracked",
                       "lessons": "Current saved lesson snapshots; week two is 7–14 days after first completion",
                       "usage": "Recorded provider usage only, selected UTC dates and purpose"},
            "feedback": feedback, "paid_pilot": offers, "lessons": lessons, "usage": usage,
            "limitations": [
                "Populations are not linked. Survey intent is self-selected and does not establish purchases.",
                "Offer conversion covers recorded offers only. Reconcile manual payments and refunds externally.",
                "Browser profiles can split people. Saved lesson updates are a proxy for completion time.",
                "Usage estimates exclude failed or unreported calls and are not provider invoices or gross margin.",
                "The gates are suggested pilot heuristics. They do not establish efficacy or market demand.",
                "Small aggregate groups may be suppressed. This report does not provide formal anonymization."]}


def main():
    load_dotenv(ROOT / ".env")
    from app import brains, memory

    now = datetime.now(timezone.utc)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("auto", "sqlite", "postgres"), default="auto")
    parser.add_argument("--memory-db", type=Path, default=memory.DB_PATH)
    parser.add_argument("--brains-db", type=Path, default=brains.DB_PATH)
    parser.add_argument("--ledger", type=Path, default=Path(os.getenv("SPEND_PATH", ROOT / ".spend.json")))
    parser.add_argument("--from-date", type=date.fromisoformat, default=now.date() - timedelta(days=29))
    parser.add_argument("--through-date", type=date.fromisoformat, default=now.date())
    parser.add_argument("--purpose", default="live")
    for name, default in asdict(Gates()).items():
        parser.add_argument("--" + name.replace("_", "-"), type=type(default), default=default)
    args = parser.parse_args()
    gates = Gates(**{name: getattr(args, name) for name in asdict(Gates())})
    try:
        gates.validate()
        if args.from_date > args.through_date or args.through_date > now.date():
            raise ValueError("Usage dates must be ordered and cannot extend into the future.")
        dsn = os.getenv("LEARNER_DATABASE_URL", "")
        postgres = args.backend == "postgres" or (args.backend == "auto" and bool(dsn))
        if postgres and not dsn:
            raise ValueError("Set LEARNER_DATABASE_URL for PostgreSQL.")
        data = read_postgres(dsn) if postgres else read_sqlite(args.memory_db, args.brains_db, args.ledger)
        report = build_report(data, as_of=now, start=args.from_date, end=args.through_date,
                              purpose=args.purpose, gates=gates)
    except ValueError as exc:
        parser.exit(1, f"Cannot produce pilot report: {exc}\n")
    except Exception:
        # Connection errors can contain environment configuration details.
        parser.exit(1, "Cannot read pilot data. Check the configured stores and installed dependencies.\n")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
