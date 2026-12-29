"""Teaching context is bounded while relevant and recently corrected ideas survive."""
import json

from app import engine
from app.models import Belief, Change, ChatOut, Message, ProposedChange, Session, TeachingTurnOut, UpdaterOut
from tests.context_benchmark import measure


def test_relevant_old_ideas_recent_corrections_and_current_changes_survive():
    notebook = [Belief(id=f"b{i}", text=f"Unrelated observation number {i}.", origin="taught")
                for i in range(100)]
    notebook[0].text = "For x + 1 = 4, subtract 1 from both sides."
    notebook[1].status = "doubted"
    notebook[1].history = [Change(message_id="m99", op="doubt", evidence_type="counterexample", quote="No.")]
    chosen = engine.teaching_notebook(notebook, "Solve x + 1 = 4", {"b50"}, max_items=16, max_chars=5600)
    ids = {b["id"] for b in chosen}
    assert {"b0", "b1", "b50", "b99"} <= ids
    assert len(chosen) <= 16
    assert len(json.dumps(chosen, ensure_ascii=False, separators=(",", ":"))) <= 5600
    assert chosen == engine.teaching_notebook(notebook, "Solve x + 1 = 4", {"b50"}, max_items=16, max_chars=5600)


def test_oversized_ideas_are_marked_and_recall_does_not_repeat_notebook():
    long = "Unrelated details. " * 200 + "The denominator counts equal parts."
    chosen = engine.teaching_notebook([Belief(id="b1", text=long, origin="taught")], "denominator equal parts",
                                      max_items=16, max_chars=5600)
    assert chosen[0]["partial"] and "denominator counts equal parts" in chosen[0]["belief"]
    assert len(chosen[0]["belief"]) <= 1400
    short = [{"id": "b2", "belief": "Equal parts.", "confidence": "medium", "status": "active"}]
    assert engine._recall_context([{"text": "Equal parts.", "topic": "Fractions"},
                                   {"text": "Another idea.", "topic": "Fractions"}], short) == [
                                       {"text": "Another idea.", "topic": "Fractions"}]


def test_current_correction_is_visible_to_reply_without_repeating_full_belief():
    class Model:
        def __init__(self):
            self.chat = ""

        def call(self, role, instructions, content, schema, **kwargs):
            self.chat = content
            return TeachingTurnOut(drawing_description=None, changes=[
                    ProposedChange(op="replace", belief_id="b1", new_text="A denominator counts equal parts.",
                                   evidence_type="reason", quote="It counts equal parts")],
                                   reply="Why must the parts be equal?", drawing_needs_confirmation=False)

    s = Session(topic="Fractions", notebook=[Belief(id="b1", text="A denominator counts all parts.", origin="taught")])
    model = Model()
    engine.teach(model, s, "It counts equal parts.")
    assert s.notebook[0].status == "replaced" and s.notebook[1].status == "active"
    assert '"id":"b1"' in model.chat and "A denominator counts all parts." in model.chat
    assert model.chat.count("It counts equal parts.") == 1
    assert s.notebook[1].text == "A denominator counts equal parts."


def test_synthetic_long_lesson_uses_less_prompt_text():
    for mode in ("quick", "exam"):
        result = measure(mode)
        assert result["after_chars"] < result["before_chars"] * 0.7


def test_partial_belief_cannot_be_replaced_with_an_incomplete_version():
    class Model:
        def call(self, role, instructions, content, schema, **kwargs):
            return TeachingTurnOut(drawing_description=None, changes=[
                    ProposedChange(op="replace", belief_id="b1", new_text="A shorter rule.",
                                   evidence_type="reason", quote="A shorter rule.")],
                                   reply="Could you explain the whole rule?", drawing_needs_confirmation=False)

    text = "A detailed rule with conditions. " * 100
    s = Session(topic="Fractions", notebook=[Belief(id="b1", text=text, origin="taught")])
    engine.teach(Model(), s, "A shorter rule.")
    assert len(s.notebook) == 1 and s.notebook[0].text == text and s.notebook[0].status == "active"
    assert s.rejected_changes
