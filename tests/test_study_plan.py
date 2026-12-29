from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from random import Random
import json
from uuid import uuid4

from fastapi.testclient import TestClient

from app import main, memory, outcome_checks, study_plan


def timestamp(day):
    return datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()


def save_review(profile, key, day, repetitions=0, lapses=0):
    bot = memory.ensure_bot(profile)["bot_id"]
    with closing(memory.connect()) as db, db:
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (bot, key, key.title(), "maths", "standard", "{}", 0))
        db.execute("""INSERT INTO review_schedule(bot_id, topic_key, due_at, repetitions, lapses)
            VALUES (?, ?, ?, ?, ?)""", (bot, key, timestamp(day), repetitions, lapses))
    return bot


def test_empty_and_settings_persist_without_a_bot():
    profile = str(uuid4())
    url = f"/api/profiles/{profile}/bot/study-plan?today=2030-01-01"
    with TestClient(main.app) as client:
        assert client.get(url).json() == {"settings": None, "today": "2030-01-01", "days": [], "unscheduled_count": 0}
        body = {"exam_date": "2030-01-10", "daily_minutes": 15}
        response = client.put(url, json=body)
        assert response.status_code == 200
        assert response.json()["settings"] == body
        assert client.get(url).json() == response.json()
        assert client.put(url, json={**body, "daily_minutes": 4}).status_code == 422
        assert client.put(url, json={**body, "exam_date": "2029-12-31"}).status_code == 422
        assert client.put(url, json={**body, "exam_date": "2032-01-01"}).status_code == 422


def test_schedule_uses_saved_reviews_respects_budget_and_is_profile_scoped():
    profile, other = str(uuid4()), str(uuid4())
    save_review(profile, "overdue", "2029-12-31")
    save_review(profile, "due", "2030-01-01", repetitions=2)
    save_review(profile, "later", "2030-01-02", repetitions=1)
    save_review(profile, "too_late", "2030-01-03")
    save_review(other, "private", "2030-01-01")
    url = f"/api/profiles/{profile}/bot/study-plan?today=2030-01-01"
    with TestClient(main.app) as client:
        result = client.put(url, json={"exam_date": "2030-01-03", "daily_minutes": 10}).json()
    assert [d["date"] for d in result["days"]] == ["2030-01-01", "2030-01-02"]
    items = [item for day in result["days"] for item in day["items"]]
    assert [i["topic_key"] for i in items] == ["overdue", "due", "later"]
    assert [i["reason"] for i in items] == ["overdue", "due", "upcoming"]
    assert all(sum(i["minutes"] for i in d["items"]) <= 10 for d in result["days"])
    assert result["unscheduled_count"] == 0


def test_capacity_and_exam_day_are_not_overbooked():
    rows = [{"topic_key": str(i), "topic": str(i), "subject": "maths", "level": "standard",
             "due_at": timestamp("2030-01-01"), "repetitions": 0, "lapses": 0} for i in range(5)]
    settings = study_plan.PlanSettings(exam_date=date(2030, 1, 3), daily_minutes=5)
    result = study_plan.schedule(settings, date(2030, 1, 1), rows)
    assert len(result["days"]) == 2
    assert result["unscheduled_count"] == 3
    assert all(day["items"][0]["minutes"] == 5 for day in result["days"])
    assert study_plan.schedule(settings, date(2030, 1, 3), rows)["days"] == []


def test_exam_subject_focus_filters_and_can_be_cleared():
    profile = str(uuid4())
    bot = save_review(profile, "fractions", "2030-01-01")
    save_review(profile, "industrialisation", "2030-01-01")
    with closing(memory.connect()) as db, db:
        db.execute("UPDATE topics SET subject='history' WHERE bot_id=? AND topic_key=?", (bot, "industrialisation"))
    url = f"/api/profiles/{profile}/bot/study-plan?today=2030-01-01"
    settings = {"exam_date": "2030-01-03", "daily_minutes": 20}
    with TestClient(main.app) as client:
        focused = client.put(url, json={**settings, "subject": "maths"}).json()
        assert focused["settings"]["subject"] == "maths"
        assert [item["topic_key"] for day in focused["days"] for item in day["items"]] == ["fractions"]
        assert client.get(url).json() == focused
        assert client.put(url, json={**settings, "subject": "invalid"}).status_code == 422
        all_subjects = client.put(url, json=settings).json()
        assert "subject" not in all_subjects["settings"]
        assert {item["topic_key"] for day in all_subjects["days"] for item in day["items"]} == {"fractions", "industrialisation"}


def test_large_mixed_schedule_matches_first_available_day():
    random = Random(7)
    today = date(2030, 1, 1)
    settings = study_plan.PlanSettings(exam_date=today + timedelta(days=45), daily_minutes=15)
    rows = [{"topic_key": str(i), "topic": str(i), "subject": "maths", "level": "standard",
             "due_at": timestamp((today + timedelta(days=random.randrange(-10, 55))).isoformat()),
             "repetitions": random.randrange(3), "lapses": random.randrange(2)} for i in range(1000)]
    used, expected = {}, {}
    for row in sorted(rows, key=lambda r: (r["due_at"], -r["lapses"], r["topic_key"])):
        due = datetime.fromtimestamp(row["due_at"], timezone.utc).date()
        day = max(today, due)
        minutes = 10 if row["lapses"] or not row["repetitions"] else 5
        while day < settings.exam_date and used.get(day, 0) + minutes > settings.daily_minutes:
            day += timedelta(days=1)
        if day < settings.exam_date:
            used[day] = used.get(day, 0) + minutes
            expected[row["topic_key"]] = day.isoformat()
    actual = study_plan.schedule(settings, today, rows)
    assert {item["topic_key"]: day["date"] for day in actual["days"] for item in day["items"]} == expected


def test_followups_share_budget_and_respect_profile_subject_and_exam_date():
    profile, other = str(uuid4()), str(uuid4())
    save_review(profile, "fractions", "2030-01-08", repetitions=1)
    immediate = timestamp("2030-01-01")
    generated = "generated-test-plan"
    with closing(memory.connect()) as db, db:
        db.execute("INSERT INTO outcome_generated_banks (id, scope, payload, updated_at) VALUES (?, ?, ?, ?)",
                   (generated, json.dumps({"topic": "Rates", "subject": "chemistry", "level": "standard"}), "{}", immediate))
        for owner, ident, phase, at in [
            (profile, "ks3-fractions", "waiting", immediate),
            (profile, generated, "waiting", immediate),
            (profile, "maths-gcse-fractions", "complete", immediate),
            (profile, "maths-gcse-linear-equations", "waiting", immediate + 2 * 86400),
            (other, "maths-gcse-fractions", "waiting", immediate),
        ]:
            db.execute("""INSERT INTO outcome_studies
                (profile_id, topic_id, bank_version, method, form_order, phase, started_at, immediate_at)
                VALUES (?, ?, 'v1', 'get_it', '[]', ?, ?, ?)""", (owner, ident, phase, at, at))
    url = f"/api/profiles/{profile}/bot/study-plan?today=2030-01-08"
    with TestClient(main.app) as client:
        plan = client.put(url, json={"exam_date": "2030-01-10", "daily_minutes": 10}).json()
        items = [item for day in plan["days"] for item in day["items"]]
        assert {item.get("topic_id") for item in items if item.get("kind") == "outcome"} == {"ks3-fractions", generated}
        assert all(sum(item["minutes"] for item in day["items"]) <= 10 for day in plan["days"])
        assert plan["unscheduled_count"] == 0
        limited = client.put(url, json={"exam_date": "2030-01-10", "daily_minutes": 5}).json()
        assert limited["unscheduled_count"] == 1
        focused = client.put(url, json={"exam_date": "2030-01-10", "daily_minutes": 10, "subject": "maths"}).json()
        assert all(item["subject"] == "maths" for day in focused["days"] for item in day["items"])
        assert any(item.get("kind") == "outcome" for day in focused["days"] for item in day["items"])
        assert all(item["due_at"] == immediate + outcome_checks.DELAY_SECONDS for day in focused["days"]
                   for item in day["items"] if item.get("kind") == "outcome")
