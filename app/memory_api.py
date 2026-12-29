"""HTTP endpoints for the persistent learner bot."""
from contextlib import closing

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from . import revision
from .models import Level, Subject

router = APIRouter()


class BotName(BaseModel):
    bot_name: str = Field(min_length=1, max_length=24, pattern=r"^[\w '\-]+$")

    @field_validator("bot_name", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


def profile_bot(profile_id: str) -> dict:
    from . import brains, memory
    with closing(memory.connect()) as db:
        row = db.execute("SELECT bot_id, bot_name FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
    if not row:
        legacy = memory._legacy(profile_id)
        if not legacy:
            raise HTTPException(404, "This profile has no bot yet.")
        bot = memory.ensure_bot(profile_id, legacy[-1].bot_name)
    else:
        bot = memory.ensure_bot(profile_id, row["bot_name"])
    with closing(memory.connect()) as db:
        topics = db.execute("""
            SELECT t.topic, t.subject, t.level, t.updated_at, COUNT(n.id) AS node_count
            FROM topics t LEFT JOIN nodes n ON n.bot_id=t.bot_id AND n.topic_key=t.topic_key
            WHERE t.bot_id=? GROUP BY t.topic_key ORDER BY t.updated_at DESC
        """, (bot["bot_id"],)).fetchall()
    return {**bot, "topics": [dict(r) for r in topics], "graph": memory.graph(bot["bot_id"]),
            "progression": brains.progression(profile_id)}


@router.get("/api/profiles/{profile_id}/bot")
def get_bot(profile_id: str):
    return profile_bot(profile_id)


@router.get("/api/profiles/{profile_id}/bot/notes")
def topic_notes(profile_id: str, subject: Subject, level: Level, topic: str = Query(min_length=3, max_length=80)):
    """Return the actual taught notebook and its evidence for one topic."""
    from . import memory

    _, canonical_topic, canonical_subject, _ = memory.topic_key(topic, subject, level)
    with closing(memory.connect()) as db:
        bot = db.execute("SELECT bot_id FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
    if not bot and memory._legacy(profile_id):
        bot = memory.ensure_bot(profile_id)
    stored = memory.restore(bot["bot_id"], canonical_topic, canonical_subject, level) if bot else None
    notes = [b.model_dump() for b in stored["notebook"] if b.origin == "taught"] if stored else []
    return {"topic": canonical_topic, "subject": canonical_subject, "level": level, "notes": notes}


@router.post("/api/profiles/{profile_id}/bot/notes/revision")
def revision_notes(profile_id: str, body: revision.Request):
    from . import main
    from .llm import LLMError

    try:
        return revision.generate(profile_id, body, main.llm)
    except revision.InvalidRevision as exc:
        raise HTTPException(502, "The AI returned notes with invalid source references. Please try again.") from exc
    except revision.ChangedRevision as exc:
        raise HTTPException(409, "This topic changed while notes were being prepared. Please try again.") from exc
    except LLMError as exc:
        raise HTTPException(503, str(exc)) from exc


@router.get("/api/profiles/{profile_id}/bot/notes/revision")
def local_revision_notes(profile_id: str, subject: Subject, level: Level, topic: str = Query(min_length=3, max_length=80)):
    """Read notes maintained locally as the learner teaches."""
    return revision.local(profile_id, revision.Request(topic=topic, subject=subject, level=level))


@router.post("/api/profiles/{profile_id}/bot")
def set_bot(profile_id: str, body: BotName):
    from . import memory
    bot = memory.ensure_bot(profile_id, body.bot_name)
    with memory._lock, closing(memory.connect()) as db, db:
        db.execute("UPDATE bots SET bot_name=? WHERE bot_id=?", (body.bot_name, bot["bot_id"]))
    # Keep the result-backed leaderboard name in sync with the profile.
    from . import brains
    with closing(brains.connect()) as db, db:
        db.execute("UPDATE leaderboard SET bot_name=? WHERE profile_id=?", (body.bot_name, profile_id))
    return profile_bot(profile_id)


@router.post("/api/profiles/{profile_id}/bot/reset")
def reset_bot(profile_id: str):
    from . import brains, main, memory

    # Finish retiring in-flight lessons before clearing the stored notebook.
    with main.profile_lock:
        bot = profile_bot(profile_id)
        main.retire_profile(profile_id)
        bot_id = bot["bot_id"]
        with memory._lock, closing(memory.connect()) as db, db:
            db.execute("DELETE FROM revision_notes WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM revision_drafts WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM topic_terms WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM terms WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM edges WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM nodes WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM topics WHERE bot_id=?", (bot_id,))
        brains.clear_leaderboard(profile_id)
        return profile_bot(profile_id)
