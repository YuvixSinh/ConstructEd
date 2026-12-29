"""Topic-scoped learner-provided references and indexed local excerpts."""
from __future__ import annotations

import math
import re
import time
import uuid
from contextlib import closing

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from .models import Level, Subject

router = APIRouter()
STOP = set("a an and are as at be by for from in is it of on or that the this to was with".split())


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS study_materials (
            id TEXT PRIMARY KEY, bot_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            title TEXT NOT NULL, body TEXT NOT NULL, version INTEGER NOT NULL,
            created_at REAL NOT NULL, updated_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS material_topic ON study_materials(bot_id, topic_key, updated_at DESC, id DESC);
        CREATE TABLE IF NOT EXISTS material_chunks (
            material_id TEXT NOT NULL, ordinal INTEGER NOT NULL, body TEXT NOT NULL,
            PRIMARY KEY(material_id, ordinal)
        );
        CREATE TABLE IF NOT EXISTS material_terms (
            bot_id TEXT NOT NULL, topic_key TEXT NOT NULL, term TEXT NOT NULL,
            material_id TEXT NOT NULL, ordinal INTEGER NOT NULL,
            PRIMARY KEY(bot_id, topic_key, term, material_id, ordinal)
        );
        CREATE INDEX IF NOT EXISTS material_term_document ON material_terms(material_id);
    """)


def words(text: str) -> list[str]:
    return list(dict.fromkeys(w for w in re.findall(r"[^\W_]+", text.casefold())
                              if len(w) > 2 and w not in STOP))


def chunks(text: str, size: int = 900) -> list[str]:
    """Split at whitespace when possible, keeping even very long words bounded."""
    out = []
    remaining = text.strip()
    while remaining:
        end = len(remaining)
        if end > size:
            end = max(remaining.rfind("\n", size // 2, size), remaining.rfind(" ", size // 2, size))
            if end < 0:
                end = size
        out.append(remaining[:end].strip())
        remaining = remaining[end:].lstrip()
    return out


class Material(BaseModel):
    topic: str = Field(min_length=3, max_length=80)
    subject: Subject
    level: Level
    title: str = Field(min_length=1, max_length=100)
    text: str = Field(min_length=1, max_length=40000)
    version: int | None = Field(None, ge=1)

    @field_validator("topic", "title", "text", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


def _scope(db, profile_id, topic, subject, level):
    from . import memory
    from .memory_api import _bot_id

    return _bot_id(db, profile_id), memory.topic_key(topic, subject, level)[0]


def _clear_index(db, material_id):
    db.execute("DELETE FROM material_terms WHERE material_id=?", (material_id,))
    db.execute("DELETE FROM material_chunks WHERE material_id=?", (material_id,))


def _write_index(db, bot_id, key, material_id, text):
    for ordinal, chunk in enumerate(chunks(text)):
        db.execute("INSERT INTO material_chunks VALUES (?, ?, ?)", (material_id, ordinal, chunk))
        db.executemany("INSERT INTO material_terms VALUES (?, ?, ?, ?, ?)",
                       ((bot_id, key, word, material_id, ordinal) for word in words(chunk)))


@router.get("/api/profiles/{profile_id}/bot/materials")
def list_materials(profile_id: str, topic: str = Query(min_length=3, max_length=80),
                   subject: Subject = ..., level: Level = ..., limit: int = Query(20, ge=1, le=50),
                   cursor: str = Query("", max_length=100)):
    from . import memory

    condition, extra = "", ()
    if cursor:
        try:
            stamp, ident = cursor.split(":", 1)
            stamp = float(stamp)
            if not math.isfinite(stamp) or not ident:
                raise ValueError
        except ValueError:
            raise HTTPException(400, "Invalid material cursor.") from None
        condition, extra = " AND (updated_at, id) < (?, ?)", (stamp, ident)
    with closing(memory.connect()) as db:
        bot, key = _scope(db, profile_id, topic, subject, level)
        rows = db.execute(f"""SELECT id, title, version, updated_at FROM study_materials
            WHERE bot_id=? AND topic_key=?{condition} ORDER BY updated_at DESC, id DESC LIMIT ?""",
            (bot, key, *extra, limit + 1)).fetchall()
    cursor = f'{rows[limit - 1]["updated_at"]!r}:{rows[limit - 1]["id"]}' if len(rows) > limit else None
    return {"materials": [dict(r) for r in rows[:limit]], "next": cursor}


@router.get("/api/profiles/{profile_id}/bot/materials/excerpts")
def excerpts(profile_id: str, topic: str = Query(min_length=3, max_length=80),
             subject: Subject = ..., level: Level = ..., query: str = Query("", max_length=2000)):
    """Return at most four source excerpts using local, topic-scoped term lookup."""
    from . import memory

    terms = words(query or topic)[:20]
    with closing(memory.connect()) as db:
        bot, key = _scope(db, profile_id, topic, subject, level)
        rows = []
        if terms:
            slots = ",".join("?" for _ in terms)
            rows = db.execute(f"""SELECT t.material_id, t.ordinal, COUNT(*) AS matches
                FROM material_terms t WHERE t.bot_id=? AND t.topic_key=? AND t.term IN ({slots})
                GROUP BY t.material_id, t.ordinal ORDER BY matches DESC, t.material_id, t.ordinal LIMIT 4""",
                (bot, key, *terms)).fetchall()
        if not rows:
            rows = db.execute("""SELECT c.material_id, c.ordinal FROM study_materials m
                JOIN material_chunks c ON c.material_id=m.id WHERE m.bot_id=? AND m.topic_key=?
                ORDER BY m.updated_at DESC, m.id, c.ordinal LIMIT 2""", (bot, key)).fetchall()
        result = []
        for row in rows:
            part = db.execute("""SELECT m.id, m.title, c.ordinal, c.body FROM material_chunks c
                JOIN study_materials m ON m.id=c.material_id WHERE m.id=? AND c.ordinal=?""",
                (row["material_id"], row["ordinal"])).fetchone()
            if part:
                result.append(dict(part))
    return {"excerpts": result}


@router.post("/api/profiles/{profile_id}/bot/materials", status_code=201)
def create(profile_id: str, body: Material):
    from . import memory

    ident, now = uuid.uuid4().hex, time.time()
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        bot, key = _scope(db, profile_id, body.topic, body.subject, body.level)
        db.execute("INSERT INTO study_materials VALUES (?, ?, ?, ?, ?, 1, ?, ?)",
                   (ident, bot, key, body.title, body.text, now, now))
        _write_index(db, bot, key, ident, body.text)
    return {"id": ident, "title": body.title, "version": 1}


def _owned(db, profile_id, ident):
    from .memory_api import _bot_id

    bot = _bot_id(db, profile_id)
    row = db.execute("SELECT * FROM study_materials WHERE id=? AND bot_id=?", (ident, bot)).fetchone()
    if not row:
        raise HTTPException(404, "Material not found.")
    return row


@router.get("/api/profiles/{profile_id}/bot/materials/{ident}")
def read(profile_id: str, ident: str):
    from . import memory

    with closing(memory.connect()) as db:
        row = _owned(db, profile_id, ident)
        return {"id": row["id"], "title": row["title"], "text": row["body"], "version": row["version"]}


@router.put("/api/profiles/{profile_id}/bot/materials/{ident}")
def update(profile_id: str, ident: str, body: Material):
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _owned(db, profile_id, ident)
        bot, key = _scope(db, profile_id, body.topic, body.subject, body.level)
        if row["topic_key"] != key or body.version != row["version"]:
            raise HTTPException(409, "This material changed. Reload it before editing.")
        version = row["version"] + 1
        db.execute("UPDATE study_materials SET title=?, body=?, version=?, updated_at=? WHERE id=?",
                   (body.title, body.text, version, time.time(), ident))
        _clear_index(db, ident)
        _write_index(db, bot, key, ident, body.text)
    return {"id": ident, "title": body.title, "version": version}


@router.delete("/api/profiles/{profile_id}/bot/materials/{ident}")
def delete(profile_id: str, ident: str):
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        _owned(db, profile_id, ident)
        db.execute("DELETE FROM learner_check_attempts WHERE material_id=?", (ident,))
        db.execute("DELETE FROM learner_checks WHERE material_id=?", (ident,))
        _clear_index(db, ident)
        db.execute("DELETE FROM study_materials WHERE id=?", (ident,))
    return {"ok": True}
