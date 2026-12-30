"""Learner-saved links to specific topic resources."""
from __future__ import annotations

import time
from contextlib import closing
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import AnyHttpUrl, BaseModel, Field, field_validator

from .models import Level, Subject

router = APIRouter()
ResourceType = Literal["revision_notes", "practice_questions"]


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS topic_links (
            id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            title TEXT NOT NULL, kind TEXT NOT NULL, url TEXT NOT NULL,
            version INTEGER NOT NULL, created_at REAL NOT NULL, updated_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS topic_links_lookup ON topic_links(profile_id, topic_key, created_at, id);
        CREATE TABLE IF NOT EXISTS topic_link_topics (
            profile_id TEXT NOT NULL, topic_key TEXT NOT NULL, topic TEXT NOT NULL,
            subject TEXT NOT NULL, level TEXT NOT NULL, PRIMARY KEY(profile_id, topic_key)
        );
        CREATE TABLE IF NOT EXISTS topic_link_migrations (name TEXT PRIMARY KEY);
    """)
    if not db.execute("SELECT 1 FROM topic_link_migrations WHERE name='topics-v1'").fetchone():
        rows = db.execute("SELECT DISTINCT profile_id, topic_key FROM topic_links").fetchall()
        for row in rows:
            subject, level, label = row["topic_key"].split(":", 2)
            title = label[:1].upper() + label[1:]
            db.execute("""INSERT INTO topic_link_topics(profile_id, topic_key, topic, subject, level)
                VALUES (?, ?, ?, ?, ?) ON CONFLICT(profile_id, topic_key) DO NOTHING""",
                       (row["profile_id"], row["topic_key"], title, subject, level))
        db.execute("INSERT INTO topic_link_migrations VALUES ('topics-v1') ON CONFLICT(name) DO NOTHING")


class Link(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    kind: ResourceType
    url: AnyHttpUrl

    @field_validator("title", mode="before")
    @classmethod
    def trim_title(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("url")
    @classmethod
    def https_link(cls, value):
        if value.scheme != "https" or value.username or value.password:
            raise ValueError("Use an HTTPS resource URL without embedded credentials.")
        return value


class Edit(Link):
    version: int = Field(ge=1)


def _key(topic: str, subject: Subject, level: Level) -> str:
    from . import memory

    return memory.topic_key(topic, subject, level)[0]


def _public(row) -> dict:
    return {key: row[key] for key in ("id", "title", "kind", "url", "version")}


def _find(db, profile_id: str, ident: str):
    row = db.execute("SELECT * FROM topic_links WHERE profile_id=? AND id=?", (profile_id, ident)).fetchone()
    if not row:
        raise HTTPException(404, "Saved resource not found.")
    return row


@router.get("/api/profiles/{profile_id}/bot/personal-topics")
def personal_topics(profile_id: str, subject: Subject, level: Level):
    """List topics with personal notes or links, including after a bot reset."""
    from . import memory

    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT topic, subject, level FROM annotation_topics
            WHERE profile_id=? AND subject=? AND level=?
            UNION SELECT topic, subject, level FROM topic_link_topics
            WHERE profile_id=? AND subject=? AND level=? ORDER BY topic""",
            (profile_id, subject, level, profile_id, subject, level)).fetchall()
    return {"topics": [dict(row) for row in rows]}


@router.get("/api/profiles/{profile_id}/bot/library")
def topic_library(profile_id: str, subject: Subject | None = None, level: Level | None = None,
                  q: str = Query("", max_length=80), after: str = Query("", max_length=180),
                  limit: int = Query(30, ge=1, le=100)):
    """Page through taught, annotated and linked topics across the whole library."""
    from . import memory

    clauses, params = ["topic_key>?"], [profile_id, profile_id, profile_id, after]
    if subject is not None:
        clauses.append("subject=?")
        params.append(subject)
    if level is not None:
        clauses.append("level=?")
        params.append(level)
    term = q.strip().lower().replace("!", "!!").replace("%", "!%").replace("_", "!_")
    if term:
        clauses.append("LOWER(topic) LIKE ? ESCAPE '!'")
        params.append("%" + term + "%")
    params.append(limit + 1)
    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT topic_key, MIN(topic) AS topic, subject, level FROM (
            SELECT t.topic_key, t.topic, t.subject, t.level FROM topics t JOIN bots b ON b.bot_id=t.bot_id
                WHERE b.profile_id=?
            UNION ALL SELECT topic_key, topic, subject, level FROM annotation_topics WHERE profile_id=?
            UNION ALL SELECT topic_key, topic, subject, level FROM topic_link_topics WHERE profile_id=?
        ) AS personal WHERE """ + " AND ".join(clauses) +
            " GROUP BY topic_key, subject, level ORDER BY topic_key LIMIT ?", params).fetchall()
    return {"topics": [dict(row) for row in rows[:limit]],
            "next": rows[limit - 1]["topic_key"] if len(rows) > limit else None}


@router.get("/api/profiles/{profile_id}/bot/topic-search")
def search_personal_topics(profile_id: str, q: str = Query(min_length=2, max_length=80)):
    from . import memory

    term = q.strip().lower().replace("!", "!!").replace("%", "!%").replace("_", "!_")
    if not term:
        return {"topics": []}
    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT topic, subject, level FROM (
            SELECT t.topic, t.subject, t.level FROM topics t JOIN bots b ON b.bot_id=t.bot_id
                WHERE b.profile_id=?
            UNION SELECT topic, subject, level FROM annotation_topics WHERE profile_id=?
            UNION SELECT topic, subject, level FROM topic_link_topics WHERE profile_id=?
        ) AS personal WHERE LOWER(topic) LIKE ? ESCAPE '!'
        ORDER BY topic, subject, level LIMIT 50""", (profile_id, profile_id, profile_id, "%" + term + "%")).fetchall()
    return {"topics": [dict(row) for row in rows]}


@router.get("/api/profiles/{profile_id}/bot/topic-links")
def list_links(profile_id: str, topic: str = Query(min_length=3, max_length=80),
               subject: Subject = ..., level: Level = ...):
    from . import memory

    key = _key(topic, subject, level)
    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT * FROM topic_links WHERE profile_id=? AND topic_key=?
            ORDER BY created_at, id""", (profile_id, key)).fetchall()
    return {"links": [_public(row) for row in rows]}


@router.post("/api/profiles/{profile_id}/bot/topic-links", status_code=201)
def create_link(profile_id: str, body: Link, topic: str = Query(min_length=3, max_length=80),
                subject: Subject = ..., level: Level = ...):
    from . import memory

    key, topic, subject, level = memory.topic_key(topic, subject, level)
    ident, now = str(uuid4()), time.time()
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        count = db.execute("SELECT COUNT(*) FROM topic_links WHERE profile_id=? AND topic_key=?",
                           (profile_id, key)).fetchone()[0]
        if count >= 50:
            raise HTTPException(409, "This topic already has 50 saved resources.")
        db.execute("""INSERT INTO topic_link_topics(profile_id, topic_key, topic, subject, level)
            VALUES (?, ?, ?, ?, ?) ON CONFLICT(profile_id, topic_key) DO NOTHING""",
                   (profile_id, key, topic, subject, level))
        db.execute("INSERT INTO topic_links VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)",
                   (ident, profile_id, key, body.title, body.kind, str(body.url), now, now))
        return {"link": _public(_find(db, profile_id, ident))}


@router.put("/api/profiles/{profile_id}/bot/topic-links/{ident}")
def edit_link(profile_id: str, ident: str, body: Edit):
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _find(db, profile_id, ident)
        if row["version"] != body.version:
            raise HTTPException(409, "This resource changed. Reload it before editing.")
        db.execute("""UPDATE topic_links SET title=?, kind=?, url=?, version=version+1, updated_at=?
            WHERE profile_id=? AND id=?""", (body.title, body.kind, str(body.url), time.time(), profile_id, ident))
        return {"link": _public(_find(db, profile_id, ident))}


@router.delete("/api/profiles/{profile_id}/bot/topic-links/{ident}")
def delete_link(profile_id: str, ident: str, version: int = Query(ge=1)):
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _find(db, profile_id, ident)
        if row["version"] != version:
            raise HTTPException(409, "This resource changed. Reload it before deleting.")
        db.execute("DELETE FROM topic_links WHERE profile_id=? AND id=?", (profile_id, ident))
        if not db.execute("SELECT 1 FROM topic_links WHERE profile_id=? AND topic_key=? LIMIT 1",
                          (profile_id, row["topic_key"])).fetchone():
            db.execute("DELETE FROM topic_link_topics WHERE profile_id=? AND topic_key=?", (profile_id, row["topic_key"]))
    return {"ok": True}
