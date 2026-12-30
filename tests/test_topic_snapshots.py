"""Topic saves update changed items and keep older snapshots readable."""
import json
from contextlib import closing
from uuid import uuid4

from app import memory, revision, topic_snapshots
from app.models import Belief, Message, Session


def lesson():
    profile = str(uuid4())
    bot = memory.ensure_bot(profile)
    return Session(profile_id=profile, bot_id=bot["bot_id"], topic="Fractions", subject="maths",
                   notebook=[Belief(id="b1", text="Equal parts.", origin="taught")],
                   messages=[Message(id="m1", role="teacher", text="Equal parts.")])


def test_only_changed_parts_are_written_and_notes_are_not_requeued():
    session = lesson()
    key = memory.topic_key(session.topic, session.subject, session.level)[0]
    memory.remember(session)
    revision.process_pending(session.bot_id, key)
    with closing(memory.connect()) as db, db:
        db.executescript("""
            CREATE TABLE part_writes (kind TEXT);
            CREATE TRIGGER part_update AFTER UPDATE ON topic_snapshot_parts
            BEGIN INSERT INTO part_writes VALUES (new.kind); END;
        """)
    session.messages.append(Message(id="m2", role="pip", text="I see."))
    memory.remember(session)
    with closing(memory.connect()) as db:
        assert db.execute("SELECT COUNT(*) FROM part_writes").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM note_jobs").fetchone()[0] == 0
        manifest = db.execute("SELECT snapshot FROM topics").fetchone()[0]
        assert json.loads(manifest) == {"_topic_format": topic_snapshots.FORMAT}
    session.notebook[0].text = "Equal parts of a whole."
    memory.remember(session)
    with closing(memory.connect()) as db:
        assert [r[0] for r in db.execute("SELECT kind FROM part_writes")] == ["notebook"]
        assert db.execute("SELECT COUNT(*) FROM note_jobs").fetchone()[0] == 1
    restored = memory.restore(session.bot_id, session.topic, session.subject, session.level)
    assert restored["notebook"][0].text == session.notebook[0].text
    assert [m.id for m in restored["messages"]] == ["m1", "m2"]
    notebook = memory.restore(session.bot_id, session.topic, session.subject, session.level, notebook_only=True)
    assert notebook["notebook"] == restored["notebook"]
    assert notebook["messages"] == []


def test_legacy_inline_snapshot_is_read_and_migrated_on_next_save():
    session = lesson()
    key = memory.topic_key(session.topic, session.subject, session.level)[0]
    old = json.dumps({"notebook": [b.model_dump() for b in session.notebook],
                      "messages": [m.model_dump(exclude={"drawing_png"}) for m in session.messages]})
    with closing(memory.connect()) as db, db:
        db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (session.bot_id, key, session.topic, session.subject, session.level, old, 0))
    assert memory.restore(session.bot_id, session.topic, session.subject, session.level)["notebook"][0].id == "b1"
    memory.remember(session)
    with closing(memory.connect()) as db:
        manifest = db.execute("SELECT snapshot FROM topics").fetchone()[0]
        assert json.loads(manifest)["_topic_format"] == topic_snapshots.FORMAT
        assert db.execute("SELECT COUNT(*) FROM topic_snapshot_parts").fetchone()[0] == 2
    assert memory.restore(session.bot_id, session.topic, session.subject, session.level)["messages"][0].id == "m1"
