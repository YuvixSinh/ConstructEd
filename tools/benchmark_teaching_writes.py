"""Compare PostgreSQL teaching writes in a disposable database.

Run from the repository root after installing requirements-postgres.txt:
  $env:TEST_POSTGRES_DSN = 'postgresql://.../test_admin_database'
  python -m tools.benchmark_teaching_writes --workers 8 --writes-per-worker 20

The DSN must point to a disposable PostgreSQL instance whose user can create
and drop databases. Each run creates a uniquely named database, prints its name
to stderr, and drops it after closing its pools. If interrupted, drop only the
printed gotit_write_bench_* database after confirming the process has stopped.
No application database is opened. The curriculum database is temporary too.

The serialized control wraps the current store in a process-wide lock. It is
a synthetic single-process comparison, not a measurement of an older release.
Times include waiting for a worker, connection or store lock once each write
starts, and exclude seeding, LLM calls and background note generation.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from app import curriculum, memory, storage
from app.models import Belief, Change, Message


CASES = ("distinct-bots", "same-bot-topics", "same-bot-topic")
MODES = ("current", "serialized-control")


def sample(topic_number: int, ideas: int, worker: int, turn: int) -> tuple[list[Belief], list[Message]]:
    """A stable-size notebook with one changed explanation on each write."""
    messages, beliefs = [], []
    for i in range(ideas):
        ident = f"m{i}"
        text = (f"Topic{topic_number} principle{i} connects example{i} with relation{i}."
                if i < ideas - 1 else f"Topic{topic_number} revision{worker}turn{turn} explains relation{i}.")
        change = Change(message_id=ident, op="add", after=text, evidence_type="reason", quote=text)
        beliefs.append(Belief(id=f"b{i}", text=text, origin="taught", source_message_id=ident, history=[change]))
        messages.append(Message(id=ident, role="teacher", text=text))
    return beliefs, messages


def latency(values: list[float]) -> dict:
    ordered = sorted(values)
    return {"median_ms": round(statistics.median(ordered), 2),
            "p95_ms": round(ordered[math.ceil(len(ordered) * .95) - 1], 2),
            "max_ms": round(ordered[-1], 2)}


def run_case(case: str, mode: str, repeat: int, workers: int, writes_per_worker: int, ideas: int) -> dict:
    prefix = f"bench-{repeat}-{case}-{mode}"
    scopes = [(f"{prefix}-bot-{w if case == 'distinct-bots' else 0}",
               w if case == "same-bot-topics" else 0) for w in range(workers)]
    unique_scopes = sorted(set(scopes))
    bots = sorted({bot for bot, _ in unique_scopes})
    with closing(memory.connect()) as db, db:
        db.executemany("INSERT INTO bots(bot_id, profile_id, bot_name, migrated) VALUES (?, ?, ?, 1)",
                       [(bot, bot, "Benchmark") for bot in bots])
    for bot, topic_number in unique_scopes:
        notebook, messages = sample(topic_number, ideas, 0, 0)
        memory._store(bot, f"Write benchmark topic {topic_number}", "other", "standard", notebook, messages)

    barrier = threading.Barrier(workers)
    serial = threading.Lock()

    def work(worker: int) -> list[float]:
        bot, topic_number = scopes[worker]
        times = []
        barrier.wait()
        for turn in range(1, writes_per_worker + 1):
            notebook, messages = sample(topic_number, ideas, worker, turn)
            start = time.perf_counter()
            if mode == "serialized-control":
                with serial:
                    memory._store(bot, f"Write benchmark topic {topic_number}", "other", "standard", notebook, messages)
            else:
                memory._store(bot, f"Write benchmark topic {topic_number}", "other", "standard", notebook, messages)
            times.append((time.perf_counter() - start) * 1000)
        return times

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        measurements = list(pool.map(work, range(workers)))
    elapsed = time.perf_counter() - start
    # Same-topic writes deliberately use last-writer-wins snapshots. Check the
    # final graph size for each scope, without asserting a particular winner.
    with closing(memory.connect()) as db:
        for bot, topic_number in unique_scopes:
            key = memory.topic_key(f"Write benchmark topic {topic_number}", "other", "standard")[0]
            count = db.execute("SELECT COUNT(*) FROM nodes WHERE bot_id=? AND topic_key=?", (bot, key)).fetchone()[0]
            if count != ideas:
                raise RuntimeError(f"Unexpected final node count for {case}: {count} != {ideas}")
    flat = [value for worker in measurements for value in worker]
    return {"case": case, "mode": mode, "repeat": repeat, "writes": len(flat),
            "elapsed_seconds": round(elapsed, 3), "writes_per_second": round(len(flat) / elapsed, 2),
            "latency": latency(flat)}


def run(dsn: str, *, workers: int, writes_per_worker: int, ideas: int, repeats: int, pool_size: int) -> dict:
    import psycopg
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    name = "gotit_write_bench_" + uuid4().hex
    target = make_conninfo(dsn, dbname=name)
    previous_env = {key: os.environ.get(key) for key in ("LEARNER_DATABASE_URL", "LEARNER_DB_POOL_SIZE")}
    previous_curriculum = curriculum.DB_PATH
    results = []
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        print(f"Created disposable database {name}", file=sys.stderr, flush=True)
        try:
            with tempfile.TemporaryDirectory(prefix="gotit-write-bench-") as tmp:
                curriculum.DB_PATH = Path(tmp) / "curriculum.sqlite3"
                os.environ["LEARNER_DATABASE_URL"] = target
                os.environ["LEARNER_DB_POOL_SIZE"] = str(pool_size)
                for repeat in range(repeats):
                    # Alternate case and mode order to reduce systematic warm-cache bias.
                    order = CASES if repeat % 2 == 0 else tuple(reversed(CASES))
                    modes = MODES if repeat % 2 == 0 else tuple(reversed(MODES))
                    for case in order:
                        for mode in modes:
                            results.append(run_case(case, mode, repeat + 1, workers, writes_per_worker, ideas))
        finally:
            storage.close_pools(target)
            curriculum.DB_PATH = previous_curriculum
            for key, value in previous_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            print(f"Dropped disposable database {name}", file=sys.stderr, flush=True)
    return {"workload": {"workers": workers, "writes_per_worker": writes_per_worker, "ideas": ideas,
                         "repeats": repeats, "pool_size": pool_size}, "results": results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for key, default in (("workers", 8), ("writes-per-worker", 20), ("ideas", 6), ("repeats", 2), ("pool-size", 8)):
        parser.add_argument(f"--{key}", type=int, default=default)
    args = parser.parse_args()
    if min(vars(args).values()) < 1 or args.workers < 2 or args.pool_size > 64:
        parser.error("Use positive values, at least two workers and a pool size of at most 64.")
    dsn = os.environ.get("TEST_POSTGRES_DSN")
    if not dsn:
        parser.error("Set TEST_POSTGRES_DSN to a disposable PostgreSQL instance.")
    print(json.dumps(run(dsn, **vars(args)), indent=2))


if __name__ == "__main__":
    main()
