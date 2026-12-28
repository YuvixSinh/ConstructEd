"""Completed results retain the bot identity and current profile name."""
from uuid import uuid4

from app import brains, memory
from app.models import Session
from tests.fixture_exams import scored_exam, scored_sitting


def test_late_result_cannot_restore_an_old_bot_name():
    profile = str(uuid4())
    bot = memory.ensure_bot(profile, "Nova")
    session = Session(profile_id=profile, bot_id=bot["bot_id"], bot_name="Nova", topic="Fractions",
                      state="results", exam=scored_exam("Fractions"), after=scored_sitting(10))
    brains.save(session)
    memory.set_bot(profile, memory.BotName(bot_name="Orbit"))
    brains.save(session)  # an earlier lesson finishes after the rename
    row = brains.leaderboard()["entries"][0]
    assert row["bot_id"] == bot["bot_id"]
    assert row["bot_name"] == "Orbit"
    assert session.bot_name == "Orbit"
