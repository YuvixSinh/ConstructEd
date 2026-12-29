"""Local synthetic SQLite workload. Does not use the app's configured databases."""
from __future__ import annotations

import argparse
import json
import os
import statistics
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from app import brains, curriculum, memory, memory_graph, memory_recall, review


def seed(profiles, topics, ideas):
    with closing(memory.connect()) as db, db:
        for p in range(profiles):
            bot = f"bot-{p}"
            db.execute("INSERT INTO bots VALUES (?, ?, ?, 1)", (bot, f"profile-{p}", f"Bot {p}"))
            for t in range(topics):
                key, title = f"maths:standard:topic {t}", f"Topic {t}"
                db.execute("INSERT INTO topics VALUES (?, ?, ?, 'maths', 'standard', '{}', 0)",
                           (bot, key, title))
                memory_recall.index_topic(db, bot, key, title)
                review.sync(db, bot, key, True, 0)
                for n in range(ideas):
                    ident = f"{p}-{t}-{n}"
                    text = f"Fraction concept {n} for topic {t} has a worked example."
                    db.execute("INSERT INTO nodes VALUES (?, ?, ?, ?, ?, 'active', ?)",
                               (ident, bot, key, f"b{n}", text, .5 + n / (2 * ideas)))
                    db.executemany("INSERT INTO terms VALUES (?, ?, ?)",
                                   ((bot, term, ident) for term in memory_graph._terms(text)))
                    if n:
                        a, b = sorted((f"{p}-{t}-{n-1}", ident))
                        db.execute("INSERT INTO edges VALUES (?, ?, ?, .7)", (bot, a, b))


def summary(values):
    ordered = sorted(values)
    return {"median_ms": round(statistics.median(ordered), 2),
            "p95_ms": round(ordered[min(len(ordered) - 1, int(len(ordered) * .95))], 2),
            "max_ms": round(ordered[-1], 2)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in (("profiles", 20), ("topics", 50), ("ideas", 8), ("requests", 100), ("workers", 8)):
        parser.add_argument(f"--{name}", type=int, default=default)
    args = parser.parse_args()
    if min(vars(args).values()) < 1:
        parser.error("All values must be positive.")
    # This workload must always use the temporary SQLite files below, even
    # when the operator's environment points at a shared learner database.
    os.environ["LEARNER_DATABASE_URL"] = ""
    with tempfile.TemporaryDirectory(prefix="get-it-bench-") as folder:
        memory.DB_PATH = Path(folder) / "memory.sqlite3"
        brains.DB_PATH = Path(folder) / "brains.sqlite3"
        curriculum.DB_PATH = Path(folder) / "curriculum.sqlite3"
        start = time.perf_counter()
        seed(args.profiles, args.topics, args.ideas)
        seed_seconds = time.perf_counter() - start

        def work(i):
            p, t = i % args.profiles, (i // args.profiles) % args.topics
            key = f"maths:standard:topic {t}"
            timings = {}
            with closing(memory.connect()) as db:
                for name, operation in (
                    ("graph", lambda: memory_graph.preview(db, f"bot-{p}", 120)),
                    ("recall", lambda: memory_recall.recall(db, f"bot-{p}", f"Topic {t}", key)),
                ):
                    at = time.perf_counter()
                    operation()
                    timings[name] = (time.perf_counter() - at) * 1000
            at = time.perf_counter()
            with closing(memory.connect()) as db, db:
                db.execute("UPDATE review_schedule SET version=version+1 WHERE bot_id=? AND topic_key=?",
                           (f"bot-{p}", key))
            timings["write"] = (time.perf_counter() - at) * 1000
            return timings

        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            results = list(pool.map(work, range(args.requests)))
        elapsed = time.perf_counter() - start
        size = sum(p.stat().st_size for p in Path(folder).iterdir() if p.is_file())
        print(json.dumps({"workload": vars(args), "nodes": args.profiles * args.topics * args.ideas,
                          "seed_seconds": round(seed_seconds, 2), "elapsed_seconds": round(elapsed, 2),
                          "iterations_per_second": round(args.requests / elapsed, 2),
                          "database_bytes": size,
                          "latency": {name: summary([r[name] for r in results]) for name in results[0]}}, indent=2))


if __name__ == "__main__":
    main()
