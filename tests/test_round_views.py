"""Lesson views preserve earlier evidence without mixing current turns."""
from app import views
from app.models import Belief, Change, Message, Session


def test_current_round_only_shows_current_messages_and_counts_turns():
    old = Message(id="m1", lesson_id="old", role="teacher", text="An earlier explanation")
    reply = Message(id="m2", lesson_id="old", role="pip", text="Why?")
    current = Message(id="m3", lesson_id="new", role="teacher", text="A new explanation")
    s = Session(brain_id="new", bot_id="bot", topic="Fractions", messages=[old, reply, current], round_start_messages=2)
    public = views.public(s)
    assert public["bot_id"] == "bot"
    assert [m["id"] for m in public["messages"]] == ["m3"]
    assert public["turns_left"] == views.MAX_TURNS - 1


def test_earlier_evidence_is_labelled_as_previous():
    change = Change(message_id="m1", op="add", after="A half is one of two equal parts", evidence_type="rule", quote="two equal parts")
    belief = Belief(id="b1", text=change.after, origin="taught", source_message_id="m1", history=[change])
    s = Session(brain_id="new", bot_id="bot", topic="Fractions", round_start_messages=2,
                messages=[Message(id="m1", lesson_id="old", role="teacher", text="two equal parts"),
                          Message(id="m2", lesson_id="old", role="pip", text="Why?")], notebook=[belief])
    source = views._source(belief, s)
    assert source["previous"] is True and source["lesson_id"] == "old" and source["number"] == 1
