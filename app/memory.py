"""Persistent topic memory and a weighted associative graph for each bot."""
from __future__ import annotations

import json
import os
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path

from . import authored_practice, belief_evidence, curriculum, learner_checks, learning_progress, materials, memory_graph, memory_recall, note_annotations, pilot_checkout, pilot_feedback, pilot_offers, review, revision, storage, study_guides, study_plan, topic_links, topic_practice
from . import fraction_diagnostics, generated_outcomes, outcome_checks, pilot_trial
from . import topic_snapshots
from .memory_api import BotName, profile_bot, router, set_bot
from .models import Belief, Change, Message, Session

DB_PATH = Path(os.getenv("MEMORY_DB", Path(__file__).resolve().parents[1] / ".local" / "memory.sqlite3"))
_lock = storage.ReadWriteLock()


def _initialize(db: sqlite3.Connection) -> None:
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
        CREATE INDEX IF NOT EXISTS topic_browse ON topics(bot_id, subject, level, topic_key);
        CREATE TABLE IF NOT EXISTS nodes (
            id TEXT PRIMARY KEY, bot_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            belief_id TEXT NOT NULL, text TEXT NOT NULL, status TEXT NOT NULL,
            activation REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS node_topic ON nodes(bot_id, topic_key);
        CREATE INDEX IF NOT EXISTS node_activation ON nodes(bot_id, activation DESC, id);
        CREATE TABLE IF NOT EXISTS terms (
            bot_id TEXT NOT NULL, term TEXT NOT NULL, node_id TEXT NOT NULL,
            PRIMARY KEY(bot_id, term, node_id)
        );
        CREATE INDEX IF NOT EXISTS term_node ON terms(node_id);
        CREATE TABLE IF NOT EXISTS edges (
            bot_id TEXT NOT NULL, source TEXT NOT NULL, target TEXT NOT NULL,
            weight REAL NOT NULL, PRIMARY KEY(bot_id, source, target)
        );
        CREATE TABLE IF NOT EXISTS revision_notes (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, fingerprint TEXT NOT NULL,
            payload TEXT NOT NULL, updated_at REAL NOT NULL, PRIMARY KEY(bot_id, topic_key)
        );
        CREATE TABLE IF NOT EXISTS revision_drafts (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, sources TEXT NOT NULL,
            payload TEXT NOT NULL, PRIMARY KEY(bot_id, topic_key)
        );
        CREATE TABLE IF NOT EXISTS note_jobs (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, queued_at REAL NOT NULL,
            PRIMARY KEY(bot_id, topic_key)
        );
        CREATE INDEX IF NOT EXISTS note_jobs_age ON note_jobs(queued_at);
    """)
    memory_recall.initialize(db)
    topic_snapshots.initialize(db)
    review.initialize(db)
    materials.initialize(db)
    study_plan.initialize(db)
    learner_checks.initialize(db)
    pilot_feedback.initialize(db)
    pilot_offers.initialize(db)
    pilot_checkout.initialize(db)
    note_annotations.initialize(db)
    topic_links.initialize(db)
    topic_practice.initialize(db)
    learning_progress.initialize(db)
    authored_practice.initialize(db)
    study_guides.initialize(db)
    belief_evidence.initialize(db)
    fraction_diagnostics.initialize(db)
    outcome_checks.initialize(db)
    generated_outcomes.initialize(db)
    pilot_trial.initialize(db)


def connect() -> sqlite3.Connection:
    return storage.connect(DB_PATH, _initialize, "memory")


def topic_key(topic: str, subject: str, level: str) -> tuple[str, str, str, str]:
    match = curriculum.lookup(topic, subject, level)
    if match:
        topic, subject = match["topic"], match["subject"]
    return f"{subject}:{level}:{curriculum.normalize(topic)}", topic, subject, level


def _store(bot_id: str, topic: str, subject: str, level: str,
           notebook: list[Belief], messages: list[Message], annotation: tuple[str, str] | None = None) -> None:
    key, topic, subject, level = topic_key(topic, subject, level)
    # SQLite keeps a single writer. PostgreSQL can save independent bots in
    # parallel while still excluding global reset/check/update operations.
    with (_lock.shared() if os.getenv("LEARNER_DATABASE_URL") else _lock), \
            closing(connect()) as db, storage.bot_write(db, bot_id):
        previous_topic = db.execute("SELECT topic, snapshot FROM topics WHERE bot_id=? AND topic_key=?", (bot_id, key)).fetchone()
        previous = topic_snapshots.read(db, bot_id, key, previous_topic["snapshot"]) if previous_topic else {"notebook": [], "messages": []}
        # Inline annotations are explicit teaching. Preserve them if an older open
        # lesson later saves a notebook that predates the annotation.
        notebook, messages = list(notebook), list(messages)
        if annotation:
            notebook = [Belief.model_validate(b) for b in previous["notebook"]]
            messages = [Message.model_validate(m) for m in previous["messages"]]
        ids = {b.id for b in notebook}
        message_ids = {m.id for m in messages}
        for b in previous["notebook"]:
            if b["id"].startswith("annotation-") and b["id"] not in ids:
                notebook.append(Belief.model_validate(b))
                ids.add(b["id"])
        for m in previous["messages"]:
            if m["id"].startswith("annotation-") and m["id"] not in message_ids:
                messages.append(Message.model_validate(m))
                message_ids.add(m["id"])
        if annotation:
            aid, text = annotation
            if aid in ids:
                existing = next(b for b in notebook if b.id == aid)
                if existing.text != text:
                    raise ValueError("This annotation identifier was already used for different text.")
                return
            change = Change(message_id=aid, op="add", after=text, evidence_type="reason", quote=text)
            notebook.append(Belief(id=aid, text=text, origin="taught", source_message_id=aid, history=[change]))
            messages.append(Message(id=aid, role="teacher", text=text))
        # Preserve an older polished-only record as the baseline during upgrade.
        legacy = db.execute("""SELECT 1 FROM revision_notes n WHERE n.bot_id=? AND n.topic_key=?
            AND NOT EXISTS (SELECT 1 FROM revision_drafts d WHERE d.bot_id=n.bot_id AND d.topic_key=n.topic_key)""",
            (bot_id, key)).fetchone()
        if legacy:
            revision.update_draft(db, bot_id, key, revision.sources({"notebook": notebook, "messages": messages}))
        # The manifest and changed items are committed in the same transaction.
        snapshot = topic_snapshots.write(db, bot_id, key, notebook, messages)
        if isinstance(db, storage.PostgresConnection):
            snapshot = snapshot.encode("utf-8")
        db.execute("""
            INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(bot_id, topic_key) DO UPDATE SET
                topic=excluded.topic, snapshot=excluded.snapshot, updated_at=excluded.updated_at
        """, (bot_id, key, topic, subject, level, snapshot, time.time()))
        if not previous_topic or previous_topic["topic"] != topic:
            memory_recall.index_topic(db, bot_id, key, topic)
        existing = {r["id"]: r for r in db.execute(
            "SELECT * FROM nodes WHERE bot_id=? AND topic_key=?", (bot_id, key))}
        taught = [b for b in notebook if b.origin == "taught"]
        ids = {memory_graph._node_id(bot_id, key, b.id) for b in taught}
        removed_nodes = existing.keys() - ids
        for node_id in removed_nodes:
            db.execute("DELETE FROM terms WHERE node_id=?", (node_id,))
            db.execute("DELETE FROM edges WHERE bot_id=? AND (source=? OR target=?)",
                       (bot_id, node_id, node_id))
            db.execute("DELETE FROM nodes WHERE id=?", (node_id,))
        changed = []
        evidence: dict[str, list[str]] = {}
        for b in taught:
            node_id = memory_graph._node_id(bot_id, key, b.id)
            activation = min(1.0, 0.3 + 0.12 * len(b.history))
            old = existing.get(node_id)
            if not old or old["text"] != b.text or old["status"] != b.status or old["activation"] != activation:
                db.execute("""
                INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET text=excluded.text, status=excluded.status,
                    activation=excluded.activation
                WHERE nodes.text<>excluded.text OR nodes.status<>excluded.status OR nodes.activation<>excluded.activation
                """, (node_id, bot_id, key, b.id, b.text, b.status, activation))
            if not old or old["text"] != b.text or old["status"] != b.status:
                db.execute("DELETE FROM terms WHERE node_id=?", (node_id,))
                db.execute("DELETE FROM edges WHERE bot_id=? AND (source=? OR target=?)",
                           (bot_id, node_id, node_id))
                db.executemany("INSERT OR IGNORE INTO terms VALUES (?, ?, ?)",
                               [(bot_id, term, node_id) for term in memory_graph._terms(b.text)])
                changed.append((node_id, b))
            for message_id in {h.message_id for h in b.history if h.op in ("add", "strengthen", "replace")}:
                evidence.setdefault(message_id, []).append(node_id)

        # Replaying an unchanged notebook should not rebuild historical pairs.
        old_evidence = {
            (h["message_id"], b["id"])
            for b in previous["notebook"] if b.get("origin", "starting") == "taught" and b.get("status") != "replaced"
            for h in b.get("history", []) if h["op"] in ("add", "strengthen", "replace")
        }
        active_ids = {memory_graph._node_id(bot_id, key, b.id): b.id for b in taught if b.status != "replaced"}
        new_evidence = {(message_id, active_ids[node_id]) for message_id, members in evidence.items()
                        for node_id in members if node_id in active_ids}
        if changed or removed_nodes or old_evidence != new_evidence:
            memory_graph.link(db, bot_id, key, taught, changed, evidence)
        review.sync(db, bot_id, key, any(b.status == "active" for b in taught), time.time())
        previous_ideas = revision.snapshot_sources(previous)
        current_ideas = revision.sources({"notebook": notebook, "messages": messages})
        notes_changed = revision.fingerprint(previous_ideas) != revision.fingerprint(current_ideas)
        if notes_changed:
            db.execute("INSERT OR IGNORE INTO note_jobs VALUES (?, ?, ?)", (bot_id, key, time.time()))
    if notes_changed:
        revision.wake_worker()


def remember(s: Session) -> None:
    """Persist a lesson's full topic state after a successful teaching turn."""
    topic = s.exam.curriculum.topic if s.exam and s.exam.curriculum else s.topic
    _store(s.bot_id, topic, s.subject, s.level, s.notebook, s.messages)


def add_annotation(profile_id: str, topic: str, subject: str, level: str, annotation_id: str, text: str) -> None:
    bot = ensure_bot(profile_id)
    _store(bot["bot_id"], topic, subject, level, [], [], annotation=("annotation-" + annotation_id, text))


def restore(bot_id: str, topic: str, subject: str, level: str, *, notebook_only: bool = False) -> dict | None:
    key, _, _, _ = topic_key(topic, subject, level)
    with closing(connect()) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT snapshot FROM topics WHERE bot_id=? AND topic_key=?",
                         (bot_id, key)).fetchone()
        if not row:
            return None
        data = topic_snapshots.read(db, bot_id, key, row["snapshot"], notebook_only=notebook_only)
    return {"notebook": [Belief.model_validate(b) for b in data["notebook"]],
            "messages": [] if notebook_only else [Message.model_validate(m) for m in data["messages"]]}


def _legacy(profile_id: str) -> list[Session]:
    from . import brains

    with closing(brains.connect()) as db:
        db.execute("BEGIN")
        rows = db.execute("SELECT snapshot FROM brains WHERE profile_id=? ORDER BY updated_at",
                          (profile_id,)).fetchall()
        return [brains.decode(db, r["snapshot"]) for r in rows]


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
    # Existing profiles are the common teaching path and need no write lock.
    with closing(connect()) as db:
        current = db.execute("SELECT bot_id, bot_name, migrated FROM bots WHERE profile_id=?",
                             (profile_id,)).fetchone()
    if current and current["migrated"]:
        return {"bot_id": current["bot_id"], "bot_name": current["bot_name"]}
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
        return memory_graph.graph(db, bot_id)


def recall(bot_id: str, topic: str, subject: str, level: str) -> list[dict]:
    key, _, _, _ = topic_key(topic, subject, level)
    with closing(connect()) as db:
        return memory_graph.recall(db, bot_id, topic, key)


