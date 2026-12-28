"""Topic memory links taught ideas and preserves legacy evidence references."""
from app import brains, memory
from app.models import Belief, Change, Message, Session


def lesson(bot_id, profile, sentences, topic="Fractions"):
    text = "; ".join(sentences)
    beliefs = []
    for i, sentence in enumerate(sentences, 1):
        change = Change(message_id="m1", op="add", after=sentence,
                        evidence_type="reason", quote=sentence)
        beliefs.append(Belief(id=f"b{i}", text=sentence, origin="taught",
                              source_message_id="m1", history=[change]))
    return Session(bot_id=bot_id, profile_id=profile, bot_name="Nova", topic=topic,
                   subject="maths", level="standard", notebook=beliefs,
                   messages=[Message(id="m1", role="teacher", text=text)])


def test_graph_links_and_retrieves_related_taught_ideas():
    bot = memory.ensure_bot("profile-one", "Nova")
    same = memory.ensure_bot("profile-one", "Different")
    assert same == bot and bot["bot_name"] == "Nova"
    other = memory.ensure_bot("profile-two", "Orbit")
    assert other["bot_id"] != bot["bot_id"]
    session = lesson(bot["bot_id"], "profile-one", [
        "Denominators represent equal parts", "Common multiples align units",
    ])
    memory.remember(session)
    graph = memory.graph(bot["bot_id"])
    assert len(graph["nodes"]) == 2 and len(graph["edges"]) == 1
    ids = {node["id"] for node in graph["nodes"]}
    edge = graph["edges"][0]
    assert {edge["source"], edge["target"]} == ids and 0 < edge["weight"] <= 1
    related = memory.recall(bot["bot_id"], "Denominators", "maths", "standard")
    assert {item["text"] for item in related} == {b.text for b in session.notebook}
    assert all(item["weight"] > 0 for item in related)
    assert memory.restore(bot["bot_id"], "Adding fractions", "maths", "standard") is not None
    assert memory.restore(bot["bot_id"], "Fractions", "maths", "challenge") is None
    assert memory.restore(bot["bot_id"], "Photosynthesis", "biology", "standard") is None
    assert memory.graph(other["bot_id"]) == {"nodes": [], "edges": []}


def test_legacy_lessons_merge_without_losing_evidence_references():
    first = lesson("old-bot", "legacy-profile", ["Denominators name equal parts"])
    second = lesson("old-bot", "legacy-profile", ["Common multiples align units"])
    brains.save(first)
    brains.save(second)
    bot = memory.ensure_bot("legacy-profile", "Ignored")
    restored = memory.restore(bot["bot_id"], "Fractions", "maths", "standard")
    assert bot["bot_name"] == "Nova"
    assert len(restored["notebook"]) == 2 and len(restored["messages"]) == 2
    assert len({b.id for b in restored["notebook"]}) == 2
    messages = {m.id for m in restored["messages"]}
    assert len(messages) == 2
    assert all(b.source_message_id in messages for b in restored["notebook"])
    assert all(h.message_id in messages for b in restored["notebook"] for h in b.history)
    assert memory.ensure_bot("legacy-profile", "Ignored") == bot
    assert len(memory.restore(bot["bot_id"], "Fractions", "maths", "standard")["notebook"]) == 2
