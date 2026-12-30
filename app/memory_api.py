"""HTTP endpoints for the persistent learner bot."""
from contextlib import closing
from uuid import UUID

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


class TopicAnnotation(BaseModel):
    annotation_id: UUID
    text: str = Field(min_length=1, max_length=600)
    topic: str = Field(min_length=3, max_length=80)
    subject: Subject
    level: Level

    @field_validator("text", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value


def profile_bot(profile_id: str) -> dict:
    from . import brains, memory, memory_graph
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
            SELECT t.topic, t.subject, t.level, t.updated_at,
                (SELECT COUNT(*) FROM nodes n WHERE n.bot_id=t.bot_id AND n.topic_key=t.topic_key) AS node_count
            FROM topics t WHERE t.bot_id=? ORDER BY t.topic_key LIMIT 100
        """, (bot["bot_id"],)).fetchall()
        count = db.execute("SELECT COUNT(*) FROM topics WHERE bot_id=?", (bot["bot_id"],)).fetchone()[0]
        graph = memory_graph.preview(db, bot["bot_id"], 120)
    return {**bot, "topics": [dict(r) for r in topics], "topic_count": count, "graph": graph,
            "progression": brains.progression(profile_id), "progression_totals": brains.progression_totals(profile_id)}


@router.get("/api/profiles/{profile_id}/bot")
def get_bot(profile_id: str):
    return profile_bot(profile_id)


def _bot_id(db, profile_id: str) -> str:
    row = db.execute("SELECT bot_id FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
    if not row:
        raise HTTPException(404, "This profile has no bot yet.")
    return row["bot_id"]


@router.get("/api/profiles/{profile_id}/bot/topics")
def browse_topics(profile_id: str, subject: Subject, level: Level,
                  limit: int = Query(100, ge=1, le=100), after: str = Query("", max_length=180)):
    from . import memory
    with closing(memory.connect()) as db:
        bot_id = _bot_id(db, profile_id)
        rows = db.execute("""SELECT t.topic_key, t.topic, t.subject, t.level, t.updated_at,
            (SELECT COUNT(*) FROM nodes n WHERE n.bot_id=t.bot_id AND n.topic_key=t.topic_key) AS node_count
            FROM topics t WHERE t.bot_id=? AND t.subject=? AND t.level=? AND t.topic_key>?
            ORDER BY t.topic_key LIMIT ?""", (bot_id, subject, level, after, limit + 1)).fetchall()
    return {"topics": [dict(r) for r in rows[:limit]],
            "next": rows[limit - 1]["topic_key"] if len(rows) > limit else None}


@router.get("/api/profiles/{profile_id}/bot/graph")
def topic_graph(profile_id: str, subject: Subject, level: Level, topic: str = Query(min_length=3, max_length=80)):
    from . import memory, memory_graph
    key, _, _, _ = memory.topic_key(topic, subject, level)
    with closing(memory.connect()) as db:
        return memory_graph.preview(db, _bot_id(db, profile_id), 400, key)


@router.get("/api/profiles/{profile_id}/bot/notes")
def topic_notes(profile_id: str, subject: Subject, level: Level, topic: str = Query(min_length=3, max_length=80)):
    """Return the actual taught notebook and its evidence for one topic."""
    from . import memory

    _, canonical_topic, canonical_subject, _ = memory.topic_key(topic, subject, level)
    with closing(memory.connect()) as db:
        bot = db.execute("SELECT bot_id FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
    if not bot and memory._legacy(profile_id):
        bot = memory.ensure_bot(profile_id)
    stored = memory.restore(bot["bot_id"], canonical_topic, canonical_subject, level, notebook_only=True) if bot else None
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


@router.get("/api/profiles/{profile_id}/bot/notes/overview")
def notes_overview(profile_id: str, subject: Subject, level: Level, topic: str = Query(min_length=3, max_length=80)):
    """Load taught evidence and locally maintained notes together, without a model call."""
    from . import main

    main.sync_profile(profile_id)
    notes = topic_notes(profile_id, subject, level, topic)
    current = local_revision_notes(profile_id, subject, level, topic)
    # Full evidence is loaded separately when its panel is opened.
    summary = [{key: note[key] for key in ("id", "text", "status", "confidence")} for note in notes["notes"]]
    return {"notes": summary, "revision": current}


@router.post("/api/profiles/{profile_id}/bot/notes/annotations")
def add_topic_annotation(profile_id: str, body: TopicAnnotation):
    """Append an annotation to both the topic notes and the bot's memory."""
    from . import main, memory

    main.sync_profile(profile_id)
    try:
        memory.add_annotation(profile_id, body.topic, body.subject, body.level, str(body.annotation_id), body.text)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return notes_overview(profile_id, body.subject, body.level, body.topic)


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
        db.execute("UPDATE brain_summaries SET bot_name=? WHERE profile_id=?", (body.bot_name, profile_id))
    return profile_bot(profile_id)


@router.post("/api/profiles/{profile_id}/bot/reset")
def reset_bot(profile_id: str):
    from . import brains, main, memory

    # Finish retiring in-flight lessons before clearing the stored notebook.
    with main.profile_guard(profile_id):
        bot = profile_bot(profile_id)
        main.retire_profile(profile_id)
        bot_id = bot["bot_id"]
        with memory._lock, closing(memory.connect()) as db, db:
            db.execute("DELETE FROM revision_notes WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM revision_drafts WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM note_jobs WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM topic_practice_attempts WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM topic_practice_checks WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM belief_repair_checks WHERE profile_id=?", (profile_id,))
            db.execute("DELETE FROM review_attempts WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM review_schedule WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM topic_terms WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM terms WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM edges WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM nodes WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM topic_snapshot_parts WHERE bot_id=?", (bot_id,))
            db.execute("DELETE FROM topics WHERE bot_id=?", (bot_id,))
        brains.clear_leaderboard(profile_id)
        return profile_bot(profile_id)
