"""Associative recall stays local to a bot and its relevant neighbourhood."""
from contextlib import closing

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


def test_lexical_seed_and_replaced_nodes_and_repeat_save():
    bot = memory.ensure_bot("recall-lexical")["bot_id"]
    store(bot, "Unrelated title", "Gradient describes steepness")
    store(bot, "Retired title", "Gradient was an old idea", status="replaced")
    before = memory.recall(bot, "Gradient", "other", "standard")
    assert [r["text"] for r in before] == ["Gradient describes steepness"]
    store(bot, "Unrelated title", "Gradient describes steepness")
    assert memory.recall(bot, "Gradient", "other", "standard") == before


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
