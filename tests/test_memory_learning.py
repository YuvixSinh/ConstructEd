"""Repeated evidence strengthens the bot's stored associations."""
from app import memory
from app.models import Change, Message
from tests.test_memory_graph import lesson


def test_co_taught_ideas_strengthen_without_duplicate_training():
    bot = memory.ensure_bot("learning-profile", "Nova")
    session = lesson(bot["bot_id"], "learning-profile", [
        "Denominators represent equal parts", "Common multiples align units",
    ])
    memory.remember(session)
    initial = memory.graph(bot["bot_id"])["edges"][0]["weight"]
    session.messages.append(Message(id="m2", role="teacher", text="Both ideas apply together."))
    for belief in session.notebook:
        belief.history.append(Change(message_id="m2", op="strengthen", evidence_type="reason",
                                     quote="Both ideas apply together."))
    memory.remember(session)
    reinforced = memory.graph(bot["bot_id"])["edges"][0]["weight"]
    assert initial < reinforced <= 1
    memory.remember(session)
    assert memory.graph(bot["bot_id"])["edges"][0]["weight"] == reinforced
