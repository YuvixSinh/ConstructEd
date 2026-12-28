"""Demo mode: plays back one real recorded session, so the app works without the API."""
from __future__ import annotations

import json

from .engine import DATA, load_featured
from .models import Message, Session

_FILE = DATA / "demo_fractions.json"


def _load() -> dict:
    return json.loads(_FILE.read_text(encoding="utf-8"))


def available() -> bool:
    return _FILE.exists()


def start() -> Session:
    return Session(**{**_load()["start"], "mode": "demo"})


def new_session() -> Session:
    s = start()
    fresh = Session(topic=s.topic, featured=s.featured, mode="demo", level="standard", subject="maths")
    fresh.exam, fresh.notebook, fresh.before, fresh.state = s.exam, s.notebook, s.before, "teaching"
    fresh.exam.covers = load_featured("fractions")[0].covers  # added after the lesson was recorded
    return fresh


def next_lesson(s: Session) -> dict | None:
    """The saved lesson that the teaching screen should offer next."""
    lessons = _load()["lessons"]
    done = sum(m.role == "teacher" for m in s.messages)
    if done >= len(lessons):
        return None
    m = lessons[done]["messages"][0]
    return {"text": m["text"], "drawing": "/static/demo-drawing.png" if m["has_drawing"] else None,
            "number": done + 1, "total": len(lessons)}


def teach(s: Session) -> Message:
    step = _load()["lessons"][sum(m.role == "teacher" for m in s.messages)]
    s.messages += [Message(**m) for m in step["messages"]]
    s.notebook = Session(topic="", notebook=step["notebook"]).notebook
    return s.messages[-1]


def finish(s: Session) -> None:
    s.after = Session(topic="", after=_load()["after"]).after
    s.state = "results"
