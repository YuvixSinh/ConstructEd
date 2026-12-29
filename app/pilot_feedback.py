"""Optional, profile-linked pilot feedback. No contact details are collected."""
from __future__ import annotations

import time
from contextlib import closing
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter()

Reuse = Literal["yes", "maybe", "no"]
Price = Literal["free_only", "gbp_1_3", "gbp_4_7", "gbp_8_plus", "unsure"]
Barrier = Literal["none", "accuracy", "time", "experience", "price", "other"]


class Feedback(BaseModel):
    model_config = ConfigDict(extra="forbid")
    usefulness: int = Field(ge=1, le=5)
    reuse: Reuse
    monthly_price: Price
    main_barrier: Barrier


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS pilot_feedback (
            bot_id TEXT PRIMARY KEY, usefulness INTEGER NOT NULL, reuse TEXT NOT NULL,
            monthly_price TEXT NOT NULL, main_barrier TEXT NOT NULL, updated_at REAL NOT NULL
        );
    """)


def _bot(db, profile_id: str) -> str:
    from .memory_api import _bot_id
    return _bot_id(db, profile_id)


@router.get("/api/profiles/{profile_id}/bot/pilot-feedback")
def get_feedback(profile_id: str):
    from . import memory

    with closing(memory.connect()) as db:
        bot_id = _bot(db, profile_id)
        row = db.execute("""SELECT usefulness, reuse, monthly_price, main_barrier
            FROM pilot_feedback WHERE bot_id=?""", (bot_id,)).fetchone()
    return {"feedback": dict(row) if row else None}


@router.put("/api/profiles/{profile_id}/bot/pilot-feedback")
def save_feedback(profile_id: str, body: Feedback):
    from . import memory

    with closing(memory.connect()) as db, db:
        bot_id = _bot(db, profile_id)
        db.execute("""INSERT INTO pilot_feedback
            (bot_id, usefulness, reuse, monthly_price, main_barrier, updated_at) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(bot_id) DO UPDATE SET usefulness=excluded.usefulness, reuse=excluded.reuse,
            monthly_price=excluded.monthly_price, main_barrier=excluded.main_barrier, updated_at=excluded.updated_at""",
                   (bot_id, body.usefulness, body.reuse, body.monthly_price, body.main_barrier, time.time()))
    return {"feedback": body.model_dump()}


@router.delete("/api/profiles/{profile_id}/bot/pilot-feedback")
def delete_feedback(profile_id: str):
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("DELETE FROM pilot_feedback WHERE bot_id=?", (_bot(db, profile_id),))
    return {"feedback": None}


def aggregate(rows: list[dict]) -> dict:
    from collections import Counter

    return {"responses": len(rows),
            "mean_usefulness": round(sum(r["usefulness"] for r in rows) / len(rows), 2) if rows else None,
            **{key: dict(sorted(Counter(r[key] for r in rows).items()))
               for key in ("reuse", "monthly_price", "main_barrier")}}
