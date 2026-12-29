"""Read-only aggregate report for learner checks and the free pilot allowance."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import time

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DELAY = 7 * 86400


def aggregate(rows, as_of, minimum=5):
    """Summarise one row per study without exposing profile identifiers."""
    from app import outcome_bank

    if minimum < 2:
        raise ValueError("The minimum group size must be at least two.")
    groups = {}
    for row in rows:
        key = (row["topic_id"], row["method"], row["bank_version"])
        group = groups.setdefault(key, {"enrolled": 0, "baseline": [0, 0.0], "immediate": [0, 0.0], "delayed": [0, 0.0],
                                       "paired_immediate": [0, 0.0], "paired_delayed": [0, 0.0], "due": 0,
                                       "scope": row["scope"]})
        def add(cell, value):
            cell[0] += 1
            cell[1] += value
        group["enrolled"] += 1
        for stage in ("baseline", "immediate", "delayed"):
            score, total = row[f"{stage}_score"], row[f"{stage}_total"]
            if score is not None and total:
                add(group[stage], 100 * score / total)
        baseline = (100 * row["baseline_score"] / row["baseline_total"]
                    if row["baseline_total"] else None)
        for stage in ("immediate", "delayed"):
            if baseline is not None and row[f"{stage}_total"]:
                add(group[f"paired_{stage}"], 100 * row[f"{stage}_score"] / row[f"{stage}_total"] - baseline)
        if row["immediate_at"] is not None and row["immediate_at"] + DELAY <= as_of:
            group["due"] += 1
    result = []
    for (topic, method, version), group in sorted(groups.items()):
        n = group["enrolled"]
        counts = [n, *(group[s][0] for s in ("baseline", "immediate", "delayed", "paired_immediate", "paired_delayed")),
                  group["due"]]
        # Suppress small cells and their complements, including missing follow-ups.
        counts += [n - count for count in counts[1:]] + [group["due"] - group["delayed"][0]]
        label = outcome_bank.TOPICS.get(topic, {})
        if group["scope"]:
            label = json.loads(group["scope"])
        entry = {"topic": label.get("topic", topic), "subject": label.get("subject"),
                 "level": label.get("level"), "method": method, "bank_version": version}
        if any(0 < count < minimum for count in counts):
            result.append({**entry, "status": "suppressed"})
            continue
        def mean(cell):
            return round(cell[1] / cell[0], 2) if cell[0] else None
        result.append({**entry, "status": "available", "enrolled": n, "followups_due": group["due"],
                       "stages": {stage: {"count": group[stage][0], "mean_percent": mean(group[stage])}
                                  for stage in ("baseline", "immediate", "delayed")},
                       "paired_change_percentage_points": {
                           stage: {"count": group[f"paired_{stage}"][0], "mean_change": mean(group[f"paired_{stage}"])}
                           for stage in ("immediate", "delayed")}})
    return result


def trial_funnel(counts, minimum):
    buckets = [0, 0, 0]
    for count in counts:
        for i in range(min(3, count)):
            buckets[i] += 1
    cells = buckets + [buckets[0] - buckets[1], buckets[1] - buckets[2]]
    if any(0 < count < minimum for count in cells):
        return {"status": "suppressed"}
    return {"status": "available", "profiles_started_at_least": dict(zip(("one", "two", "three"), buckets))}


def read(db, as_of, minimum=5, postgres=False):
    prefix = "constructed_memory." if postgres else ""
    placeholder = "%s" if postgres else "?"
    sql = f"""SELECT s.topic_id, s.method, s.bank_version, s.immediate_at, g.scope,
        b.score AS baseline_score, b.total AS baseline_total,
        i.score AS immediate_score, i.total AS immediate_total,
        d.score AS delayed_score, d.total AS delayed_total
        FROM {prefix}outcome_studies s
        LEFT JOIN {prefix}outcome_generated_banks g ON g.id=s.topic_id
        LEFT JOIN {prefix}outcome_submissions b ON b.profile_id=s.profile_id AND b.topic_id=s.topic_id
            AND b.stage='baseline' AND b.completed_at<={placeholder}
        LEFT JOIN {prefix}outcome_submissions i ON i.profile_id=s.profile_id AND i.topic_id=s.topic_id
            AND i.stage='immediate' AND i.completed_at<={placeholder}
        LEFT JOIN {prefix}outcome_submissions d ON d.profile_id=s.profile_id AND d.topic_id=s.topic_id
            AND d.stage='delayed' AND d.completed_at<={placeholder}
        WHERE s.started_at<={placeholder}"""
    rows = db.execute(sql, (as_of,) * 4)
    checks = aggregate(rows, as_of, minimum)
    trials = db.execute(f"""SELECT COUNT(*) AS n FROM {prefix}pilot_trial_sessions
        WHERE started_at<={placeholder} GROUP BY profile_id""", (as_of,))
    return {"as_of_utc": datetime.fromtimestamp(as_of, timezone.utc).isoformat(),
            "minimum_group": minimum, "checks": checks,
            "trial": trial_funnel((r["n"] for r in trials), minimum),
            "interpretation": "Study methods are self-selected. Changes are descriptive and cannot establish causation."}


def main():
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=Path(os.getenv("MEMORY_DB", ROOT / ".local/memory.sqlite3")))
    parser.add_argument("--minimum-group", type=int, default=5)
    parser.add_argument("--as-of", help="ISO 8601 timestamp with timezone")
    args = parser.parse_args()
    if args.minimum_group < 2:
        parser.error("minimum-group must be at least two")
    stamp = time.time()
    if args.as_of:
        date = datetime.fromisoformat(args.as_of)
        if date.tzinfo is None:
            parser.error("as-of must include a timezone")
        stamp = date.timestamp()
    dsn = os.getenv("LEARNER_DATABASE_URL")
    if dsn:
        import psycopg
        from psycopg.rows import dict_row
        with psycopg.connect(dsn, row_factory=dict_row) as db:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            result = read(db, stamp, args.minimum_group, postgres=True)
    else:
        with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            result = read(db, stamp, args.minimum_group)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
