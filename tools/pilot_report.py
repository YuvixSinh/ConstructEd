"""Report aggregate pilot usage from saved lessons without exposing learner IDs."""
from __future__ import annotations

import argparse
import json
import sqlite3
import statistics
import time
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DAY = 86400


def summarize(records: list[dict], as_of: float) -> dict:
    by_profile = defaultdict(list)
    modes = Counter()
    durations = []
    for row in records:
        if row["created"] > as_of:
            continue
        by_profile[row["profile_id"]].append(row)
        modes[row["mode"]] += 1
        if row["completed"] and row["updated_at"] <= as_of:
            durations.append(max(0, row["updated_at"] - row["created"]) / 60)
    completed_profiles = eligible = returned = 0
    for lessons in by_profile.values():
        completions = sorted(r["updated_at"] for r in lessons
                             if r["completed"] and r["updated_at"] <= as_of)
        if not completions:
            continue
        completed_profiles += 1
        first = completions[0]
        if first <= as_of - 14 * DAY:
            eligible += 1
            returned += any(first + 7 * DAY <= stamp < first + 14 * DAY for stamp in completions[1:])
    return {"as_of_utc": datetime.fromtimestamp(as_of, timezone.utc).isoformat(),
            "profiles_with_lessons": len(by_profile), "lessons": sum(modes.values()),
            "lessons_by_mode": dict(modes), "profiles_with_completed_lesson": completed_profiles,
            "completed_lessons": len(durations),
            "median_minutes_to_completion": round(statistics.median(durations), 1) if durations else None,
            "week_two_eligible_profiles": eligible, "week_two_returning_profiles": returned,
            "week_two_return_rate": round(returned / eligible, 3) if eligible else None,
            "payment_data": "Not recorded by the app."}


def read_records(path: Path) -> list[dict]:
    from app import storage

    if not path.is_file():
        return []
    records = []
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        for row in db.execute("SELECT profile_id, snapshot, updated_at FROM brains"):
            snapshot = json.loads(storage.unpack_json(row["snapshot"]))
            session = snapshot["session"] if snapshot.get("_snapshot_format") == "parts-v1" else snapshot
            records.append({"profile_id": row["profile_id"], "created": session["created"],
                            "updated_at": row["updated_at"], "mode": session.get("practice_mode", "exam"),
                            "completed": session["state"] == "results"})
    return records


def main():
    load_dotenv(ROOT / ".env")
    from app import brains

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=brains.DB_PATH)
    parser.add_argument("--as-of", help="ISO 8601 UTC timestamp, for example 2026-12-29T12:00:00+00:00")
    args = parser.parse_args()
    stamp = datetime.fromisoformat(args.as_of).timestamp() if args.as_of else time.time()
    print(json.dumps(summarize(read_records(args.database), stamp), indent=2))


if __name__ == "__main__":
    main()
