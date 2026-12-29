from app import brains, memory
from app.models import Session
from tools.pilot_report import DAY, read_records, summarize


def test_report_only_counts_complete_observation_windows():
    def lesson(profile, at, completed=True):
        return {"profile_id": profile, "created": at, "updated_at": at + 60,
                "mode": "quick", "completed": completed}

    report = summarize([lesson("a", 0), lesson("a", 8 * DAY), lesson("b", DAY),
                        lesson("c", 18 * DAY), lesson("c", 19 * DAY, False)], 21 * DAY)
    assert report["profiles_with_lessons"] == 3
    assert report["completed_lessons"] == 4
    assert report["week_two_eligible_profiles"] == 2
    assert report["week_two_returning_profiles"] == 1
    assert report["week_two_return_rate"] == .5


def test_report_reads_deduplicated_snapshot_metadata():
    bot = memory.ensure_bot("pilot-test")
    lesson = Session(profile_id="pilot-test", bot_id=bot["bot_id"], topic="Fractions", state="results",
                     practice_mode="quick")
    brains.save(lesson)
    records = read_records(brains.DB_PATH)
    assert len(records) == 1
    assert records[0]["completed"] and records[0]["mode"] == "quick"
