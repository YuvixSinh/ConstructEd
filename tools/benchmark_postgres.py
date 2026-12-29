"""Benchmark synthetic learner data in a disposable PostgreSQL database."""
from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from uuid import uuid4

from app import memory, memory_graph, memory_recall, storage
from tools.benchmark_storage import seed, summary


def run(dsn: str, profiles: int, topics: int, ideas: int, requests: int, workers: int) -> dict:
    import psycopg
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    name = "gotit_benchmark_" + uuid4().hex
    target = make_conninfo(dsn, dbname=name)
    previous = os.environ.get("LEARNER_DATABASE_URL")
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            os.environ["LEARNER_DATABASE_URL"] = target
            start = time.perf_counter()
            seed(profiles, topics, ideas)
            seed_seconds = time.perf_counter() - start

            def work(i):
                p, t = i % profiles, (i // profiles) % topics
                key = f"maths:standard:topic {t}"
                timings = {}
                with closing(memory.connect()) as db:
                    for label, operation in (
                        ("graph", lambda: memory_graph.preview(db, f"bot-{p}", 120)),
                        ("recall", lambda: memory_recall.recall(db, f"bot-{p}", f"Topic {t}", key)),
                    ):
                        at = time.perf_counter()
                        operation()
                        timings[label] = (time.perf_counter() - at) * 1000
                at = time.perf_counter()
                with closing(memory.connect()) as db, db:
                    db.execute("UPDATE review_schedule SET version=version+1 WHERE bot_id=? AND topic_key=?",
                               (f"bot-{p}", key))
                timings["write"] = (time.perf_counter() - at) * 1000
                return timings

            start = time.perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                results = list(pool.map(work, range(requests)))
            elapsed = time.perf_counter() - start
            return {"workload": {"profiles": profiles, "topics": topics, "ideas": ideas,
                                 "requests": requests, "workers": workers},
                    "nodes": profiles * topics * ideas, "seed_seconds": round(seed_seconds, 2),
                    "elapsed_seconds": round(elapsed, 2), "iterations_per_second": round(requests / elapsed, 2),
                    "latency": {key: summary([r[key] for r in results]) for key in results[0]}}
        finally:
            storage.close_pools(target)
            if previous is None:
                os.environ.pop("LEARNER_DATABASE_URL", None)
            else:
                os.environ["LEARNER_DATABASE_URL"] = previous
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in (("profiles", 20), ("topics", 50), ("ideas", 8), ("requests", 100), ("workers", 8)):
        parser.add_argument(f"--{name}", type=int, default=default)
    args = parser.parse_args()
    if min(vars(args).values()) < 1:
        parser.error("All workload values must be positive")
    dsn = os.getenv("TEST_POSTGRES_DSN")
    if not dsn:
        parser.error("Set TEST_POSTGRES_DSN to a disposable test instance")
    print(json.dumps(run(dsn, **vars(args)), indent=2))


if __name__ == "__main__":
    main()
