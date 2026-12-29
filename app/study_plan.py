"""Local exam revision plans based on the learner's saved review schedule."""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, time, timedelta, timezone
import json

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .models import Subject

router = APIRouter()
MAX_HORIZON_DAYS = 365


class PlanSettings(BaseModel):
    exam_date: date
    daily_minutes: int = Field(ge=5, le=120)
    subject: Subject | None = None


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS study_plan_settings (
            profile_id TEXT PRIMARY KEY, exam_date TEXT NOT NULL,
            daily_minutes INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS study_plan_focus (
            profile_id TEXT PRIMARY KEY, subject TEXT NOT NULL
        );
    """)


def _day(timestamp: float) -> date:
    """Review timestamps use UTC calendar dates for consistent scheduling."""
    return datetime.fromtimestamp(timestamp, timezone.utc).date()


def schedule(settings: PlanSettings | None, today: date, rows: list[dict]) -> dict:
    """Place each due activity once before the exam, within the daily budget."""
    result = {"settings": settings.model_dump(mode="json", exclude_none=True) if settings else None,
              "today": today.isoformat(), "days": [], "unscheduled_count": 0}
    if not settings or settings.exam_date <= today:
        return result
    end = min(settings.exam_date, today + timedelta(days=MAX_HORIZON_DAYS))
    days = {}
    used = {}
    next_available = {}
    # Oldest due first, with more difficult topics breaking ties.
    for row in sorted(rows, key=lambda r: (r["due_at"], -r["lapses"], r["topic_key"])):
        due = _day(row["due_at"])
        if due >= end:
            continue
        duration = row.get("minutes") or (10 if row["lapses"] or not row["repetitions"] else 5)
        minutes = min(settings.daily_minutes, duration)
        # Due dates are sorted. Once a day cannot fit this duration, later
        # items of the same duration never need to scan it again.
        day = max(today, due, next_available.get(minutes, today))
        while day < end and used.get(day, 0) + minutes > settings.daily_minutes:
            day += timedelta(days=1)
        next_available[minutes] = day
        if day >= end:
            result["unscheduled_count"] += 1
            continue
        reason = "overdue" if due < today else "due" if due == today else "upcoming"
        item = {key: row[key] for key in ("topic_key", "topic", "subject", "level", "due_at")}
        if row.get("kind") == "outcome":
            item.update(kind="outcome", topic_id=row["topic_id"])
        elif row.get("kind") == "belief":
            item.update(kind="belief", belief_id=row["belief_id"], attempt_id=row["attempt_id"])
        item.update(minutes=minutes, reason=reason)
        days.setdefault(day, []).append(item)
        used[day] = used.get(day, 0) + minutes
    result["days"] = [{"date": day.isoformat(), "items": days[day]} for day in sorted(days)]
    return result


def _read(profile_id: str, today: date) -> dict:
    from . import belief_evidence, memory, outcome_bank, outcome_checks

    with closing(memory.connect()) as db:
        saved = db.execute("""SELECT s.exam_date, s.daily_minutes, f.subject FROM study_plan_settings s
            LEFT JOIN study_plan_focus f ON f.profile_id=s.profile_id WHERE s.profile_id=?""",
                           (profile_id,)).fetchone()
        if not saved:
            return schedule(None, today, [])
        settings = PlanSettings.model_validate(dict(saved))
        if settings.exam_date <= today:
            return schedule(settings, today, [])
        cutoff = datetime.combine(settings.exam_date, time.min, timezone.utc).timestamp()
        focus = " AND t.subject=?" if settings.subject else ""
        params = (profile_id, cutoff, settings.subject) if settings.subject else (profile_id, cutoff)
        rows = db.execute(f"""SELECT r.topic_key, t.topic, t.subject, t.level, r.due_at,
            r.repetitions, r.lapses FROM review_schedule r
            JOIN topics t ON t.bot_id=r.bot_id AND t.topic_key=r.topic_key
            JOIN bots b ON b.bot_id=r.bot_id WHERE b.profile_id=? AND r.due_at<?{focus}""", params).fetchall()
        activities = [dict(row) for row in rows]
        # The stored waiting phase remains waiting until the follow-up is submitted.
        # Join generated scopes once rather than querying a bank for every study.
        checks = db.execute("""SELECT s.topic_id, s.immediate_at, g.scope FROM outcome_studies s
            LEFT JOIN outcome_generated_banks g ON g.id=s.topic_id
            WHERE s.profile_id=? AND s.phase='waiting' AND s.immediate_at<?""",
                            (profile_id, cutoff - outcome_checks.DELAY_SECONDS)).fetchall()
        for check in checks:
            ident = check["topic_id"]
            scope = json.loads(check["scope"]) if check["scope"] else outcome_bank.TOPICS.get(ident)
            if not scope or (settings.subject and scope["subject"] != settings.subject):
                continue
            count = 3 if ident.startswith("generated-") else outcome_bank.question_count(ident)
            activities.append({"topic_key": ident, "topic_id": ident, "kind": "outcome",
                               **{key: scope[key] for key in ("topic", "subject", "level")},
                               "due_at": check["immediate_at"] + outcome_checks.DELAY_SECONDS,
                               "minutes": 5 if count <= 3 else 10, "lapses": 0})
        for followup in belief_evidence.scheduled_followups(db, profile_id, cutoff - 0.001, settings.subject, limit=1000):
            activities.append({**followup, "kind": "belief", "minutes": 5, "lapses": 0})
    return schedule(settings, today, activities)


@router.get("/api/profiles/{profile_id}/bot/study-plan")
def get_plan(profile_id: str, today: date | None = Query(None)):
    return _read(profile_id, today or date.today())


@router.put("/api/profiles/{profile_id}/bot/study-plan")
def set_plan(profile_id: str, body: PlanSettings, today: date | None = Query(None)):
    from . import memory

    current = today or date.today()
    if not current <= body.exam_date <= current + timedelta(days=MAX_HORIZON_DAYS):
        raise HTTPException(422, "Choose an exam date within the next 365 days.")
    with memory._lock, closing(memory.connect()) as db, db:
        db.execute("""INSERT INTO study_plan_settings(profile_id, exam_date, daily_minutes)
            VALUES (?, ?, ?) ON CONFLICT(profile_id) DO UPDATE SET
            exam_date=excluded.exam_date, daily_minutes=excluded.daily_minutes""",
                   (profile_id, body.exam_date.isoformat(), body.daily_minutes))
        if body.subject:
            db.execute("""INSERT INTO study_plan_focus(profile_id, subject) VALUES (?, ?)
                ON CONFLICT(profile_id) DO UPDATE SET subject=excluded.subject""", (profile_id, body.subject))
        else:
            db.execute("DELETE FROM study_plan_focus WHERE profile_id=?", (profile_id,))
    return _read(profile_id, current)
