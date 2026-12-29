"""Replaying a notebook should not rewrite unchanged association edges."""
from contextlib import closing

from app import memory, memory_graph
from tests.test_memory_graph import lesson


def test_replayed_evidence_only_writes_new_or_stronger_edges():
    bot_id = memory.ensure_bot("edge-replay")["bot_id"]
    session = lesson(bot_id, "edge-replay", ["First idea", "Second idea", "Third idea"])
    memory.remember(session)
    key, _, _, _ = memory.topic_key(session.topic, session.subject, session.level)
    ids = [memory_graph._node_id(bot_id, key, b.id) for b in session.notebook]
    evidence = {"m1": ids}
    with closing(memory.connect()) as db, db:
        before = db.total_changes
        memory_graph.link(db, bot_id, key, session.notebook, [], evidence)
        assert db.total_changes == before
        evidence["m2"] = ids[:2]
        memory_graph.link(db, bot_id, key, session.notebook, [], evidence)
        assert db.total_changes == before + 1
        memory_graph.link(db, bot_id, key, session.notebook, [], evidence)
        assert db.total_changes == before + 1


def test_replaced_edge_is_rebuilt_for_changed_node():
    bot_id = memory.ensure_bot("edge-rebuild")["bot_id"]
    session = lesson(bot_id, "edge-rebuild", ["First idea", "Second idea"])
    memory.remember(session)
    key, _, _, _ = memory.topic_key(session.topic, session.subject, session.level)
    ids = [memory_graph._node_id(bot_id, key, b.id) for b in session.notebook]
    with closing(memory.connect()) as db, db:
        db.execute("DELETE FROM edges WHERE bot_id=?", (bot_id,))
        memory_graph.link(db, bot_id, key, session.notebook, [(ids[0], session.notebook[0])], {"m1": ids})
        assert db.execute("SELECT COUNT(*) FROM edges WHERE bot_id=?", (bot_id,)).fetchone()[0] == 1


def test_replay_keeps_unchanged_node_and_topic_indexes():
    bot_id = memory.ensure_bot("node-replay")["bot_id"]
    session = lesson(bot_id, "node-replay", ["First idea", "Second idea"])
    memory.remember(session)
    with closing(memory.connect()) as db, db:
        db.executescript("""
            CREATE TABLE write_counts (kind TEXT);
            CREATE TRIGGER node_update AFTER UPDATE ON nodes
                BEGIN INSERT INTO write_counts VALUES ('node'); END;
            CREATE TRIGGER topic_term_delete AFTER DELETE ON topic_terms
                BEGIN INSERT INTO write_counts VALUES ('term'); END;
        """)
    memory.remember(session)
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM write_counts").fetchone()[0] == 0
