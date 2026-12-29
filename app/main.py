"""Web server: routes, limits and friendly errors."""
from __future__ import annotations

import base64
import binascii
import logging
import os
import struct
import threading
import time
from collections import defaultdict, deque
from contextlib import closing, contextmanager
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from dotenv import load_dotenv

ROOT = Path(__file__).parents[1]
load_dotenv(ROOT / ".env")

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import authored_practice, brains, curriculum, engine, learner_checks, learning_progress, materials, memory, note_annotations, pilot_checkout, pilot_feedback, profile_data, review, revision, session_runtime, study_guides, study_plan, topic_links, topic_practice, turn_persistence, views
from . import outcome_checks, pilot_trial, teaching_help
from . import belief_evidence, fraction_diagnostics
from .llm import LLM, LLMError, Spend
from .models import CurriculumMatch, Level, Session, Subject, TeachingMinutes
from .spend_storage import PostgresLedger

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("gotit")

SESSIONS_PER_HOUR = int(os.getenv("SESSIONS_PER_HOUR", "5"))
MESSAGES_PER_10_MIN = 40
MAX_DRAWING = 400_000
MAX_BODY = 700_000
SESSION_LIFE = 2 * 3600
MAX_SESSIONS = 300

@asynccontextmanager
async def lifespan(_app):
    worker = revision.start_worker()
    lessons = session_runtime.start_worker(recover_step, cleanup_shared)
    turns = turn_persistence.start_worker(recover_turn)
    deletions = profile_data.start_worker()
    try:
        yield
    finally:
        profile_data.stop_worker(deletions)
        turn_persistence.stop_worker(turns)
        session_runtime.stop_worker(lessons)
        revision.stop_worker(worker)


app = FastAPI(title="Get It?", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.include_router(curriculum.router)
app.include_router(brains.router)
app.include_router(teaching_help.router)
app.include_router(memory.router)
app.include_router(review.router)
app.include_router(materials.router)
app.include_router(study_plan.router)
app.include_router(learner_checks.router)
app.include_router(pilot_feedback.router)
app.include_router(note_annotations.router)
app.include_router(topic_links.router)
app.include_router(topic_practice.router)
app.include_router(learning_progress.router)
app.include_router(profile_data.router)
app.include_router(authored_practice.router)
app.include_router(pilot_checkout.router)
app.include_router(study_guides.router)
app.include_router(belief_evidence.router)
app.include_router(fraction_diagnostics.router)
app.include_router(outcome_checks.router)
app.include_router(pilot_trial.router)
llm = LLM(Spend("live", float(os.getenv("LIVE_BUDGET_USD", "2.50")),
                os.getenv("SPEND_PATH", str(ROOT / ".spend.json"))))
sessions: dict[str, tuple[Session, threading.Lock]] = {}
hits: dict[str, deque] = defaultdict(deque)
hits_lock = threading.Lock()
profile_lock = threading.RLock()


class NewSession(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field("", max_length=80)
    mode: Literal["live"] = "live"
    profile_id: UUID = Field(default_factory=uuid4)
    level: Level = "standard"
    subject: Subject | None = None
    teaching_minutes: TeachingMinutes = 10
    practice_mode: Literal["quick", "exam"] = "exam"


class NewMessage(BaseModel):
    text: str = Field("", max_length=600)
    drawing_png: str | None = Field(None, max_length=600_000)
    drawing_action: Literal["confirm", "cancel"] | None = None
    drawing_description: str | None = Field(None, max_length=600)
    turn_id: UUID | None = None


class Reflection(BaseModel):
    text: str = Field("", max_length=2000)


# ---------- helpers ----------
def limit(request: Request, kind: str, most: int, seconds: int, message: str) -> None:
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
    now = time.time()
    with hits_lock:
        q = hits[f"{kind}:{ip}"]
        while q and q[0] < now - seconds:
            q.popleft()
        if len(q) >= most:
            raise HTTPException(429, message)
        q.append(now)


@contextmanager
def profile_guard(profile_id: str):
    if session_runtime.enabled():
        with session_runtime.profile_guard(profile_id):
            yield
    else:
        with profile_data.local_guard(profile_id):
            yield


def flush_required(profile_id: str) -> None:
    try:
        turn_persistence.flush(profile_id)
    except Exception as exc:
        log.exception("Could not finish a saved teaching turn")
        raise HTTPException(503, "A saved teaching turn is still being updated. Please try again shortly.") from exc


def recover_turn(profile_id: str) -> None:
    """Replay only while no lesson transition or reset can modify this profile."""
    if session_runtime.enabled():
        try:
            with session_runtime.profile_guard(profile_id, wait=False):
                profile_data.assert_active(profile_id)
                turn_persistence.flush(profile_id)
        except HTTPException as exc:
            if exc.status_code not in (409, 410, 503):
                raise
        return
    with profile_guard(profile_id):
        try:
            profile_data.assert_active(profile_id)
        except HTTPException as exc:
            if exc.status_code == 410:
                return
            raise
        with profile_lock:
            locks = [lock for session, lock in sessions.values() if session.profile_id == profile_id]
        acquired = []
        try:
            for lock in locks:
                if not lock.acquire(blocking=False):
                    return
                acquired.append(lock)
            turn_persistence.flush(profile_id)
        finally:
            for lock in reversed(acquired):
                lock.release()


def sync_profile(profile_id: str) -> None:
    """Make pending topic memory visible before a profile API reads it."""
    if not turn_persistence.has_pending(profile_id):
        return
    if session_runtime.enabled():
        with session_runtime.profile_guard(profile_id):
            profile_data.assert_active(profile_id)
            flush_required(profile_id)
        return
    with profile_guard(profile_id):
        profile_data.assert_active(profile_id)
        with profile_lock:
            locks = [lock for session, lock in sessions.values() if session.profile_id == profile_id]
        acquired = []
        try:
            for lock in locks:
                lock.acquire()
                acquired.append(lock)
            flush_required(profile_id)
        finally:
            for lock in reversed(acquired):
                lock.release()


def load_shared(sid: str) -> Session:
    s = brains.resume(sid, time.time() - SESSION_LIFE)
    if not s:
        raise HTTPException(404, "This session has expired. Please start again.")
    # Status and initial session lookup are reads. Waiting on the lesson guard
    # here would hide an in-flight turn from SessionLock's nonblocking acquire.
    profile_data.assert_active(s.profile_id)
    with closing(memory.connect()) as db:
        bot = db.execute("SELECT bot_name FROM bots WHERE profile_id=?", (s.profile_id,)).fetchone()
    if bot:
        s.bot_name = bot["bot_name"]
    else:
        # Older saved lessons may predate the bot table. Creation must still
        # coordinate with deletion and any in-flight transition.
        with session_runtime.profile_guard(s.profile_id, wait=False):
            profile_data.assert_active(s.profile_id)
            s.bot_name = memory.ensure_bot(s.profile_id, s.bot_name)["bot_name"]
    return s


def find(sid: str):
    if session_runtime.enabled():
        s = load_shared(sid)
        return s, session_runtime.SessionLock(s, load_shared)
    with profile_lock:
        entry = sessions.get(sid)
    s = entry[0] if entry else brains.resume(sid, time.time() - SESSION_LIFE)
    if not s:
        raise HTTPException(404, "This session has expired. Please start again.")
    with profile_guard(s.profile_id):
        profile_data.assert_active(s.profile_id)
        with profile_lock:
            if sid not in sessions:
                if entry or len(sessions) >= MAX_SESSIONS:
                    raise HTTPException(404, "This session has expired. Please start again.")
                if s.state in ("preparing", "examining"):
                    s.failed_step = s.state
                    s.state = "error"
                    s.error = "This step was interrupted when the server restarted. Please try again."
                    brains.save(s)
                sessions[sid] = (s, threading.Lock())
            s, lock = sessions[sid]
        s.bot_name = memory.ensure_bot(s.profile_id, s.bot_name)["bot_name"]
    return s, lock


def retire_brain(brain_id: str) -> None:
    """Remove a closed brain's active session after any in-flight turn finishes."""
    s = brains.load(brain_id)
    if not s:
        return
    with profile_guard(s.profile_id):
        try:
            profile_data.assert_active(s.profile_id)
        except HTTPException as exc:
            if exc.status_code == 410:
                return
            raise
        if session_runtime.enabled():
            flush_required(s.profile_id)
            brains.mark_closed(brain_id)
            return
        with profile_lock:
            entries = [(sid, lock) for sid, (session, lock) in sessions.items() if session.brain_id == brain_id]
        for sid, lock in entries:
            with lock:
                flush_required(s.profile_id)
                with profile_lock:
                    sessions.pop(sid, None)
            return
        flush_required(s.profile_id)


def retire_profile(profile_id: str) -> None:
    for brain_id in brains.open_ids(profile_id):
        retire_brain(brain_id)
        brains.mark_closed(brain_id)
    flush_required(profile_id)


def retire_for_deletion(profile_id: str) -> None:
    """Discard pending lesson work while the caller holds the profile guard."""
    if session_runtime.enabled():
        # Shared lesson transitions already hold the same cross-worker guard.
        return
    with profile_lock:
        entries = [(sid, lock) for sid, (session, lock) in sessions.items() if session.profile_id == profile_id]
    for sid, lock in entries:
        with lock:
            with profile_lock:
                sessions.pop(sid, None)


def ensure_active(s: Session) -> None:
    if session_runtime.enabled():
        # The shared SessionLock already reloaded the open session under its guard.
        flush_required(s.profile_id)
        return
    if s.id not in sessions:
        raise HTTPException(404, "This lesson has been closed.")
    flush_required(s.profile_id)


def tidy() -> None:
    with profile_lock:
        entries = list(sessions.values())
    for s, _ in entries:
        if s.created < time.time() - SESSION_LIFE:
            retire_brain(s.brain_id)
            brains.mark_closed(s.brain_id)
    with hits_lock:
        for key in [k for k, q in hits.items() if not q or q[-1] < time.time() - 3600]:
            del hits[key]


def read_png(data_url: str) -> str:
    prefix = "data:image/png;base64,"
    try:
        if not data_url.startswith(prefix):
            raise ValueError
        raw = base64.b64decode(data_url[len(prefix):], validate=True)
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError
        width, height = struct.unpack(">II", raw[16:24])
    except (ValueError, binascii.Error, struct.error):
        raise HTTPException(400, "That drawing couldn't be read. Please try again.") from None
    if len(raw) > MAX_DRAWING or max(width, height) > 2048:
        raise HTTPException(413, "That drawing is too large. Try a simpler one.")
    return data_url


def run_step(s: Session, step: str, work) -> None:
    """Run a slow step in the background and record any failure on the session."""
    if session_runtime.enabled():
        lock = session_runtime.SessionLock(s, load_shared)
        try:
            lock.acquire(blocking=False)
        except HTTPException as exc:
            if exc.status_code in (404, 409, 410, 503):
                return
            raise
        try:
            if s.state != step:
                return
            finish_step(s, step, work)
        finally:
            lock.release()
        return
    entry = sessions.get(s.id)
    if not entry:
        return
    with entry[1]:
        if s.id not in sessions:
            return
        finish_step(s, step, work)


def finish_step(s: Session, step: str, work) -> None:
    try:
        work(llm, s)
        s.error = s.failed_step = None
    except LLMError as e:
        s.state, s.error, s.failed_step = "error", str(e), step
    except Exception:
        log.exception("step %s failed", step)
        s.state, s.error, s.failed_step = "error", "Something went wrong. Please try again.", step
    brains.save(s)


def recover_step(sid: str, step: str) -> None:
    """Resume a persisted background step after a worker interruption."""
    try:
        s = load_shared(sid)
    except HTTPException as exc:
        if exc.status_code in (404, 410):
            return
        raise

    def work(model, session):
        if step == "preparing":
            previous = brains.previous_exams(session.profile_id, session.topic, session.subject, session.level, bounded=True)
            engine.prepare(model, session, previous)
        else:
            engine.finish(model, session)

    run_step(s, step, work)


def cleanup_shared() -> None:
    """Retire old persisted sessions once any in-flight work has finished."""
    cutoff = time.time() - SESSION_LIFE
    for brain_id, profile_id in session_runtime.expired_candidates(cutoff):
        try:
            with session_runtime.profile_guard(profile_id, wait=False):
                s = brains.load(brain_id, profile_id)
                if s and s.created < cutoff:
                    flush_required(profile_id)
                    brains.mark_closed(brain_id)
        except HTTPException as exc:
            if exc.status_code not in (409, 503):
                raise


# ---------- routes ----------
@app.get("/api/health")
def health():
    return {"ok": True, "live": llm.available}


@app.get("/api/ready")
def ready():
    """Check the local data stores without making an AI request."""
    try:
        for connect in (memory.connect, brains.connect, curriculum._connect):
            with closing(connect()) as db:
                db.execute("SELECT 1").fetchone()
        if dsn := os.getenv("LEARNER_DATABASE_URL"):
            PostgresLedger(dsn, os.getenv("SPEND_PATH", str(ROOT / ".spend.json"))).total("live")
    except Exception:
        log.exception("Data stores are not ready")
        raise HTTPException(503, "Data stores are temporarily unavailable.") from None
    return {"ready": True}


@app.post("/api/sessions", status_code=202)
def create(body: NewSession, request: Request, tasks: BackgroundTasks):
    tidy()
    topic = " ".join(body.topic.split())
    if len(topic) < 3:
        raise HTTPException(400, "Please type a topic to teach.")
    if not llm.available:
        raise HTTPException(503, "Live teaching is unavailable. Configure Gemini or try again later.")
    limit(request, "session", SESSIONS_PER_HOUR, 3600, "You've started several sessions this hour. Please come back later.")
    profile_id = str(body.profile_id)
    with profile_guard(profile_id):
        profile_data.assert_active(profile_id)
        pilot_trial.require_available(profile_id, body.teaching_minutes)
        with profile_lock:
            count = session_runtime.active_count(time.time() - SESSION_LIFE, MAX_SESSIONS) if session_runtime.enabled() else len(sessions)
        if count >= MAX_SESSIONS:
            raise HTTPException(503, "Pip has too many teachers right now. Please try again soon.")
        subject = body.subject or "other"
        match = curriculum.lookup(topic, subject, body.level)
        if match:
            subject = match["subject"]
        bot = memory.ensure_bot(profile_id)
        retire_profile(profile_id)
        restored = memory.restore(bot["bot_id"], match["topic"] if match else topic, subject, body.level)
        notebook = restored["notebook"] if restored else []
        messages = restored["messages"] if restored else []
        s = Session(topic=topic, profile_id=profile_id, bot_id=bot["bot_id"], bot_name=bot["bot_name"], level=body.level,
                    subject=subject, teaching_minutes=body.teaching_minutes, notebook=notebook, messages=messages,
                    round_start_messages=len(messages), practice_mode=body.practice_mode)
        if body.practice_mode == "quick":
            s.quick_scope = CurriculumMatch.model_validate(match) if match else None
            s.state = "teaching"
        if not session_runtime.enabled():
            with profile_lock:
                sessions[s.id] = (s, threading.Lock())
        brains.save(s)
        if body.practice_mode == "quick":
            return views.public(s)
        previous = brains.previous_exams(profile_id, topic, subject, body.level, bounded=True)
        tasks.add_task(run_step, s, "preparing", lambda model, session: engine.prepare(model, session, previous))
        return views.public(s)


@app.get("/api/sessions/{sid}")
def status(sid: str):
    return views.public(find(sid)[0])


@app.post("/api/sessions/{sid}/begin")
def begin(sid: str):
    s, lock = find(sid)
    with lock:
        ensure_active(s)
        if s.state != "teaching":
            raise HTTPException(409, "This lesson isn't ready to start.")
        if s.teaching_started_at is None:
            pilot_trial.start(s.profile_id, s.id, s.teaching_minutes)
            s.teaching_started_at = time.time()
            s.teaching_deadline = s.teaching_started_at + s.teaching_minutes * 60
            brains.save(s)
        return views.public(s)


@app.post("/api/sessions/{sid}/messages")
def message(sid: str, body: NewMessage, request: Request):
    s, lock = find(sid)
    limit(request, "message", MESSAGES_PER_10_MIN, 600, "That's a lot of messages. Please wait a few minutes.")
    turn_id = str(body.turn_id) if body.turn_id else None
    payload_hash = turn_persistence.fingerprint(body.text, body.drawing_png, body.drawing_action, body.drawing_description) if turn_id else None
    if turn_id:
        saved = turn_persistence.receipt(sid, turn_id, payload_hash)
        if saved:
            return saved
    sync_profile(s.profile_id)
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Pip is still thinking about your last message.")
    try:
        if turn_id:
            saved = turn_persistence.receipt(sid, turn_id, payload_hash)
            if saved:
                return saved
        ensure_active(s)
        if s.state != "teaching":
            raise HTTPException(409, "Pip isn't in a lesson right now.")
        if s.teaching_deadline is None:
            raise HTTPException(409, "Start teaching before sending a message.")
        if time.time() >= s.teaching_deadline and body.drawing_action != "cancel":
            raise HTTPException(409, "Teaching time has ended. You can now start the exam.")
        if views.public(s)["turns_left"] <= 0 and body.drawing_action != "cancel":
            raise HTTPException(409, "That's the last message for this lesson. Time for the exam!")
        draft = s.model_copy(deep=True)
        if body.drawing_action:
            pending = draft.pending_drawing
            if not pending:
                raise HTTPException(409, "There is no drawing waiting for confirmation.")
            if body.drawing_action == "cancel":
                draft.pending_drawing = None
            else:
                description = (body.drawing_description or "").strip()
                if not description:
                    raise HTTPException(400, "Describe the drawing before confirming it.")
                topic = s.exam.curriculum.topic if s.exam and s.exam.curriculum else s.topic
                recalled = memory.recall(s.bot_id, topic, s.subject, s.level)
                engine.teach(llm, draft, pending.text, pending.image, recalled=recalled,
                             confirmed_description=description)
        else:
            if draft.pending_drawing:
                raise HTTPException(409, "Confirm or cancel the drawing first.")
            text = body.text.strip()
            image = read_png(body.drawing_png) if body.drawing_png else None
            if not text and not image:
                raise HTTPException(400, "Type something or draw a picture first.")
            topic = s.exam.curriculum.topic if s.exam and s.exam.curriculum else s.topic
            recalled = memory.recall(s.bot_id, topic, s.subject, s.level)
            engine.teach(llm, draft, text, image, recalled=recalled)
        changed = len(draft.messages) > len(s.messages)
        try:
            brains.save(draft, queue_memory=changed,
                        receipt=(turn_id, payload_hash, s.created + SESSION_LIFE) if turn_id else None)
        except Exception:
            # A connection can fail after COMMIT reached the database. Check the
            # durable snapshot before reporting a failure and inviting a retry.
            try:
                committed = brains.load(draft.brain_id, draft.profile_id)
            except Exception:
                committed = None
            if not committed or committed.model_dump() != draft.model_dump():
                raise
            log.warning("Teaching commit succeeded despite a save error")
        # Publish to the in-process SQLite session only after the durable commit.
        for name in type(draft).model_fields:
            setattr(s, name, getattr(draft, name))
        if changed:
            turn_persistence.wake_worker()
        return views.public(s)
    except LLMError as e:
        raise HTTPException(503, str(e)) from e
    finally:
        lock.release()


@app.post("/api/sessions/{sid}/exam", status_code=202)
def exam(sid: str, tasks: BackgroundTasks):
    s, lock = find(sid)
    sync_profile(s.profile_id)
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Pip is still thinking about your last message.")
    try:
        ensure_active(s)
        if s.practice_mode != "exam":
            raise HTTPException(409, "Use the quick recall check for this lesson.")
        retry = s.state == "error" and s.failed_step == "examining"
        if s.state != "teaching" and not retry:
            raise HTTPException(409, "Pip can't sit the exam right now.")
        if s.teaching_deadline is None:
            raise HTTPException(409, "Start teaching before starting the exam.")
        if s.pending_drawing and time.time() < s.teaching_deadline:
            raise HTTPException(409, "Confirm or cancel the drawing first.")
        s.pending_drawing = None
        s.state, s.error = "examining", None
        tasks.add_task(run_step, s, "examining", engine.finish)
        brains.save(s)
        return views.public(s)
    finally:
        lock.release()


@app.post("/api/sessions/{sid}/quick-check")
def quick_check(sid: str):
    s, lock = find(sid)
    sync_profile(s.profile_id)
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Pip is still thinking about your last message.")
    try:
        ensure_active(s)
        if s.practice_mode != "quick" or s.state != "teaching" or s.teaching_started_at is None:
            raise HTTPException(409, "This lesson is not ready for quick recall.")
        if not any(m.role == "teacher" for m in s.messages[s.round_start_messages:]):
            raise HTTPException(409, "Teach at least one idea before starting recall.")
        if s.pending_drawing and s.teaching_deadline and time.time() < s.teaching_deadline:
            raise HTTPException(409, "Confirm or cancel the drawing first.")
        s.pending_drawing = None
        s.state = "reflecting"
        brains.save(s)
        return views.public(s)
    finally:
        lock.release()


@app.post("/api/sessions/{sid}/quick-reflection")
def quick_reflection(sid: str, body: Reflection):
    s, lock = find(sid)
    with lock:
        ensure_active(s)
        if s.practice_mode != "quick" or s.state != "reflecting":
            raise HTTPException(409, "This lesson is not waiting for a reflection.")
        s.reflection = body.text.strip()
        s.state = "results"
        brains.save(s)
        return views.public(s)


@app.get("/api/sessions/{sid}/results")
def results(sid: str):
    s, _ = find(sid)
    if s.state != "results":
        raise HTTPException(409, "The results aren't ready yet.")
    return views.quick_results(s) if s.practice_mode == "quick" else views.results(s)


# ---------- safety and static files ----------
@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > MAX_BODY:
            return JSONResponse({"detail": "That's too large to send."}, 413)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api") else "no-cache"
    return response


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, __: RequestValidationError):
    return JSONResponse({"detail": "That's too long or not in the right format. Please shorten it and try again."}, 422)


@app.exception_handler(Exception)
async def crashed(_: Request, e: Exception):
    log.error("unhandled error", exc_info=e)
    return JSONResponse({"detail": "Something went wrong. Please try again."}, 500)


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


profile_data.install_route_guards(app, profile_guard, sync_profile)
