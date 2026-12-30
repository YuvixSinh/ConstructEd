"""Incremental topic snapshots with compatibility for older inline records."""
from __future__ import annotations

import hashlib
import json

from . import storage

FORMAT = "topic-parts-v1"
MANIFEST = json.dumps({"_topic_format": FORMAT}, separators=(",", ":"))


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS topic_snapshot_parts (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, kind TEXT NOT NULL,
            position INTEGER NOT NULL, digest TEXT NOT NULL, payload BLOB NOT NULL,
            PRIMARY KEY(bot_id, topic_key, kind, position)
        );
    """)


def read(db, bot_id: str, key: str, snapshot, *, notebook_only: bool = False) -> dict:
    """Read both legacy inline snapshots and the current per-item representation."""
    data = json.loads(storage.unpack_json(snapshot))
    if data.get("_topic_format") != FORMAT:
        return data
    result = {"notebook": [], "messages": []}
    condition = " AND kind='notebook'" if notebook_only else ""
    rows = db.execute(f"""SELECT kind, payload FROM topic_snapshot_parts
        WHERE bot_id=? AND topic_key=?{condition} ORDER BY kind, position""", (bot_id, key))
    for row in rows:
        result[row["kind"]].append(json.loads(storage.unpack_json(row["payload"])))
    return result


def write(db, bot_id: str, key: str, notebook, messages) -> str:
    """Update changed items only. The caller commits parts and the manifest together."""
    old = {(r["kind"], r["position"]): r["digest"] for r in db.execute(
        "SELECT kind, position, digest FROM topic_snapshot_parts WHERE bot_id=? AND topic_key=?", (bot_id, key))}
    current = set()
    updates = []
    for kind, items in (("notebook", notebook), ("messages", messages)):
        for position, item in enumerate(items):
            payload = item.model_dump_json(exclude={"drawing_png"} if kind == "messages" else set())
            digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            location = (kind, position)
            current.add(location)
            if old.get(location) != digest:
                updates.append((bot_id, key, kind, position, digest, storage.pack_json(payload)))
    if updates:
        db.executemany("""INSERT INTO topic_snapshot_parts VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(bot_id, topic_key, kind, position) DO UPDATE SET
                digest=excluded.digest, payload=excluded.payload""", updates)
    removed = old.keys() - current
    if removed:
        db.executemany("""DELETE FROM topic_snapshot_parts
            WHERE bot_id=? AND topic_key=? AND kind=? AND position=?""",
                       ((bot_id, key, kind, position) for kind, position in removed))
    return MANIFEST
