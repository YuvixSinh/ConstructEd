"""Associative recall stays local to a bot and its relevant neighbourhood."""
from contextlib import closing
import sqlite3

from app import memory, memory_graph
from app.models import Belief, Session


def store(bot, topic, text, status="active"):
    session = Session(bot_id=bot, topic=topic, subject="other", level="standard",
                      notebook=[Belief(id="b1", text=text, origin="taught", status=status)])
    memory.remember(session)
    key, _, _, _ = memory.topic_key(topic, "other", "standard")
    return memory_graph._node_id(bot, key, "b1"), key


def test_recall_follows_two_cross_topic_links_and_isolates_bots():
    bot = memory.ensure_bot("recall-owner")["bot_id"]
    other = memory.ensure_bot("recall-other")["bot_id"]
    seed, key = store(bot, "Seedword", "Initial principle")
    first, _ = store(bot, "Bridgeword", "Intermediate reasoning")
    second, _ = store(bot, "Secondword", "Further consequence")
    third, _ = store(bot, "Thirdword", "Distant consequence")
    store(other, "Seedword", "Another learner's idea")
    with closing(memory.connect()) as db, db:
        for a, b in [(seed, first), (first, second), (second, third)]:
            memory_graph._edge(db, bot, a, b, 1.0)
    results = memory.recall(bot, "Seedword", "other", "standard")
    assert {r["text"] for r in results} == {"Initial principle", "Intermediate reasoning", "Further consequence"}
    assert all(r["weight"] > 0 for r in results)
    assert results[0]["text"] == "Initial principle"
    assert {r["text"] for r in memory.recall(other, "Seedword", "other", "standard")} == {"Another learner's idea"}


def test_ranking_uses_strongest_path_without_adding_competing_paths():
    bot = memory.ensure_bot("recall-weighted")["bot_id"]
    seed, _ = store(bot, "Seedword", "Initial principle")
    weak, _ = store(bot, "Weakword", "Axiom alpha")
    strong, _ = store(bot, "Strongword", "Lemma beta")
    target, _ = store(bot, "Targetword", "Outcome gamma")
    with closing(memory.connect()) as db, db:
        for a, b, weight in [(seed, weak, 0.3), (seed, strong, 0.9), (weak, target, 1), (strong, target, 1)]:
            memory_graph._edge(db, bot, a, b, weight)
    results = memory.recall(bot, "Seedword", "other", "standard")
    assert [r["text"] for r in results] == ["Initial principle", "Lemma beta", "Outcome gamma", "Axiom alpha"]
    assert [r["weight"] for r in results] == [0.3, 0.176, 0.114, 0.058]


def test_lexical_seed_and_replaced_nodes_and_repeat_save():
    bot = memory.ensure_bot("recall-lexical")["bot_id"]
    store(bot, "Unrelated title", "Gradient describes steepness")
    store(bot, "Retired title", "Gradient was an old idea", status="replaced")
    before = memory.recall(bot, "Gradient", "other", "standard")
    assert [r["text"] for r in before] == ["Gradient describes steepness"]
    store(bot, "Unrelated title", "Gradient describes steepness")
    assert memory.recall(bot, "Gradient", "other", "standard") == before


def test_partial_topic_name_retrieves_ideas_even_without_text_overlap():
    bot = memory.ensure_bot("recall-topic-name")["bot_id"]
    store(bot, "Quantum motion", "Particles change position")
    assert [r["text"] for r in memory.recall(bot, "Quantum", "other", "standard")] == ["Particles change position"]


def test_legacy_topic_names_are_indexed_on_first_connection():
    # Reproduce the two relevant tables from a database created before topic-name indexing.
    with closing(sqlite3.connect(memory.DB_PATH)) as db, db:
        db.executescript("""
            CREATE TABLE topics (bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, topic TEXT NOT NULL,
              subject TEXT NOT NULL, level TEXT NOT NULL, snapshot TEXT NOT NULL,
              updated_at REAL NOT NULL, PRIMARY KEY(bot_id, topic_key));
            CREATE TABLE nodes (id TEXT PRIMARY KEY, bot_id TEXT NOT NULL, topic_key TEXT NOT NULL,
              belief_id TEXT NOT NULL, text TEXT NOT NULL, status TEXT NOT NULL, activation REAL NOT NULL);
        """)
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   ("legacy-bot", "other:standard:quantum motion", "Quantum motion", "other", "standard", "{}", 0))
        db.execute("INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?)",
                   ("legacy-node", "legacy-bot", "other:standard:quantum motion", "b1", "Particles change position", "active", 0.4))
    assert [r["text"] for r in memory.recall("legacy-bot", "Quantum", "other", "standard")] == ["Particles change position"]
    assert [r["text"] for r in memory.recall("legacy-bot", "Quantum", "other", "standard")] == ["Particles change position"]
    assert [r["text"] for r in memory.recall("legacy-bot", "Particles", "other", "standard")] == ["Particles change position"]


def test_recall_work_does_not_scale_with_unrelated_nodes():
    bot = memory.ensure_bot("recall-scale")["bot_id"]
    _, key = store(bot, "Seedword", "Initial principle")
    with closing(memory.connect()) as db, db:
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (bot, "other:standard:unrelated", "Unrelated", "other", "standard", "{}", 0))
        rows = [(f"unrelated-{i}", bot, "other:standard:unrelated", f"b{i}",
                 f"Unrelated fact number {i}", "active", 0.3) for i in range(4000)]
        db.executemany("INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        db.executemany("INSERT INTO terms VALUES (?, ?, ?)",
                       [(bot, "unrelated", row[0]) for row in rows])
    with closing(memory.connect()) as db:
        ticks = 0
        def count_steps():
            nonlocal ticks
            ticks += 1
            return 0
        db.set_progress_handler(count_steps, 100)
        result = memory_graph.recall(db, bot, "Seedword", key)
        db.set_progress_handler(None, 0)
    assert [r["text"] for r in result] == ["Initial principle"]
    assert ticks < 500, f"Recall used approximately {ticks * 100} SQLite VM instructions"
