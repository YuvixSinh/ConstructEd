from tools import benchmark_http


def test_latency_reports_nearest_rank_and_empty_samples():
    assert benchmark_http.latency([])["p95_ms"] is None
    assert benchmark_http.latency(list(range(1, 21))) == {
        "count": 20, "p50_ms": 10.5, "p95_ms": 19, "max_ms": 20}


def test_workload_counts_completed_lessons_and_reads(monkeypatch):
    class FakeClient:
        def __init__(self, urls):
            from collections import defaultdict
            import threading
            self.times, self.errors, self.lock = defaultdict(list), [], threading.Lock()

        def request(self, operation, path, body=None):
            with self.lock:
                self.times[operation].append(1)
            return {"create": {"id": "session", "brain_id": "brain"},
                    "reflect": {"state": "results"}, "notes": {"notes": ["idea"]}}.get(operation, {})

    monkeypatch.setattr(benchmark_http, "Client", FakeClient)
    result = benchmark_http.exercise(["unused"], profiles=3, reads=2, concurrency=2)
    assert result["completed_lessons"] == 3
    assert result["requests"] == 36
    assert result["operations"]["notes"]["count"] == 6
    assert not result["errors"]
