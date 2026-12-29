"""Measure progress overview with many repeated attempts on isolated SQLite stores."""
from __future__ import annotations

import argparse
import json
import os
import time
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from app import authored_practice, brains, learning_progress, memory, review
from tools.benchmark_storage import summary


def seed(topics: int, repeats: int) -> None:
    authored = [topic["id"] for topic in authored_practice.bank()["topics"]]
    with closing(memory.connect()) as db, db:
        db.execute("INSERT INTO bots VALUES ('bench-bot', 'bench-profile', 'Bench', 1)")
        for t in range(topics):
            key = f"maths:standard:bench topic {t}"
            db.execute("INSERT INTO topics VALUES ('bench-bot', ?, ?, 'maths', 'standard', '{}', ?)",
                       (key, f"Bench topic {t}", t))
            review.sync(db, "bench-bot", key, True, t)
            db.executemany("""INSERT INTO topic_practice_attempts
                (id, bot_id, topic_key, fingerprint, answers, score, total, completed_at, attempt_number)
                VALUES (?, 'bench-bot', ?, 'fingerprint', '', ?, 5, ?, ?)""",
                ((f"p-{t}-{i}", key, i % 6, t * repeats + i, i + 1) for i in range(repeats)))
            db.executemany("INSERT INTO review_attempts VALUES (?, 'bench-bot', ?, 'good', '', ?, ?)",
                ((f"r-{t}-{i}", key, t * repeats + i, t * repeats + i + 100) for i in range(repeats)))
        for t, ident in enumerate(authored):
            db.executemany("INSERT INTO authored_practice_attempts VALUES ('bench-profile', ?, ?, '{}', '{}', ?, 5, ?)",
                ((f"a-{t}-{i}", ident, i % 6, t * repeats + i) for i in range(repeats)))
    with closing(brains.connect()):
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topics", type=int, default=40)
    parser.add_argument("--repeats", type=int, default=1000)
    parser.add_argument("--requests", type=int, default=20)
    args = parser.parse_args()
    if min(vars(args).values()) < 1:
        parser.error("All values must be positive.")
    os.environ["LEARNER_DATABASE_URL"] = ""
    with TemporaryDirectory(prefix="get-it-progress-history-") as folder:
        memory.DB_PATH, brains.DB_PATH = Path(folder) / "memory.sqlite3", Path(folder) / "brains.sqlite3"
        start = time.perf_counter()
        seed(args.topics, args.repeats)
        seed_seconds = time.perf_counter() - start
        timings = []
        for _ in range(args.requests):
            start = time.perf_counter()
            result = learning_progress.overview("bench-profile")
            timings.append((time.perf_counter() - start) * 1000)
            assert result["summary"]["practice_attempts"] == args.topics * args.repeats
        print(json.dumps({"workload": vars(args), "seed_seconds": round(seed_seconds, 2),
                          "overview": summary(timings)}, indent=2))


if __name__ == "__main__":
    main()
