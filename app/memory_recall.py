"""Indexed seed lookup and bounded, synchronous activation of nearby ideas."""
from __future__ import annotations

import sqlite3

from .memory_graph import _terms


def initialize(db: sqlite3.Connection) -> None:
    """Index topic words and reverse edges, backfilling existing topics once."""
    db.execute("CREATE INDEX IF NOT EXISTS edge_target ON edges(bot_id, target, source)")
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='topic_terms'").fetchone()
    if exists:
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""
            CREATE TABLE IF NOT EXISTS topic_terms (
                bot_id TEXT NOT NULL, term TEXT NOT NULL, topic_key TEXT NOT NULL,
                PRIMARY KEY(bot_id, term, topic_key)
            )
        """)
        db.execute("CREATE INDEX IF NOT EXISTS topic_terms_key ON topic_terms(bot_id, topic_key)")
        for row in db.execute("SELECT bot_id, topic_key, topic FROM topics").fetchall():
            index_topic(db, row["bot_id"], row["topic_key"], row["topic"])
        # Older stores may have nodes without a term index. Preserve lexical recall on upgrade.
        for row in db.execute("SELECT bot_id, id, text FROM nodes"):
            db.executemany("INSERT OR IGNORE INTO terms VALUES (?, ?, ?)",
                           [(row["bot_id"], term, row["id"]) for term in _terms(row["text"])])


def index_topic(db: sqlite3.Connection, bot_id: str, key: str, topic: str) -> None:
    db.execute("DELETE FROM topic_terms WHERE bot_id=? AND topic_key=?", (bot_id, key))
    db.executemany("INSERT OR IGNORE INTO topic_terms VALUES (?, ?, ?)",
                   [(bot_id, term, key) for term in _terms(topic)])


def _batches(values):
    values = list(values)
    for start in range(0, len(values), 400):
        yield values[start:start + 400]


def _slots(values) -> str:
    return ",".join("?" for _ in values)


def _seeds(db, bot_id: str, key: str, query: set[str]) -> set[str]:
    ids = {row["id"] for row in db.execute(
        """SELECT id FROM nodes WHERE bot_id=? AND topic_key=? AND status='active'
            ORDER BY activation DESC, id LIMIT 100""", (bot_id, key))}
    for terms in _batches(query):
        ids.update(row["node_id"] for row in db.execute(
            f"""SELECT t.node_id FROM terms t CROSS JOIN nodes n ON n.id=t.node_id
                WHERE t.bot_id=? AND t.term IN ({_slots(terms)}) AND n.status='active'
                GROUP BY t.node_id ORDER BY COUNT(*) DESC, MAX(n.activation) DESC, t.node_id LIMIT 120""",
            (bot_id, *terms)))
        ids.update(row["id"] for row in db.execute(
            f"""SELECT n.id FROM topic_terms t CROSS JOIN nodes n ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
                WHERE t.bot_id=? AND t.term IN ({_slots(terms)}) AND n.status='active'
                GROUP BY n.id ORDER BY COUNT(*) DESC, n.activation DESC, n.id LIMIT 120""", (bot_id, *terms)))
    return ids


def _nodes(db, bot_id: str, ids: set[str]) -> dict:
    nodes = {}
    for batch in _batches(ids):
        rows = db.execute(f"""
            SELECT n.id, n.text, n.topic_key, n.activation, t.topic
            FROM nodes n JOIN topics t ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
            WHERE n.bot_id=? AND n.status='active' AND n.id IN ({_slots(batch)})
        """, (bot_id, *batch))
        nodes.update((row["id"], dict(row)) for row in rows)
    return nodes


def _adjacent(db, bot_id: str, ids: set[str]) -> dict:
    edges = {}
    for batch in _batches(ids):
        for endpoint in ("source", "target"):
            rows = db.execute(f"""
                SELECT source, target, weight FROM edges
                WHERE bot_id=? AND {endpoint} IN ({_slots(batch)})
                ORDER BY weight DESC, source, target LIMIT 300
            """, (bot_id, *batch))
            edges.update(((row["source"], row["target"]), row["weight"]) for row in rows)
    return edges


def recall(db: sqlite3.Connection, bot_id: str, topic: str, key: str) -> list[dict]:
    query = _terms(topic)
    nodes = _nodes(db, bot_id, _seeds(db, bot_id, key, query))
    scores = {}
    for node_id, node in nodes.items():
        overlap = len(query & _terms(node["text"] + " " + node["topic"])) / max(1, len(query))
        score = 1.0 if node["topic_key"] == key else 0.45 * overlap
        if score:
            scores[node_id] = score
    for _ in range(2):
        if not scores:
            break
        edges = _adjacent(db, bot_id, set(scores))
        endpoints = {n for edge in edges for n in edge}
        nodes.update(_nodes(db, bot_id, endpoints - nodes.keys()))
        updated = scores.copy()
        for (a, b), weight in edges.items():
            if a in nodes and b in nodes:
                updated[a] = max(updated.get(a, 0), scores.get(b, 0) * weight * 0.65)
                updated[b] = max(updated.get(b, 0), scores.get(a, 0) * weight * 0.65)
        scores = {node_id: score for node_id, score in updated.items() if score > 0}
    ranked = sorted(scores, key=lambda n: (-scores[n] * nodes[n]["activation"], n))
    return [{"text": nodes[n]["text"], "topic": nodes[n]["topic"],
             "weight": round(scores[n] * nodes[n]["activation"], 3)}
            for n in ranked if scores[n] >= 0.18][:8]
