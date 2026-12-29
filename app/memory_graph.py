"""Weighted associations and activation for stored ideas."""
from __future__ import annotations

import hashlib
import re
import sqlite3
from collections import Counter
from itertools import combinations

_STOP = set("a an and are as at be by for from in is it of on or that the this to was with".split())


def _terms(text: str) -> set[str]:
    return {word for word in re.findall(r"[^\W_]+", text.casefold()) if len(word) > 2 and word not in _STOP}


def _node_id(bot_id: str, key: str, belief_id: str) -> str:
    return hashlib.sha256(f"{bot_id}\0{key}\0{belief_id}".encode()).hexdigest()[:24]


def _edge(db: sqlite3.Connection, bot_id: str, first: str, second: str, weight: float) -> None:
    if first == second:
        return
    source, target = sorted((first, second))
    db.execute("""
        INSERT INTO edges VALUES (?, ?, ?, ?)
        ON CONFLICT(bot_id, source, target) DO UPDATE SET weight=excluded.weight
        WHERE excluded.weight > edges.weight
    """, (bot_id, source, target, min(1.0, weight)))


def link(db, bot_id, key, taught, changed, evidence):
    # Link co-taught ideas and lexical neighbours. The term index keeps candidate
    # lookup local to this bot rather than comparing every pair of stored ideas.
    active = {_node_id(bot_id, key, b.id) for b in taught if b.status != "replaced"}
    pairs = Counter()
    for members in evidence.values():
        pairs.update(combinations(sorted(set(members) & active), 2))
    # Teaching saves include the entire history. Most co-taught pairs already
    # have their final weight, so avoid issuing an upsert for each old pair.
    existing = {}
    if pairs:
        rows = db.execute("""
            SELECT e.source, e.target, e.weight FROM nodes a
            JOIN edges e ON e.bot_id=a.bot_id AND e.source=a.id
            JOIN nodes b ON b.id=e.target AND b.bot_id=a.bot_id AND b.topic_key=a.topic_key
            WHERE a.bot_id=? AND a.topic_key=?
        """, (bot_id, key))
        existing = {(row["source"], row["target"]): row["weight"] for row in rows}
    for (first, second), count in pairs.items():
        # Repeated shared evidence reinforces a connection without counting a save twice.
        weight = 1 - 0.35 ** count
        if weight > existing.get((first, second), 0):
            _edge(db, bot_id, first, second, weight)
    for node_id, belief in changed:
        terms = _terms(belief.text)
        if not terms or belief.status == "replaced":
            continue
        marks = ",".join("?" for _ in terms)
        candidates = db.execute(f"""
            SELECT n.id, n.text FROM terms t JOIN nodes n ON n.id=t.node_id
            WHERE t.bot_id=? AND t.term IN ({marks}) AND n.id<>? AND n.status<>'replaced'
            GROUP BY n.id ORDER BY COUNT(*) DESC LIMIT 80
        """, (bot_id, *terms, node_id)).fetchall()
        for candidate in candidates:
            other = _terms(candidate["text"])
            overlap = len(terms & other) / len(terms | other)
            if overlap >= 0.18:
                _edge(db, bot_id, node_id, candidate["id"], overlap)



def graph(db: sqlite3.Connection, bot_id: str) -> dict:
    nodes = db.execute("""
        SELECT n.id, n.text, n.status, n.activation, t.topic, t.subject, t.level
        FROM nodes n JOIN topics t ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
        WHERE n.bot_id=? ORDER BY n.id
    """, (bot_id,)).fetchall()
    edges = db.execute("SELECT source, target, weight FROM edges WHERE bot_id=? ORDER BY source, target",
                       (bot_id,)).fetchall()
    return {"nodes": [dict(r) for r in nodes], "edges": [dict(r) for r in edges]}


def preview(db: sqlite3.Connection, bot_id: str, limit: int, key: str | None = None) -> dict:
    """Return a bounded graph without loading the rest of a learner's memory."""
    condition = " AND n.topic_key=?" if key is not None else ""
    args = (bot_id, key) if key is not None else (bot_id,)
    total_nodes = db.execute(f"SELECT COUNT(*) FROM nodes n WHERE n.bot_id=?{condition}", args).fetchone()[0]
    if not total_nodes:
        return {"nodes": [], "edges": []}
    if key is None:
        total_edges = db.execute("SELECT COUNT(*) FROM edges WHERE bot_id=?", (bot_id,)).fetchone()[0]
    else:
        total_edges = db.execute("""SELECT COUNT(*) FROM edges e
            JOIN nodes a ON a.id=e.source JOIN nodes b ON b.id=e.target
            WHERE e.bot_id=? AND a.topic_key=? AND b.topic_key=?""", (bot_id, key, key)).fetchone()[0]
    rows = db.execute(f"""SELECT n.id, n.text, n.status, n.activation, t.topic, t.subject, t.level
        FROM nodes n JOIN topics t ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
        WHERE n.bot_id=?{condition} ORDER BY n.activation DESC, n.id LIMIT ?""", (*args, limit)).fetchall()
    ids = [row["id"] for row in rows]
    edges = []
    if ids:
        slots = ",".join("?" for _ in ids)
        edges = db.execute(f"""SELECT source, target, weight FROM edges WHERE bot_id=?
            AND source IN ({slots}) AND target IN ({slots})
            ORDER BY weight DESC, source, target LIMIT ?""", (bot_id, *ids, *ids, min(limit * 4, 2000))).fetchall()
    return {"nodes": [dict(r) for r in rows], "edges": [dict(r) for r in edges],
            "total_nodes": total_nodes, "total_edges": total_edges}


def recall(db: sqlite3.Connection, bot_id: str, topic: str, key: str) -> list[dict]:
    """Rank related ideas using indexed seeds and two weighted hops."""
    from . import memory_recall

    return memory_recall.recall(db, bot_id, topic, key)
