"""Personal topic annotations kept separate from taught evidence."""
from __future__ import annotations

import time
import uuid
from contextlib import closing
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from .models import Level, Subject

router = APIRouter()
Kind = Literal["explanation", "correction"]


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS note_annotations (
            id TEXT PRIMARY KEY, profile_id TEXT NOT NULL, topic_key TEXT NOT NULL,
            kind TEXT NOT NULL, text TEXT NOT NULL, version INTEGER NOT NULL,
            created_at REAL NOT NULL, updated_at REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS annotation_topic ON note_annotations(profile_id, topic_key, created_at, id);
        CREATE TABLE IF NOT EXISTS annotation_topics (
            profile_id TEXT NOT NULL, topic_key TEXT NOT NULL, topic TEXT NOT NULL,
            subject TEXT NOT NULL, level TEXT NOT NULL, PRIMARY KEY(profile_id, topic_key)
        );
    """)


class Annotation(BaseModel):
    kind: Kind = "explanation"
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


class Edit(Annotation):
    version: int = Field(ge=1)


def _topic(topic: str, subject: Subject, level: Level):
    from . import memory

    return memory.topic_key(topic, subject, level)


@router.get("/api/profiles/{profile_id}/bot/note-annotations/topics")
def annotation_topics(profile_id: str, subject: Subject, level: Level):
    from . import memory

    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT topic, subject, level FROM annotation_topics
            WHERE profile_id=? AND subject=? AND level=? ORDER BY topic""", (profile_id, subject, level)).fetchall()
    return {"topics": [dict(row) for row in rows]}


def _public(row) -> dict:
    return {key: row[key] for key in ("id", "kind", "text", "version", "updated_at")}


def _find(db, profile_id: str, ident: str):
    row = db.execute("SELECT * FROM note_annotations WHERE profile_id=? AND id=?", (profile_id, ident)).fetchone()
    if not row:
        raise HTTPException(404, "Personal annotation not found.")
    return row


@router.get("/api/profiles/{profile_id}/bot/note-annotations")
def list_annotations(profile_id: str, topic: str = Query(min_length=3, max_length=80),
                     subject: Subject = ..., level: Level = ...):
    from . import memory

    key = _topic(topic, subject, level)[0]
    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT * FROM note_annotations WHERE profile_id=? AND topic_key=?
            ORDER BY created_at, id""", (profile_id, key)).fetchall()
    return {"annotations": [_public(row) for row in rows]}


@router.post("/api/profiles/{profile_id}/bot/note-annotations", status_code=201)
def create_annotation(profile_id: str, body: Annotation, topic: str = Query(min_length=3, max_length=80),
                      subject: Subject = ..., level: Level = ...):
    from . import memory

    key, topic, subject, level = _topic(topic, subject, level)
    ident, now = uuid.uuid4().hex, time.time()
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""INSERT INTO annotation_topics(profile_id, topic_key, topic, subject, level)
            VALUES (?, ?, ?, ?, ?) ON CONFLICT(profile_id, topic_key) DO NOTHING""",
                   (profile_id, key, topic, subject, level))
        db.execute("INSERT INTO note_annotations VALUES (?, ?, ?, ?, ?, 1, ?, ?)",
                   (ident, profile_id, key, body.kind, body.text, now, now))
        return {"annotation": _public(_find(db, profile_id, ident))}


@router.put("/api/profiles/{profile_id}/bot/note-annotations/{ident}")
def edit_annotation(profile_id: str, ident: str, body: Edit):
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _find(db, profile_id, ident)
        if row["version"] != body.version:
            raise HTTPException(409, "This annotation changed. Reload it before editing.")
        db.execute("""UPDATE note_annotations SET kind=?, text=?, version=version+1, updated_at=?
            WHERE profile_id=? AND id=?""", (body.kind, body.text, time.time(), profile_id, ident))
        return {"annotation": _public(_find(db, profile_id, ident))}


@router.delete("/api/profiles/{profile_id}/bot/note-annotations/{ident}")
def delete_annotation(profile_id: str, ident: str, version: int = Query(ge=1)):
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _find(db, profile_id, ident)
        if row["version"] != version:
            raise HTTPException(409, "This annotation changed. Reload it before deleting.")
        db.execute("DELETE FROM note_annotations WHERE profile_id=? AND id=?", (profile_id, ident))
        if not db.execute("SELECT 1 FROM note_annotations WHERE profile_id=? AND topic_key=? LIMIT 1",
                          (profile_id, row["topic_key"])).fetchone():
            db.execute("DELETE FROM annotation_topics WHERE profile_id=? AND topic_key=?", (profile_id, row["topic_key"]))
    return {"ok": True}
