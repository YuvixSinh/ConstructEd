"""Synthetic quality and query-work regression checks for graph recall."""
import sqlite3
from contextlib import closing

from app import memory
from tests.recall_benchmark import evaluate, legacy_recall, memory_recall


def test_bounded_recall_improves_precision_without_losing_fixture_coverage():
    before = evaluate(legacy_recall)
    after = evaluate(memory_recall.recall)
    assert after["precision"] >= 0.9
    assert after["precision"] > before["precision"]
    assert after["coverage"] == before["coverage"] == 1
    assert all(row["returned"] <= 8 for row in after["queries"].values())


def test_common_and_unrelated_archives_do_not_dominate_query_work():
    baseline = evaluate(legacy_recall, common_distractors=4000)
    common = evaluate(memory_recall.recall, common_distractors=4000)
    unrelated = evaluate(memory_recall.recall, distractors=4000)
    assert common["coverage"] == unrelated["coverage"] == 1
    assert common["precision"] >= 0.9
    assert common["vm_steps_approx"] < baseline["vm_steps_approx"] / 10
    assert unrelated["vm_steps_approx"] < 100_000


def test_replaced_history_does_not_hide_active_lexical_matches():
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        memory._initialize(db)
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   ("bot", "old", "Old notes", "other", "standard", "{}", 0))
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   ("bot", "new", "New notes", "other", "standard", "{}", 0))
        rows = [(f"a{i:04}", "bot", "old", f"b{i}", "Obsolete gradient idea", "replaced", 0.3)
                for i in range(200)]
        rows.append(("z-active", "bot", "new", "b1", "Gradient measures steepness", "active", 0.4))
        db.executemany("INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        db.executemany("INSERT INTO terms VALUES (?, ?, ?)", [("bot", "gradient", row[0]) for row in rows])
        results = memory_recall.recall(db, "bot", "Gradient", "unknown")
        assert [r["text"] for r in results] == ["Gradient measures steepness"]
