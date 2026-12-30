"""Portable profile export and retryable deletion across the two learner stores.

Completed deletions retain only a digest of the random browser profile ID and
timestamps. This prevents an old tab from recreating the deleted profile. The
pending journal temporarily retains the ID so a restart can finish deletion.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from contextlib import closing, contextmanager
from functools import wraps
from weakref import WeakValueDictionary

from fastapi import APIRouter, HTTPException
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, StrictBool

router = APIRouter()
log = logging.getLogger("gotit")
_local_locks = WeakValueDictionary()
_local_locks_guard = threading.Lock()


@contextmanager
def local_guard(profile_id: str):
    """Keep unrelated SQLite profiles independent while coordinating one profile."""
    with _local_locks_guard:
        lock = _local_locks.get(profile_id)
        if lock is None:
            lock = threading.RLock()
            _local_locks[profile_id] = lock
    with lock:
        yield


def initialize(db) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS profile_deletions (
        profile_key TEXT PRIMARY KEY, profile_id TEXT, started_at REAL NOT NULL, completed_at REAL
    )""")


def _key(profile_id: str) -> str:
    return hashlib.sha256(profile_id.encode("utf-8")).hexdigest()


def assert_active(profile_id: str) -> None:
    from . import brains

    with closing(brains.connect()) as db:
        row = db.execute("SELECT 1 FROM profile_deletions WHERE profile_key=?", (_key(profile_id),)).fetchone()
    if row:
        raise HTTPException(410, "This browser profile was deleted. Create a new profile to continue.")


@contextmanager
def operation(profile_id: str):
    """Coordinate a short data operation with profile deletion."""
    from . import main

    with main.profile_guard(profile_id):
        assert_active(profile_id)
        yield


def _records(db, sql: str, args=(), json_fields=()) -> list[dict]:
    rows = []
    for row in db.execute(sql, args):
        item = dict(row)
        for name in json_fields:
            if isinstance(item.get(name), str):
                try:
                    item[name] = json.loads(item[name])
                except ValueError:
                    pass
        rows.append(item)
    return rows


def export(profile_id: str) -> dict:
    from . import brains, memory, topic_snapshots

    assert_active(profile_id)
    memory_data = {}
    with closing(memory.connect()) as db:
        db.execute("BEGIN")
        bot = db.execute("SELECT * FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
        bot_id = bot["bot_id"] if bot else None
        memory_data["bot"] = dict(bot) if bot else None
        if bot_id:
            topics = _records(db, "SELECT * FROM topics WHERE bot_id=? ORDER BY topic_key", (bot_id,))
            for topic in topics:
                topic["snapshot"] = topic_snapshots.read(db, bot_id, topic["topic_key"], topic["snapshot"])
            memory_data["topics"] = topics
            for table, fields in (
                ("revision_notes", ("payload",)), ("revision_drafts", ("sources", "payload")),
                ("review_schedule", ()), ("review_attempts", ()), ("study_materials", ()),
                ("learner_checks", ("payload",)), ("topic_practice_checks", ("payload",)),
                ("topic_practice_attempts", ()), ("pilot_feedback", ()),
            ):
                memory_data[table] = _records(db, f"SELECT * FROM {table} WHERE bot_id=?", (bot_id,), fields)
            memory_data["learner_check_attempts"] = _records(db, """SELECT a.* FROM learner_check_attempts a
                WHERE EXISTS (SELECT 1 FROM learner_checks c WHERE c.bot_id=? AND c.material_id=a.material_id
                    AND c.version=a.version)""", (bot_id,))
            memory_data["connections"] = _records(db, "SELECT source, target, weight FROM edges WHERE bot_id=?", (bot_id,))
            memory_data["nodes"] = _records(db, "SELECT * FROM nodes WHERE bot_id=?", (bot_id,))
        for table, fields in (("note_annotations", ()), ("annotation_topics", ()), ("topic_links", ()),
                              ("topic_link_topics", ()), ("study_plan_settings", ()), ("study_plan_focus", ()),
                              ("authored_practice_attempts", ("answers", "result")), ("pilot_checkout_offers", ()),
                              ("belief_repair_checks", ("question", "feedback")), ("belief_repair_followups", ()),
                              ("fraction_diagnostics", ("first_question", "plan", "feedback")),
                              ("fraction_diagnostic_assistance", ("question", "result")),
                               ("outcome_studies", ("form_order",)), ("outcome_submissions", ("answers",)),
                               ("pilot_trial_sessions", ())):
            memory_data[table] = _records(db, f"SELECT * FROM {table} WHERE profile_id=?", (profile_id,), fields)
    with closing(brains.connect()) as db:
        db.execute("BEGIN")
        lessons = [brains.decode(db, row["snapshot"]).model_dump(mode="json") for row in db.execute(
            "SELECT snapshot FROM brains WHERE profile_id=? ORDER BY updated_at, id", (profile_id,))]
        scores = {table: _records(db, f"SELECT * FROM {table} WHERE profile_id=?", (profile_id,))
                  for table in ("topic_scores", "leaderboard_totals", "leaderboard")}
        exams = _records(db, "SELECT * FROM generated_exams WHERE profile_id=?", (profile_id,), ("questions",))
    return {"format": "constructed-profile-v1", "exported_at": time.time(), "profile_id": profile_id,
            "memory": memory_data, "lessons": lessons, "scores": scores, "generated_exams": exams}


def _delete_memory(profile_id: str) -> None:
    from . import memory

    # The global store transaction also excludes the scoped teaching writes.
    with memory._lock, closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT bot_id FROM bots WHERE profile_id=?", (profile_id,)).fetchone()
        if row:
            bot = row["bot_id"]
            db.execute("""DELETE FROM learner_check_attempts WHERE material_id IN
                (SELECT material_id FROM learner_checks WHERE bot_id=?)""", (bot,))
            db.execute("""DELETE FROM material_chunks WHERE material_id IN
                (SELECT id FROM study_materials WHERE bot_id=?)""", (bot,))
            for table in ("learner_checks", "material_terms", "study_materials", "topic_practice_attempts",
                          "topic_practice_checks", "review_attempts", "review_schedule", "note_jobs", "revision_notes",
                          "revision_drafts", "topic_terms", "terms", "edges", "nodes", "topic_snapshot_parts", "topics", "pilot_feedback"):
                db.execute(f"DELETE FROM {table} WHERE bot_id=?", (bot,))
        for table in ("note_annotations", "annotation_topics", "topic_links", "topic_link_topics",
                       "study_plan_settings", "study_plan_focus", "authored_practice_attempts", "pilot_checkout_offers", "belief_repair_checks", "belief_repair_followups",
                       "fraction_diagnostics", "fraction_diagnostic_assistance",
                       "outcome_studies", "outcome_submissions", "pilot_trial_sessions"):
            db.execute(f"DELETE FROM {table} WHERE profile_id=?", (profile_id,))
        db.execute("DELETE FROM bots WHERE profile_id=?", (profile_id,))


def _delete_brains(profile_id: str) -> None:
    from . import brains

    with closing(brains.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        digests = [r["digest"] for r in db.execute("""SELECT DISTINCT p.digest FROM brain_parts p
            JOIN brains b ON b.id=p.brain_id WHERE b.profile_id=?""", (profile_id,))]
        db.execute("""DELETE FROM teaching_receipts WHERE session_id IN (SELECT s.session_id FROM brain_sessions s
            JOIN brains b ON b.id=s.brain_id WHERE b.profile_id=?)""", (profile_id,))
        for table in ("brain_parts", "brain_sessions"):
            db.execute(f"DELETE FROM {table} WHERE brain_id IN (SELECT id FROM brains WHERE profile_id=?)", (profile_id,))
        for table in ("brain_summaries", "teaching_outbox", "exam_question_index", "generated_exams", "topic_scores", "leaderboard_totals", "leaderboard", "brains"):
            db.execute(f"DELETE FROM {table} WHERE profile_id=?", (profile_id,))
        for batch in brains._batches(digests):
            slots = ",".join("?" for _ in batch)
            db.execute(f"""DELETE FROM snapshot_parts WHERE digest IN ({slots})
                AND NOT EXISTS (SELECT 1 FROM brain_parts p WHERE p.digest=snapshot_parts.digest)""", batch)
        db.execute("""UPDATE profile_deletions SET profile_id=NULL, completed_at=?
            WHERE profile_key=?""", (time.time(), _key(profile_id)))


class DeleteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: StrictBool


def delete(profile_id: str) -> dict:
    """Mark first, retire in-flight lessons, and replay both idempotent deletions."""
    from . import brains, main

    try:
        with main.profile_guard(profile_id):
            with closing(brains.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                row = db.execute("SELECT completed_at FROM profile_deletions WHERE profile_key=?", (_key(profile_id),)).fetchone()
                if row and row["completed_at"] is not None:
                    return {"ok": True}
                if not row:
                    db.execute("INSERT INTO profile_deletions VALUES (?, ?, ?, NULL)",
                               (_key(profile_id), profile_id, time.time()))
            main.retire_for_deletion(profile_id)
            _delete_memory(profile_id)
            _delete_brains(profile_id)
    except HTTPException:
        raise
    except Exception as exc:
        log.exception("Profile deletion is pending")
        raise HTTPException(503, "Deletion is pending. Please retry; the application will also retry automatically.") from exc
    return {"ok": True}


@router.get("/api/profiles/{profile_id}/data")
def get_data(profile_id: str):
    return export(profile_id)


@router.post("/api/profiles/{profile_id}/data/delete")
def delete_profile(profile_id: str, body: DeleteRequest):
    if not body.confirm:
        raise HTTPException(422, "Confirm deletion to continue.")
    return delete(profile_id)


def install_route_guards(app, guard, sync) -> None:
    """Coordinate synchronous profile routes with lesson transitions and deletion."""
    def api_routes(routes):
        for route in routes:
            # Recent FastAPI versions retain included routers as nested routes.
            nested = getattr(route, "original_router", None)
            if nested is not None:
                yield from api_routes(nested.routes)
            else:
                yield route

    for route in api_routes(app.routes):
        if not isinstance(route, APIRoute):
            continue
        params = route.dependant.path_params + route.dependant.query_params
        if not any(p.name == "profile_id" for p in params):
            continue
        original = route.dependant.call
        if original is delete_profile:
            continue

        # These GET endpoints can create/migrate a bot or update local notes.
        # Other GETs only read and do not need a long-lived profile guard.
        writes = "GET" not in route.methods or route.path.endswith(("/bot", "/bot/notes", "/bot/notes/revision", "/data"))

        # These operations reserve/read locally, call the model without a
        # profile guard, and reacquire it when publishing. This lets status,
        # reset and deletion proceed while the provider is working.
        staged = (original.__module__, original.__name__) in {
            ("app.learner_checks", "generate_check"),
            ("app.topic_practice", "generate_practice"),
            ("app.memory_api", "revision_notes"),
            ("app.belief_evidence", "create_repair"),
            ("app.belief_evidence", "answer_repair"),
        }

        def wrap(fn, profile_path, writes, staged):
            @wraps(fn)
            def guarded(*args, **kwargs):
                profile_id = kwargs["profile_id"]
                if not writes:
                    assert_active(profile_id)
                    if profile_path:
                        sync(profile_id)
                    return fn(*args, **kwargs)
                with guard(profile_id):
                    assert_active(profile_id)
                    if profile_path:
                        sync(profile_id)
                    if not staged:
                        return fn(*args, **kwargs)
                return fn(*args, **kwargs)
            return guarded

        guarded = wrap(original, route.path.startswith("/api/profiles/"), writes, staged)
        # Included routes may construct their effective dependency tree lazily
        # from endpoint, while older FastAPI versions use dependant.call.
        route.endpoint = guarded
        route.dependant.call = guarded


def start_worker():
    from . import brains

    stop = threading.Event()

    def run():
        while not stop.is_set():
            try:
                with closing(brains.connect()) as db:
                    pending = [r["profile_id"] for r in db.execute("""SELECT profile_id FROM profile_deletions
                        WHERE completed_at IS NULL AND profile_id IS NOT NULL ORDER BY started_at LIMIT 20""")]
                for profile_id in pending:
                    if stop.is_set():
                        break
                    try:
                        delete(profile_id)
                    except HTTPException:
                        pass
            except Exception:
                log.exception("Could not retry pending profile deletions")
            stop.wait(5)

    thread = threading.Thread(target=run, name="profile-deletions", daemon=True)
    thread.start()
    return stop, thread


def stop_worker(worker) -> None:
    stop, thread = worker
    stop.set()
    thread.join(timeout=5)
