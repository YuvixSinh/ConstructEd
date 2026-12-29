"""Exact repeats should not create chains of equivalent notebook entries."""
from app import guards
from app.models import Belief, Change, Message, ProposedChange, Session, UpdaterOut


def proposal(op, belief_id, text=None, quote="A rule", evidence="rule"):
    return ProposedChange(op=op, belief_id=belief_id, new_text=text, evidence_type=evidence, quote=quote)


def apply(session, source, *changes):
    return guards.apply_changes(session, UpdaterOut(drawing_description=None, changes=list(changes)),
                                source, "A rule", False)


def initial():
    return Session(topic="Fractions", notebook=[Belief(id="b1", text="A fraction represents a part.", origin="taught",
        confidence="low", source_message_id="m0", history=[Change(message_id="m0", op="add",
        evidence_type="answer_only", quote="A rule", after="A fraction represents a part.")])])


def test_identical_replacements_reuse_belief_and_same_source_once():
    session = initial()
    repeat = proposal("replace", "b1", "A fraction  represents a part.")
    for _ in range(100):
        apply(session, "m1", repeat)
    assert len(session.notebook) == 1
    belief = session.notebook[0]
    assert belief.status == "active" and belief.confidence == "medium"
    assert len(belief.history) == 2
    assert belief.history[-1].op == "strengthen" and belief.history[-1].message_id == "m1"


def test_distinct_sources_are_preserved_and_confidence_saturates():
    session = initial()
    for i in range(1, 5):
        apply(session, f"m{i}", proposal("strengthen", "b1"))
    assert session.notebook[0].confidence == "high"
    assert [h.message_id for h in session.notebook[0].history] == ["m0", "m1", "m2", "m3", "m4"]


def test_replacement_links_existing_equivalent_taught_belief():
    session = initial()
    session.notebook.append(Belief(id="b2", text="A fraction can represent division.", origin="taught"))
    apply(session, "m1", proposal("replace", "b1", "A fraction can represent division."))
    old, current = session.notebook
    assert old.status == "replaced" and old.replaced_by == "b2"
    assert current.history[-1].message_id == "m1"
    assert current.history[-1].before == old.text and current.history[-1].after == current.text


def test_mathematical_differences_remain_distinct():
    session = initial()
    session.notebook[0].text = "x!"
    apply(session, "m1", proposal("replace", "b1", "x"))
    assert len(session.notebook) == 2
    assert session.notebook[0].replaced_by == "b2" and session.notebook[1].text == "x"


def test_added_beliefs_preserve_meaningful_case_and_punctuation():
    session = initial()
    session.notebook[0].text = "Co"
    apply(session, "m1", proposal("add", None, "CO"))
    apply(session, "m2", proposal("add", None, "x!"))
    apply(session, "m3", proposal("add", None, "x"))
    assert [b.text for b in session.notebook] == ["Co", "CO", "x!", "x"]


def test_repeated_identical_text_turns_keep_original_evidence_and_all_turns():
    session = initial()
    for i in range(1, 101):
        apply(session, f"m{i}", proposal("replace", "b1", session.notebook[0].text))
        session.messages.append(Message(id=f"m{i}", role="teacher", text="A rule"))
    assert len(session.notebook) == 1 and len(session.notebook[0].history) == 2
    assert session.notebook[0].history[-1].message_id == "m1"
    assert len(session.messages) == 100
    # A different explanation is retained even if its quoted excerpt is identical.
    guards.apply_changes(session, UpdaterOut(drawing_description=None, changes=[proposal("strengthen", "b1")]),
                         "m101", "A rule with a new example", False)
    assert session.notebook[0].history[-1].message_id == "m101"
