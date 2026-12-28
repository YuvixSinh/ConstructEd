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
        ON CONFLICT(bot_id, source, target) DO UPDATE SET weight=MAX(weight, excluded.weight)
    """, (bot_id, source, target, min(1.0, weight)))


def link(db, bot_id, key, taught, changed, evidence):
    # Link co-taught ideas and lexical neighbours. The term index keeps candidate
    # lookup local to this bot rather than comparing every pair of stored ideas.
    active = {_node_id(bot_id, key, b.id) for b in taught if b.status != "replaced"}
    pairs = Counter()
    for members in evidence.values():
        pairs.update(combinations(sorted(set(members) & active), 2))
    for (first, second), count in pairs.items():
        # Repeated shared evidence reinforces a connection without counting a save twice.
        _edge(db, bot_id, first, second, 1 - 0.35 ** count)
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


def recall(db: sqlite3.Connection, bot_id: str, topic: str, key: str) -> list[dict]:
    """Rank related ideas using topic seeds and two steps of weighted activation."""
    nodes = {r["id"]: dict(r) for r in db.execute("""
        SELECT n.id, n.text, n.topic_key, n.activation, t.topic
        FROM nodes n JOIN topics t ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
        WHERE n.bot_id=? AND n.status='active'
    """, (bot_id,))}
    edges = db.execute("SELECT source, target, weight FROM edges WHERE bot_id=?", (bot_id,)).fetchall()
    query = _terms(topic)
    scores = {}
    for node_id, node in nodes.items():
        words = _terms(node["text"] + " " + node["topic"])
        overlap = len(query & words) / max(1, len(query))
        scores[node_id] = 1.0 if node["topic_key"] == key else 0.45 * overlap
    for _ in range(2):
        next_scores = scores.copy()
        for edge in edges:
            a, b, weight = edge["source"], edge["target"], edge["weight"]
            if a in scores and b in scores:
                next_scores[a] = max(next_scores[a], scores[b] * weight * 0.65)
                next_scores[b] = max(next_scores[b], scores[a] * weight * 0.65)
        scores = next_scores
    ranked = sorted(nodes, key=lambda n: (-scores[n] * nodes[n]["activation"], n))
    return [{"text": nodes[n]["text"], "topic": nodes[n]["topic"],
             "weight": round(scores[n] * nodes[n]["activation"], 3)}
            for n in ranked if scores[n] >= 0.18][:8]


