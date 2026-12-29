"""Measure bounded independent-check pages on isolated synthetic SQLite data."""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from app import brains, learning_progress, memory, outcome_checks
from tools.benchmark_storage import summary


def seed(profiles: int, checks: int) -> None:
    scope = json.dumps({"topic": "Synthetic topic", "subject": "maths", "level": "standard", "aliases": []})
    with closing(memory.connect()) as db, db:
        db.executemany("""INSERT INTO outcome_generated_banks (id, scope, payload, updated_at)
            VALUES (?, ?, 'ready', 0)""", ((f"generated-bench-{i}", scope) for i in range(checks)))
        for profile in range(profiles):
            owner = f"profile-{profile}"
            db.executemany("""INSERT INTO outcome_studies VALUES
                (?, ?, 'generated-v1', 'get_it', '[]', 'waiting', ?, ?)""",
                ((owner, f"generated-bench-{i}", i, i + 1) for i in range(checks)))
            db.executemany("""INSERT INTO outcome_submissions VALUES
                (?, ?, ?, ?, '[]', 2, 3, ?)""",
                ((owner, f"generated-bench-{i}", stage, f"{i}-{stage}", i + 1)
                 for i in range(checks) for stage in ("baseline", "immediate")))
    with closing(brains.connect()):
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in (("profiles", 10), ("checks", 1000), ("requests", 100), ("workers", 8)):
        parser.add_argument(f"--{name}", type=int, default=default)
    args = parser.parse_args()
    if min(vars(args).values()) < 1:
        parser.error("All values must be positive.")
    os.environ["LEARNER_DATABASE_URL"] = ""
    with TemporaryDirectory(prefix="get-it-outcomes-bench-") as folder:
        memory.DB_PATH = Path(folder) / "memory.sqlite3"
        brains.DB_PATH = Path(folder) / "brains.sqlite3"
        start = time.perf_counter()
        seed(args.profiles, args.checks)
        seed_seconds = time.perf_counter() - start

        def work(i):
            owner = f"profile-{i % args.profiles}"
            at = time.perf_counter()
            result = learning_progress.overview(owner)
            assert len(result["outcome_checks"]) == min(20, args.checks)
            overview_ms = (time.perf_counter() - at) * 1000
            at = time.perf_counter()
            with closing(memory.connect()) as db:
                page = outcome_checks.page_summaries(db, owner, 0, limit=20, cursor=result["outcome_next_cursor"])
            assert len(page["checks"]) == (min(20, args.checks - 20) if args.checks > 20 else min(20, args.checks))
            return overview_ms, (time.perf_counter() - at) * 1000

        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            timings = list(pool.map(work, range(args.requests)))
        elapsed = time.perf_counter() - start
        print(json.dumps({"workload": vars(args), "seed_seconds": round(seed_seconds, 2),
                          "elapsed_seconds": round(elapsed, 2), "iterations_per_second": round(args.requests / elapsed, 2),
                          "overview": summary([t[0] for t in timings]),
                          "check_page": summary([t[1] for t in timings])}, indent=2))


if __name__ == "__main__":
    main()
