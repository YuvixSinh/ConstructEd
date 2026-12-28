"""Persistent topic memory and a weighted associative graph for each bot."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from . import curriculum
from .models import Belief, Message, Session

DB_PATH = Path(os.getenv("MEMORY_DB", Path(__file__).resolve().parents[1] / ".local" / "memory.sqlite3"))
router = APIRouter()
_lock = threading.RLock()
_STOP = set("a an and are as at be by for from in is it of on or that the this to was with".split())


def connect() -> sqlite3.Connection:
    path = Path(DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS bots (
            bot_id TEXT PRIMARY KEY, profile_id TEXT UNIQUE NOT NULL,
            bot_name TEXT NOT NULL, migrated INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS topics (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, topic TEXT NOT NULL,
            subject TEXT NOT NULL, level TEXT NOT NULL, snapshot TEXT NOT NULL,
            updated_at REAL NOT NULL, PRIMARY KEY(bot_id, topic_key)
        );
        CREATE TABLE IF NOT EXISTS nodes (
            id TEXT PRIMARY KEY, bot_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            belief_id TEXT NOT NULL, text TEXT NOT NULL, status TEXT NOT NULL,
            activation REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS node_topic ON nodes(bot_id, topic_key);
        CREATE TABLE IF NOT EXISTS terms (
            bot_id TEXT NOT NULL, term TEXT NOT NULL, node_id TEXT NOT NULL,
            PRIMARY KEY(bot_id, term, node_id)
        );
        CREATE INDEX IF NOT EXISTS term_node ON terms(node_id);
        CREATE TABLE IF NOT EXISTS edges (
            bot_id TEXT NOT NULL, source TEXT NOT NULL, target TEXT NOT NULL,
            weight REAL NOT NULL, PRIMARY KEY(bot_id, source, target)
        );
    """)
    return db


def topic_key(topic: str, subject: str, level: str) -> tuple[str, str, str, str]:
    match = curriculum.lookup(topic, subject, level)
    if match:
        topic, subject = match["topic"], match["subject"]
    return f"{subject}:{level}:{curriculum.normalize(topic)}", topic, subject, level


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


def _store(bot_id: str, topic: str, subject: str, level: str,
           notebook: list[Belief], messages: list[Message]) -> None:
    key, topic, subject, level = topic_key(topic, subject, level)
    snapshot = json.dumps({"notebook": [b.model_dump() for b in notebook],
                           "messages": [m.model_dump() for m in messages]})
    with _lock, closing(connect()) as db, db:
        db.execute("""
            INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(bot_id, topic_key) DO UPDATE SET
                topic=excluded.topic, snapshot=excluded.snapshot, updated_at=excluded.updated_at
        """, (bot_id, key, topic, subject, level, snapshot, time.time()))
        existing = {r["id"]: r for r in db.execute(
            "SELECT * FROM nodes WHERE bot_id=? AND topic_key=?", (bot_id, key))}
        taught = [b for b in notebook if b.origin == "taught"]
        ids = {_node_id(bot_id, key, b.id) for b in taught}
        for node_id in existing.keys() - ids:
            db.execute("DELETE FROM terms WHERE node_id=?", (node_id,))
            db.execute("DELETE FROM edges WHERE bot_id=? AND (source=? OR target=?)",
                       (bot_id, node_id, node_id))
            db.execute("DELETE FROM nodes WHERE id=?", (node_id,))
        changed = []
        evidence: dict[str, list[str]] = {}
        for b in taught:
            node_id = _node_id(bot_id, key, b.id)
            activation = min(1.0, 0.3 + 0.12 * len(b.history))
            old = existing.get(node_id)
            db.execute("""
                INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET text=excluded.text, status=excluded.status,
                    activation=excluded.activation
            """, (node_id, bot_id, key, b.id, b.text, b.status, activation))
            if not old or old["text"] != b.text or old["status"] != b.status:
                db.execute("DELETE FROM terms WHERE node_id=?", (node_id,))
                db.execute("DELETE FROM edges WHERE bot_id=? AND (source=? OR target=?)",
                           (bot_id, node_id, node_id))
                db.executemany("INSERT OR IGNORE INTO terms VALUES (?, ?, ?)",
                               [(bot_id, term, node_id) for term in _terms(b.text)])
                changed.append((node_id, b))
            for message_id in {h.message_id for h in b.history}:
                evidence.setdefault(message_id, []).append(node_id)

        # Link co-taught ideas and lexical neighbours. The term index keeps candidate
        # lookup local to this bot rather than comparing every pair of stored ideas.
        active = {_node_id(bot_id, key, b.id) for b in taught if b.status != "replaced"}
        for members in evidence.values():
            for first in members:
                for second in members:
                    if first in active and second in active and first < second:
                        _edge(db, bot_id, first, second, 0.65)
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


def remember(s: Session) -> None:
    """Persist a lesson's full topic state after a successful teaching turn."""
    topic = s.exam.curriculum.topic if s.exam and s.exam.curriculum else s.topic
    _store(s.bot_id, topic, s.subject, s.level, s.notebook, s.messages)


def restore(bot_id: str, topic: str, subject: str, level: str) -> dict | None:
    key, _, _, _ = topic_key(topic, subject, level)
    with closing(connect()) as db:
        row = db.execute("SELECT snapshot FROM topics WHERE bot_id=? AND topic_key=?",
                         (bot_id, key)).fetchone()
    if not row:
        return None
    data = json.loads(row["snapshot"])
    return {"notebook": [Belief.model_validate(b) for b in data["notebook"]],
            "messages": [Message.model_validate(m) for m in data["messages"]]}


def _legacy(profile_id: str) -> list[Session]:
    from . import brains

    with closing(brains.connect()) as db:
        rows = db.execute("SELECT snapshot FROM brains WHERE profile_id=? ORDER BY updated_at",
                          (profile_id,)).fetchall()
    return [Session.model_validate_json(r["snapshot"]) for r in rows]


def _import_legacy(bot_id: str, sessions: list[Session]) -> None:
    """Combine earlier per-lesson notebooks without losing source references."""
    groups = {}
    for s in sessions:
        topic = s.exam.curriculum.topic if s.exam and s.exam.curriculum else s.topic
        key, topic, subject, level = topic_key(topic, s.subject, s.level)
        if key not in groups:
            groups[key] = (topic, subject, level, [], [])
        _, _, _, beliefs, messages = groups[key]
        message_ids = {m.id: f"m{len(messages) + i + 1}" for i, m in enumerate(s.messages)}
        belief_ids = {b.id: f"b{len(beliefs) + i + 1}" for i, b in enumerate(s.notebook)}
        for m in s.messages:
            messages.append(m.model_copy(update={"id": message_ids[m.id], "lesson_id": m.lesson_id or s.brain_id}))
        for b in s.notebook:
            copied = b.model_copy(deep=True)
            copied.id = belief_ids[b.id]
            copied.source_message_id = message_ids.get(b.source_message_id, b.source_message_id)
            copied.replaced_by = belief_ids.get(b.replaced_by, b.replaced_by)
            for change in copied.history:
                change.message_id = message_ids.get(change.message_id, change.message_id)
            beliefs.append(copied)
    for topic, subject, level, beliefs, messages in groups.values():
        _store(bot_id, topic, subject, level, beliefs, messages)


def ensure_bot(profile_id: str, bot_name: str = "Pip") -> dict:
    """Create a single stable bot for a profile; session starts never rename it."""
    with _lock:
        with closing(connect()) as db, db:
            row = db.execute("SELECT * FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
            if not row:
                legacy = _legacy(profile_id)
                name = legacy[-1].bot_name if legacy else bot_name
                bot_id = uuid.uuid4().hex
                db.execute("INSERT INTO bots(bot_id, profile_id, bot_name) VALUES (?, ?, ?)",
                           (bot_id, profile_id, name))
                row = db.execute("SELECT * FROM bots WHERE bot_id=?", (bot_id,)).fetchone()
        if not row["migrated"]:
            _import_legacy(row["bot_id"], _legacy(profile_id))
            with closing(connect()) as db, db:
                db.execute("UPDATE bots SET migrated=1 WHERE bot_id=?", (row["bot_id"],))
        return {"bot_id": row["bot_id"], "bot_name": row["bot_name"]}


def graph(bot_id: str) -> dict:
    with closing(connect()) as db:
        nodes = db.execute("""
            SELECT n.id, n.text, n.status, n.activation, t.topic, t.subject, t.level
            FROM nodes n JOIN topics t ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
            WHERE n.bot_id=? ORDER BY n.id
        """, (bot_id,)).fetchall()
        edges = db.execute("SELECT source, target, weight FROM edges WHERE bot_id=? ORDER BY source, target",
                           (bot_id,)).fetchall()
    return {"nodes": [dict(r) for r in nodes], "edges": [dict(r) for r in edges]}


def recall(bot_id: str, topic: str, subject: str, level: str) -> list[dict]:
    """Rank related ideas using topic seeds and two steps of weighted activation."""
    key, _, _, _ = topic_key(topic, subject, level)
    with closing(connect()) as db:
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


class BotName(BaseModel):
    bot_name: str = Field(min_length=1, max_length=24, pattern=r"^[\w '\-]+$")

    @field_validator("bot_name", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


def profile_bot(profile_id: str) -> dict:
    with closing(connect()) as db:
        row = db.execute("SELECT bot_id, bot_name FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
    if not row:
        legacy = _legacy(profile_id)
        if not legacy:
            raise HTTPException(404, "This profile has no bot yet.")
        bot = ensure_bot(profile_id, legacy[-1].bot_name)
    else:
        bot = ensure_bot(profile_id, row["bot_name"])
    with closing(connect()) as db:
        topics = db.execute("""
            SELECT t.topic, t.subject, t.level, t.updated_at, COUNT(n.id) AS node_count
            FROM topics t LEFT JOIN nodes n ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
            WHERE t.bot_id=? GROUP BY t.topic_key ORDER BY t.updated_at DESC
        """, (bot["bot_id"],)).fetchall()
    return {**bot, "topics": [dict(r) for r in topics], "graph": graph(bot["bot_id"])}


@router.get("/api/profiles/{profile_id}/bot")
def get_bot(profile_id: str):
    return profile_bot(profile_id)


@router.post("/api/profiles/{profile_id}/bot")
def set_bot(profile_id: str, body: BotName):
    bot = ensure_bot(profile_id, body.bot_name)
    with _lock, closing(connect()) as db, db:
        db.execute("UPDATE bots SET bot_name=? WHERE bot_id=?", (body.bot_name, bot["bot_id"]))
    # Keep the result-backed leaderboard name in sync with the profile.
    from . import brains
    with closing(brains.connect()) as db, db:
        db.execute("UPDATE leaderboard SET bot_name=? WHERE profile_id=?", (body.bot_name, profile_id))
    return profile_bot(profile_id)
