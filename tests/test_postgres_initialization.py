"""First-start schema creation across independent application processes."""
import multiprocessing
import os

from tests.test_postgres_storage import postgres_url


def initialize_stores(dsn, barrier, results):
    os.environ["LEARNER_DATABASE_URL"] = dsn
    try:
        from app import brains, memory, storage
        barrier.wait(timeout=30)
        memory.connect().close()
        brains.connect().close()
        storage.close_pools()
        results.put(None)
    except Exception as exc:
        results.put(repr(exc))


def test_simultaneous_first_start_initializes_both_stores(postgres_url):
    ctx = multiprocessing.get_context("spawn")
    barrier, results = ctx.Barrier(4), ctx.Queue()
    workers = [ctx.Process(target=initialize_stores, args=(postgres_url, barrier, results)) for _ in range(4)]
    try:
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=60)
        assert all(not worker.is_alive() and worker.exitcode == 0 for worker in workers)
        assert [results.get(timeout=5) for _ in workers] == [None] * len(workers)
    finally:
        for worker in workers:
            if worker.is_alive():
                worker.terminate()
                worker.join(timeout=10)
        results.close()
