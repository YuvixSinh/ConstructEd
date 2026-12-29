"""Measure the progress overview on isolated synthetic SQLite data."""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from app import brains, learning_progress, memory, review
from tools.benchmark_storage import summary


def seed(profiles: int, topics: int, attempts: int) -> None:
    with closing(memory.connect()) as db, db:
        for p in range(profiles):
            bot = f"bot-{p}"
            db.execute("INSERT INTO bots VALUES (?, ?, ?, 1)", (bot, f"profile-{p}", bot))
            for t in range(topics):
                key = f"maths:standard:topic {t}"
                db.execute("INSERT INTO topics VALUES (?, ?, ?, 'maths', 'standard', '{}', ?)",
                           (bot, key, f"Topic {t}", t))
                review.sync(db, bot, key, True, t)
                db.executemany("""INSERT INTO topic_practice_attempts
                    (id, bot_id, topic_key, fingerprint, answers, score, total, completed_at, attempt_number)
                    VALUES (?, ?, ?, ?, '01230', ?, 5, ?, ?)""",
                    ((f"{p}-{t}-{a}", bot, key, "a" * 64, a % 6, t * attempts + a, a + 1)
                     for a in range(attempts)))
                db.executemany("INSERT INTO review_attempts VALUES (?, ?, ?, 'good', '', ?, ?)",
                    ((f"r-{p}-{t}-{a}", bot, key, t * attempts + a, t * attempts + a + 100)
                     for a in range(attempts)))
    with closing(brains.connect()):
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in (("profiles", 10), ("topics", 250), ("attempts", 5), ("requests", 100), ("workers", 8)):
        parser.add_argument(f"--{name}", type=int, default=default)
    args = parser.parse_args()
    if min(vars(args).values()) < 1:
        parser.error("All values must be positive.")
    os.environ["LEARNER_DATABASE_URL"] = ""
    with TemporaryDirectory(prefix="get-it-progress-bench-") as folder:
        memory.DB_PATH = Path(folder) / "memory.sqlite3"
        brains.DB_PATH = Path(folder) / "brains.sqlite3"
        start = time.perf_counter()
        seed(args.profiles, args.topics, args.attempts)
        seeded = time.perf_counter() - start

        def work(i):
            at = time.perf_counter()
            result = learning_progress.overview(f"profile-{i % args.profiles}")
            assert result["summary"]["saved_topics"] == args.topics
            return (time.perf_counter() - at) * 1000

        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            timings = list(pool.map(work, range(args.requests)))
        elapsed = time.perf_counter() - start
        print(json.dumps({"workload": vars(args), "seed_seconds": round(seeded, 2),
                          "elapsed_seconds": round(elapsed, 2),
                          "overviews_per_second": round(args.requests / elapsed, 2),
                          "latency": summary(timings)}, indent=2))


if __name__ == "__main__":
    main()
