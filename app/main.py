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
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parents[1]
load_dotenv(ROOT / ".env")

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import demo, engine, views
from .llm import LLM, LLMError, Spend
from .models import Level, Session, Subject

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("gotit")

SESSIONS_PER_HOUR = int(os.getenv("SESSIONS_PER_HOUR", "5"))
MESSAGES_PER_10_MIN = 40
MAX_DRAWING = 400_000
MAX_BODY = 700_000
SESSION_LIFE = 2 * 3600
MAX_SESSIONS = 300

app = FastAPI(title="Got It!", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)
llm = LLM(Spend("live", float(os.getenv("LIVE_BUDGET_USD", "2.50")), str(ROOT / ".spend.json")))
sessions: dict[str, tuple[Session, threading.Lock]] = {}
hits: dict[str, deque] = defaultdict(deque)
hits_lock = threading.Lock()


class NewSession(BaseModel):
    topic: str = Field("", max_length=80)
    featured: str | None = Field(None, max_length=20)
    mode: str = Field("live", pattern="^(live|demo)$")
    bot_name: str = Field("Pip", min_length=1, max_length=24, pattern=r"^[\w '\-]+$")
    level: Level = "standard"
    subject: Subject | None = None

    @field_validator("bot_name", mode="before")
    @classmethod
    def trim_name(cls, value):
        return value.strip() if isinstance(value, str) else value


class NewMessage(BaseModel):
    text: str = Field("", max_length=600)
    drawing_png: str | None = Field(None, max_length=600_000)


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


def find(sid: str) -> tuple[Session, threading.Lock]:
    if sid not in sessions:
        raise HTTPException(404, "This session has expired. Please start again.")
    return sessions[sid]


def tidy() -> None:
    for sid in [k for k, (s, _) in list(sessions.items()) if s.created < time.time() - SESSION_LIFE]:
        sessions.pop(sid, None)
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
    try:
        work(llm, s)
        s.error = s.failed_step = None
    except LLMError as e:
        s.state, s.error, s.failed_step = "error", str(e), step
    except Exception:
        log.exception("step %s failed", step)
        s.state, s.error, s.failed_step = "error", "Something went wrong. Please try again.", step


# ---------- routes ----------
@app.get("/api/health")
def health():
    return {"ok": True, "live": llm.available, "demo": demo.available()}


@app.post("/api/sessions", status_code=202)
def create(body: NewSession, request: Request, tasks: BackgroundTasks):
    tidy()
    if len(sessions) >= MAX_SESSIONS:
        raise HTTPException(503, "Pip has too many teachers right now. Please try again soon.")
    if body.mode == "demo":
        limit(request, "demo", 60, 3600, "Too many demos started. Please wait a little.")
        s = demo.new_session()
        s.bot_name = body.bot_name
    else:
        topic = " ".join(body.topic.split())
        if body.featured is not None and body.featured not in engine.FEATURED:
            raise HTTPException(400, "Please choose one of the topics shown.")
        if body.featured is None and len(topic) < 3:
            raise HTTPException(400, "Please type a topic to teach.")
        if not llm.available:
            raise HTTPException(503, "Live mode is unavailable right now. You can still try the demo.")
        limit(request, "session", SESSIONS_PER_HOUR, 3600, "You've started several sessions this hour. Please try the demo, or come back later.")
        subject = body.subject or {"fractions": "maths", "forces": "science"}.get(body.featured, "other")
        s = Session(topic=engine.FEATURED.get(body.featured, topic), featured=body.featured,
                    bot_name=body.bot_name, level=body.level, subject=subject)
        tasks.add_task(run_step, s, "preparing", engine.prepare)
    sessions[s.id] = (s, threading.Lock())
    return views.public(s)


@app.get("/api/sessions/{sid}")
def status(sid: str):
    return views.public(find(sid)[0])


@app.post("/api/sessions/{sid}/messages")
def message(sid: str, body: NewMessage, request: Request):
    s, lock = find(sid)
    limit(request, "message", MESSAGES_PER_10_MIN, 600, "That's a lot of messages. Please wait a few minutes.")
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Pip is still thinking about your last message.")
    try:
        if s.state != "teaching":
            raise HTTPException(409, "Pip isn't in a lesson right now.")
        if s.mode == "demo":
            if demo.next_lesson(s) is None:
                raise HTTPException(409, "That's the end of the demo lesson. Pip is ready for the exam.")
            demo.teach(s)
        else:
            if views.public(s)["turns_left"] <= 0:
                raise HTTPException(409, "That's the last message for this lesson. Time for the exam!")
            text = body.text.strip()
            image = read_png(body.drawing_png) if body.drawing_png else None
            if not text and not image:
                raise HTTPException(400, "Type something or draw a picture first.")
            engine.teach(llm, s, text, image)
        return views.public(s)
    except LLMError as e:
        raise HTTPException(503, str(e)) from e
    finally:
        lock.release()


@app.post("/api/sessions/{sid}/exam", status_code=202)
def exam(sid: str, tasks: BackgroundTasks):
    s, lock = find(sid)
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Pip is still thinking about your last message.")
    try:
        retry = s.state == "error" and s.failed_step == "examining"
        if s.state != "teaching" and not retry:
            raise HTTPException(409, "Pip can't sit the exam right now.")
        if s.mode == "demo":
            if demo.next_lesson(s) is not None:
                raise HTTPException(409, "Finish the demo lesson first.")
            demo.finish(s)
        else:
            s.state, s.error = "examining", None
            tasks.add_task(run_step, s, "examining", engine.finish)
        return views.public(s)
    finally:
        lock.release()


@app.get("/api/sessions/{sid}/results")
def results(sid: str):
    s, _ = find(sid)
    if s.state != "results":
        raise HTTPException(409, "The results aren't ready yet.")
    return views.results(s)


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
