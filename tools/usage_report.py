"""Summarize recorded Gemini usage estimates without prompt contents."""
from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("responses", "input_tokens", "cached_tokens", "output_tokens", "estimated_usd")


def summarize(ledger: dict, start: date, end: date, purpose: str) -> dict:
    from app.llm import USAGE_KEY

    totals = {field: 0 for field in FIELDS}
    groups = {}
    for day, purposes in ledger.get(USAGE_KEY, {}).items():
        if not start.isoformat() <= day <= end.isoformat():
            continue
        for role, models in purposes.get(purpose, {}).items():
            for model, usage in models.items():
                group = groups.setdefault((role, model), {field: 0 for field in FIELDS})
                for field in FIELDS:
                    group[field] += usage[field]
                    totals[field] += usage[field]
    def rounded(values):
        return {**values, "estimated_usd": round(values["estimated_usd"], 6)}

    return {"from_utc": start.isoformat(), "through_utc": end.isoformat(), "purpose": purpose,
            "lifetime_estimated_usd": ledger.get(purpose, 0), "totals": rounded(totals),
            "by_role_and_model": [{"role": role, "model": model, **rounded(values)}
                                  for (role, model), values in sorted(groups.items())],
            "coverage": "Provider responses with usage metadata recorded by this app. Older ledgers, failed requests and unreported usage are excluded from the period totals."}


def main() -> None:
    load_dotenv(ROOT / ".env")
    today = datetime.now(timezone.utc).date()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, help="Read this JSON file instead of the configured database or default file")
    parser.add_argument("--from-date", type=date.fromisoformat, default=today - timedelta(days=29))
    parser.add_argument("--through-date", type=date.fromisoformat, default=today)
    parser.add_argument("--purpose", default="live")
    args = parser.parse_args()
    if args.from_date > args.through_date:
        parser.error("The start date must be on or before the end date.")
    path = args.ledger or Path(os.getenv("SPEND_PATH", ROOT / ".spend.json"))
    dsn = os.getenv("LEARNER_DATABASE_URL", "")
    if dsn and args.ledger is None:
        from app.spend_storage import LedgerError, PostgresLedger
        try:
            ledger = PostgresLedger(dsn, path).snapshot()
        except LedgerError:
            parser.exit(1, "The shared usage ledger is unavailable.\n")
    else:
        ledger = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    print(json.dumps(summarize(ledger, args.from_date, args.through_date, args.purpose), indent=2))


if __name__ == "__main__":
    main()
