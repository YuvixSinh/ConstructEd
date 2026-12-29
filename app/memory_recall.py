"""Indexed seed lookup and bounded, synchronous activation of nearby ideas."""
from __future__ import annotations

import sqlite3
from collections import Counter

from .memory_graph import _terms
from . import storage


def initialize(db: sqlite3.Connection) -> None:
    """Index topic words and reverse edges, backfilling existing topics once."""
    db.execute("CREATE INDEX IF NOT EXISTS edge_target ON edges(bot_id, target, source)")
    db.execute("""CREATE INDEX IF NOT EXISTS node_topic_activation
                  ON nodes(bot_id, topic_key, status, activation DESC, id)""")
    exists = storage.table_exists(db, "topic_terms")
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
    values = sorted(values) if isinstance(values, (set, frozenset)) else list(values)
    for start in range(0, len(values), 400):
        yield values[start:start + 400]


def _slots(values) -> str:
    return ",".join("?" for _ in values)


def _seeds(db, bot_id: str, key: str, query: set[str]) -> set[str]:
    ids = {row["id"] for row in db.execute(
        """SELECT id FROM nodes WHERE bot_id=? AND topic_key=? AND status='active'
            ORDER BY activation DESC, id LIMIT 100""", (bot_id, key))}
    # Bound index postings even for common words. Prefer narrower terms when
    # available, then rank the sampled matches by how many query terms agree.
    terms = sorted(query)[:24]
    postings, title_postings = [[] for _ in terms], [[] for _ in terms]
    if terms:
        args = [value for term in terms for value in (bot_id, term)]
        # Batch the bounded posting lists into two round trips on PostgreSQL.
        node_selects = [f"""SELECT {i} AS term_index, node_id FROM (
            SELECT t.node_id FROM terms t CROSS JOIN nodes n ON n.id=t.node_id
            WHERE t.bot_id=? AND t.term=? AND n.status='active'
            ORDER BY t.node_id LIMIT 121) AS posting""" for i in range(len(terms))]
        title_selects = [f"""SELECT {i} AS term_index, topic_key FROM (
            SELECT topic_key FROM topic_terms WHERE bot_id=? AND term=?
            ORDER BY topic_key LIMIT 17) AS posting""" for i in range(len(terms))]
        for row in db.execute(" UNION ALL ".join(node_selects), args):
            postings[row["term_index"]].append(row["node_id"])
        for row in db.execute(" UNION ALL ".join(title_selects), args):
            title_postings[row["term_index"]].append(row["topic_key"])

    def candidates(groups, cap):
        groups = [group for group in groups if group]
        narrow = [group for group in groups if len(group) <= cap]
        selected = narrow or groups
        counts = Counter(value for group in selected for value in group[:cap])
        return [value for value, _ in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:cap]]

    ids.update(candidates(postings, 120))
    topic_keys = candidates(title_postings, 16)
    if topic_keys:
        # Each topic contributes at most eight ideas, enough for the final
        # eight-result limit. The index supports each bounded lookup.
        selects = ["SELECT id FROM (SELECT id FROM nodes WHERE bot_id=? AND topic_key=? "
                   "AND status='active' ORDER BY activation DESC, id LIMIT 8) AS topic_candidates" for _ in topic_keys]
        args = [value for topic_key in topic_keys for value in (bot_id, topic_key)]
        ids.update(row["id"] for row in db.execute(" UNION ALL ".join(selects), args))
    return ids


def _nodes(db, bot_id: str, ids: set[str]) -> dict:
    nodes = {}
    for batch in _batches(ids):
        values = ",".join("(?)" for _ in batch)
        rows = db.execute(f"""
            WITH requested(id) AS (VALUES {values})
            SELECT n.id, n.text, n.topic_key, n.activation, t.topic
            FROM requested r CROSS JOIN nodes n ON n.id=r.id
            JOIN topics t ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
            WHERE n.bot_id=? AND n.status='active'
        """, (*batch, bot_id))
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
    # Estimate term specificity from the bounded candidate topic names. A word
    # shared by several topics (e.g. "cell") carries less weight than a
    # distinctive word (e.g. "respiration"). No corpus-wide count is needed.
    titles = {node["topic_key"]: _terms(node["topic"]) for node in nodes.values()}
    frequency = Counter(term for title in titles.values() for term in title if term in query)
    weights = {term: 1 / max(1, frequency[term]) ** 2 for term in sorted(query)}
    total = sum(weights.values()) or 1
    scores = {}
    for node_id, node in nodes.items():
        title_terms = _terms(node["topic"])
        overlap = sum(weights[term] for term in sorted(query & (_terms(node["text"]) | title_terms))) / total
        if node["topic_key"] == key:
            score = 1.0
        else:
            score = 0.45 * overlap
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
