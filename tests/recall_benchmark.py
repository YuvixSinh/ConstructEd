"""Deterministic graph-recall fixture. Run with python -m tests.recall_benchmark."""
from __future__ import annotations

import sqlite3
from contextlib import closing

from app import memory, memory_graph, memory_recall
from app.models import Belief

TOPICS = {
    "Photosynthesis": [
        "Plants use light energy to convert carbon dioxide and water into glucose.",
        "Chlorophyll in chloroplasts absorbs light for photosynthesis.",
        "Photosynthesis releases oxygen as a product.",
        "Glucose made by plants can be stored as starch.",
    ],
    "Cell respiration": [
        "Aerobic respiration uses glucose and oxygen to release energy.",
        "Cell respiration produces carbon dioxide and water during aerobic respiration.",
        "Mitochondria are the main site of aerobic respiration.",
    ],
    "Chloroplasts": [
        "Chloroplasts contain chlorophyll that absorbs light.",
        "Chloroplasts are organelles where photosynthesis takes place.",
    ],
    "Plant cells": [
        "Plant cells have a cellulose cell wall and a large central vacuole.",
        "Plant cells contain chloroplasts for photosynthesis.",
    ],
    "Cell membranes": [
        "Cell membranes control which substances enter and leave cells.",
        "The cell membrane is a selectively permeable boundary.",
    ],
    "Fractions": [
        "A denominator gives the number of equal parts in a whole.",
        "To add fractions, rewrite them with a common denominator.",
    ],
    "Poetry metre": [
        "Poetic metre describes a pattern of stressed and unstressed syllables.",
        "An iamb contains an unstressed syllable followed by a stressed syllable.",
    ],
    "Roman roads": [
        "Roman roads were built in layers to withstand traffic and rain.",
        "Straight roads helped Roman armies move between settlements.",
    ],
}

# Labels identify relevant taught ideas by topic and ordinal, including related
# topics where they answer the query directly.
QUERIES = {
    "Photosynthesis": [("Photosynthesis", i) for i in range(1, 5)] +
                      [("Chloroplasts", 1), ("Chloroplasts", 2), ("Plant cells", 2)],
    "Cell respiration": [("Cell respiration", i) for i in range(1, 4)],
    "Chloroplasts": [("Chloroplasts", 1), ("Chloroplasts", 2), ("Photosynthesis", 2), ("Plant cells", 2)],
    "Cell membranes": [("Cell membranes", 1), ("Cell membranes", 2)],
    "Fractions": [("Fractions", 1), ("Fractions", 2)],
    "Poetry metre": [("Poetry metre", 1), ("Poetry metre", 2)],
    "Roman roads": [("Roman roads", 1), ("Roman roads", 2)],
    "Plant photosynthesis": [("Photosynthesis", i) for i in range(1, 5)] +
                            [("Chloroplasts", 2), ("Plant cells", 2)],
    "Cell boundary": [("Cell membranes", 1), ("Cell membranes", 2)],
}


def key(topic):
    return "other:standard:" + topic.casefold()


def legacy_recall(db, bot_id, topic, topic_key):
    """Previous retrieval queries and linear overlap, for comparison only."""
    query = memory_graph._terms(topic)
    ids = {row["id"] for row in db.execute(
        """SELECT id FROM nodes WHERE bot_id=? AND topic_key=? AND status='active'
           ORDER BY activation DESC, id LIMIT 100""", (bot_id, topic_key))}
    for terms in memory_recall._batches(query):
        slots = memory_recall._slots(terms)
        ids.update(row["node_id"] for row in db.execute(f"""SELECT t.node_id FROM terms t
            CROSS JOIN nodes n ON n.id=t.node_id WHERE t.bot_id=? AND t.term IN ({slots})
            AND n.status='active' GROUP BY t.node_id
            ORDER BY COUNT(*) DESC, MAX(n.activation) DESC, t.node_id LIMIT 120""", (bot_id, *terms)))
        ids.update(row["id"] for row in db.execute(f"""SELECT n.id FROM topic_terms t
            CROSS JOIN nodes n ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
            WHERE t.bot_id=? AND t.term IN ({slots}) AND n.status='active' GROUP BY n.id
            ORDER BY COUNT(*) DESC, n.activation DESC, n.id LIMIT 120""", (bot_id, *terms)))

    def load(wanted):
        found = {}
        for batch in memory_recall._batches(wanted):
            rows = db.execute(f"""SELECT n.id, n.text, n.topic_key, n.activation, t.topic
                FROM nodes n JOIN topics t ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
                WHERE n.bot_id=? AND n.status='active' AND n.id IN ({memory_recall._slots(batch)})""",
                (bot_id, *batch))
            found.update((r["id"], dict(r)) for r in rows)
        return found

    nodes = load(ids)
    scores = {}
    for ident, node in nodes.items():
        overlap = len(query & memory_graph._terms(node["text"] + " " + node["topic"])) / max(1, len(query))
        score = 1.0 if node["topic_key"] == topic_key else 0.45 * overlap
        if score:
            scores[ident] = score
    for _ in range(2):
        if not scores:
            break
        edges = memory_recall._adjacent(db, bot_id, set(scores))
        nodes.update(load({n for edge in edges for n in edge} - nodes.keys()))
        updated = scores.copy()
        for (a, b), weight in edges.items():
            if a in nodes and b in nodes:
                updated[a] = max(updated.get(a, 0), scores.get(b, 0) * weight * 0.65)
                updated[b] = max(updated.get(b, 0), scores.get(a, 0) * weight * 0.65)
        scores = {ident: score for ident, score in updated.items() if score > 0}
    ranked = sorted(scores, key=lambda n: (-scores[n] * nodes[n]["activation"], n))
    return [{"text": nodes[n]["text"], "topic": nodes[n]["topic"],
             "weight": round(scores[n] * nodes[n]["activation"], 3)} for n in ranked if scores[n] >= 0.18][:8]


def populate(db, distractors=0, common_distractors=0):
    memory._initialize(db)
    for topic, texts in TOPICS.items():
        topic_key = key(topic)
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   ("learner", topic_key, topic, "other", "standard", "{}", 0))
        memory_recall.index_topic(db, "learner", topic_key, topic)
        beliefs = [Belief(id=f"b{i}", text=text, origin="taught") for i, text in enumerate(texts, 1)]
        changed = []
        for belief in beliefs:
            ident = memory_graph._node_id("learner", topic_key, belief.id)
            db.execute("INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (ident, "learner", topic_key, belief.id, belief.text, "active", 0.42))
            db.executemany("INSERT INTO terms VALUES (?, ?, ?)",
                           [("learner", word, ident) for word in memory_graph._terms(belief.text)])
            changed.append((ident, belief))
        # Each pair was explained together in one teaching turn.
        evidence = {f"m{i // 2}": [ident for ident, _ in changed[i:i + 2]]
                    for i in range(0, len(changed), 2)}
        memory_graph.link(db, "learner", topic_key, beliefs, changed, evidence)
    if distractors:
        topic_key = key("Unrelated archive")
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   ("learner", topic_key, "Unrelated archive", "other", "standard", "{}", 0))
        memory_recall.index_topic(db, "learner", topic_key, "Unrelated archive")
        rows = [(f"archive-{i}", "learner", topic_key, f"b{i}", f"Archive specimen number {i}.", "active", 0.3)
                for i in range(distractors)]
        db.executemany("INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        db.executemany("INSERT INTO terms VALUES (?, ?, ?)",
                       [("learner", "archive", row[0]) for row in rows])
    if common_distractors:
        topic_key = key("Cell archive")
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   ("learner", topic_key, "Cell archive", "other", "standard", "{}", 0))
        memory_recall.index_topic(db, "learner", topic_key, "Cell archive")
        rows = [(f"common-{i:06}", "learner", topic_key, f"b{i}", f"Cell archive specimen {i}.", "active", 0.3)
                for i in range(common_distractors)]
        db.executemany("INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        db.executemany("INSERT INTO terms VALUES (?, ?, ?)",
                       [("learner", "cell", row[0]) for row in rows])
    db.commit()


def evaluate(recall=memory_recall.recall, distractors=0, common_distractors=0):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        populate(db, distractors, common_distractors)
        per_query = {}
        for topic, labels in QUERIES.items():
            relevant = {TOPICS[t][i - 1] for t, i in labels}
            ticks = 0

            def progress():
                nonlocal ticks
                ticks += 1
                return 0

            db.set_progress_handler(progress, 100)
            results = recall(db, "learner", topic, key(topic))
            db.set_progress_handler(None, 0)
            hits = [r["text"] in relevant for r in results]
            per_query[topic] = {"precision": sum(hits) / len(hits) if hits else 0,
                                "coverage": len({r["text"] for r in results} & relevant) / len(relevant),
                                "returned": len(hits), "vm_steps_approx": ticks * 100,
                                "results": [r["text"] for r in results]}
        return {"precision": sum(r["precision"] for r in per_query.values()) / len(per_query),
                "coverage": sum(r["coverage"] for r in per_query.values()) / len(per_query),
                "vm_steps_approx": sum(r["vm_steps_approx"] for r in per_query.values()),
                "queries": per_query}


if __name__ == "__main__":
    for size in (0, 4000):
        for label, recall in (("before", legacy_recall), ("after", memory_recall.recall)):
            result = evaluate(recall, distractors=size)
            print(f"distractors={size} {label} precision={result['precision']:.3f} "
                  f"coverage={result['coverage']:.3f} vm_steps~{result['vm_steps_approx']}")
