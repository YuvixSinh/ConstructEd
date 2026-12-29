"""Optional three-session pilot allowance for a browser profile.

An allowance is consumed when teaching starts. Repeating begin for the same
lesson does not consume another session. Paid plan entitlements are not defined.
"""
from contextlib import closing
import os
import time

from fastapi import APIRouter, HTTPException

router = APIRouter()
FREE_SESSIONS = 3
MINUTES = 15


def enabled():
    return os.getenv("PILOT_TRIAL_ENABLED", "").strip().lower() in {"1", "true", "yes"}


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS pilot_trial_sessions (
            profile_id TEXT NOT NULL, session_id TEXT NOT NULL, started_at REAL NOT NULL,
            PRIMARY KEY(profile_id, session_id)
        );
    """)


def _count(db, profile_id):
    return db.execute("SELECT COUNT(*) FROM pilot_trial_sessions WHERE profile_id=?", (profile_id,)).fetchone()[0]


def status(profile_id):
    if not enabled():
        return {"enabled": False}
    from . import memory

    with closing(memory.connect()) as db:
        used = _count(db, profile_id)
    return {"enabled": True, "sessions": FREE_SESSIONS, "used": used,
            "remaining": max(0, FREE_SESSIONS - used), "minutes": MINUTES}


def require_available(profile_id, minutes):
    if not enabled():
        return
    if minutes != MINUTES:
        raise HTTPException(422, "Pilot sessions are up to 15 minutes. Choose 15 minutes to continue.")
    if status(profile_id)["remaining"] == 0:
        raise HTTPException(402, "Your three free teaching sessions are complete. Paid plans are not available yet.")


def start(profile_id, session_id, minutes):
    if not enabled():
        return
    if minutes != MINUTES:
        raise HTTPException(422, "Pilot sessions are up to 15 minutes. Choose 15 minutes to continue.")
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        existing = db.execute("""SELECT 1 FROM pilot_trial_sessions
            WHERE profile_id=? AND session_id=?""", (profile_id, session_id)).fetchone()
        if existing:
            return
        if _count(db, profile_id) >= FREE_SESSIONS:
            raise HTTPException(402, "Your three free teaching sessions are complete. Paid plans are not available yet.")
        db.execute("INSERT INTO pilot_trial_sessions VALUES (?, ?, ?)", (profile_id, session_id, time.time()))


@router.get("/api/profiles/{profile_id}/pilot-trial")
def get_trial(profile_id: str):
    return status(profile_id)
