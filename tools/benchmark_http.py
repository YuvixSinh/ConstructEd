"""Exercise quick lessons over local HTTP using an isolated fake model.

Run python -m tools.benchmark_http --profiles 20 --concurrency 8.
Use --postgres --workers 2 with TEST_POSTGRES_DSN pointing to a disposable
PostgreSQL instance to route requests across independent application workers.
The PostgreSQL user must be able to create and drop a temporary database.
No live model requests are made. Results are local workload measurements.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def disposable_postgres(enabled: bool):
    if not enabled:
        yield ""
        return
    import psycopg
    from psycopg import sql
    from psycopg.conninfo import make_conninfo

    dsn = os.environ.get("TEST_POSTGRES_DSN", "")
    if not dsn:
        raise ValueError("Set TEST_POSTGRES_DSN to a disposable PostgreSQL instance.")
    name = "getit_http_bench_" + uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        print(f"Created disposable database {name}", file=sys.stderr, flush=True)
        try:
            yield make_conninfo(dsn, dbname=name)
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            print(f"Dropped disposable database {name}", file=sys.stderr, flush=True)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def servers(folder: Path, dsn: str, workers: int, profiles: int, delay: float):
    env = os.environ.copy()
    env.update({"GETIT_LOAD_PREVIEW": "1", "GETIT_LOAD_MODEL_DELAY": str(delay),
                "LEARNER_DATABASE_URL": dsn, "GEMINI_API_KEY": "",
                "SESSIONS_PER_HOUR": str(max(50, profiles + 5))})
    for name in ("MEMORY_DB", "BRAINS_DB", "CURRICULUM_DB", "SPEND_PATH"):
        env[name] = str(folder / name)
    processes, logs, urls = [], [], []
    try:
        for i in range(workers):
            port = free_port()
            log = (folder / f"worker-{i}.log").open("w+", encoding="utf-8")
            logs.append(log)
            process = subprocess.Popen([sys.executable, "-m", "uvicorn", "tools.load_preview:app",
                                        "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
                                       cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            processes.append(process)
            url = f"http://127.0.0.1:{port}"
            for _ in range(300):
                if process.poll() is not None:
                    break
                try:
                    with urlopen(url + "/api/ready", timeout=2) as response:
                        if response.status == 200:
                            urls.append(url)
                            break
                except (URLError, TimeoutError):
                    time.sleep(.2)
            if len(urls) != i + 1:
                log.flush()
                log.seek(0)
                raise RuntimeError(f"Worker {i} did not become ready. {log.read()[-1500:]}")
        yield urls
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
        for log in logs:
            log.close()


def latency(values: list[float]) -> dict:
    ordered = sorted(values)
    if not ordered:
        return {"count": 0, "p50_ms": None, "p95_ms": None, "max_ms": None}
    return {"count": len(ordered), "p50_ms": round(statistics.median(ordered), 2),
            "p95_ms": round(ordered[math.ceil(.95 * len(ordered)) - 1], 2), "max_ms": round(ordered[-1], 2)}


class Client:
    def __init__(self, urls):
        self.urls, self.counter = urls, itertools.count()
        self.lock = threading.Lock()
        self.times, self.errors = defaultdict(list), []

    def request(self, operation, path, body=None):
        with self.lock:
            base = self.urls[next(self.counter) % len(self.urls)]
        payload = json.dumps(body).encode() if body is not None else None
        req = Request(base + path, data=payload, headers={"Content-Type": "application/json"})
        started = time.perf_counter()
        try:
            with urlopen(req, timeout=60) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            with self.lock:
                self.errors.append({"operation": operation, "error": str(exc)[:250]})
            raise
        finally:
            with self.lock:
                self.times[operation].append((time.perf_counter() - started) * 1000)


def exercise(urls: list[str], profiles: int, reads: int, concurrency: int) -> dict:
    client = Client(urls)
    ids = [str(uuid4()) for _ in range(profiles)]

    def lesson(i):
        profile = ids[i]
        session = client.request("create", "/api/sessions", {"topic": "Fractions", "subject": "maths",
            "level": "standard", "practice_mode": "quick", "profile_id": profile})
        base = "/api/sessions/" + session["id"]
        client.request("begin", base + "/begin", {})
        client.request("teach", base + "/messages", {"text": f"A fraction represents equal parts in example {i}."})
        client.request("quick_check", base + "/quick-check", {})
        result = client.request("reflect", base + "/quick-reflection", {"text": "Fractions use equal parts."})
        if result["state"] != "results":
            raise RuntimeError("Lesson did not reach results.")
        client.request("close", f"/api/brains/{session['brain_id']}/close?" + urlencode({"profile_id": profile}), {})
        return profile

    def read(profile):
        base = f"/api/profiles/{profile}/bot"
        client.request("profile", base)
        notes = client.request("notes", base + "/notes?" + urlencode({"topic": "Fractions", "subject": "maths", "level": "standard"}))
        if not notes["notes"]:
            raise RuntimeError("Saved notes were missing.")
        client.request("reviews", base + "/reviews")

    def observed(work, value):
        try:
            return work(value)
        except (HTTPError, URLError, TimeoutError, ValueError):
            return None  # The request already recorded the failure.
        except (KeyError, RuntimeError) as exc:
            with client.lock:
                client.errors.append({"operation": work.__name__, "error": str(exc)[:250]})
            return None

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        completed = [p for p in pool.map(lambda i: observed(lesson, i), range(profiles)) if p]
        list(pool.map(lambda p: observed(read, p), completed * reads))
    elapsed = time.perf_counter() - start
    count = sum(map(len, client.times.values()))
    return {"requests": count, "completed_lessons": len(completed), "elapsed_seconds": round(elapsed, 3),
            "requests_per_second": round(count / elapsed, 2), "errors": client.errors,
            "operations": {key: latency(values) for key, values in sorted(client.times.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--postgres", action="store_true")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--profiles", type=int, default=12)
    parser.add_argument("--reads", type=int, default=3, help="Read cycles per profile")
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--model-delay", type=float, default=0, help="Artificial model latency in seconds")
    args = parser.parse_args()
    if not (1 <= args.workers <= 4 and 1 <= args.profiles <= 32 and 1 <= args.reads <= 20
            and 1 <= args.concurrency <= 32 and 0 <= args.model_delay <= 5):
        parser.error("Use 1–4 workers, 1–32 profiles, 1–20 reads, 1–32 concurrency and 0–5 seconds delay.")
    if args.workers > 1 and not args.postgres:
        parser.error("Multiple workers require --postgres.")
    with tempfile.TemporaryDirectory(prefix="getit-http-bench-") as tmp, disposable_postgres(args.postgres) as dsn:
        with servers(Path(tmp), dsn, args.workers, args.profiles, args.model_delay) as urls:
            result = exercise(urls, args.profiles, args.reads, args.concurrency)
    print(json.dumps({"workload": vars(args), "result": result}, indent=2))
    if result["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
