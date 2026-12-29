"""Synthetic prompt-size comparison. Run with python -m tests.context_benchmark."""
from math import ceil

from app import engine, memory_graph, prompts
from app.models import Belief, Change, ChatOut, Message, Session, TeachingTurnOut, UpdaterOut


def lesson(mode):
    notebook = [Belief(id=f"b{i}", origin="taught",
                       text=f"Observation {i} describes the relationship between quantities and their units. "
                            "The units must match before the quantities are combined.")
                for i in range(1, 151)]
    notebook[0].text = "A denominator counts equal parts in a whole."
    notebook[1].text = "To add fractions with different denominators, first find equivalent fractions."
    notebook[2].status = "doubted"
    notebook[2].history = [Change(message_id="m99", op="doubt", evidence_type="counterexample",
                                  quote="That example does not work.")]
    messages = [Message(id=f"m{i}", role="teacher" if i % 2 else "pip",
                        text=f"Explanation {i}. " + "The parts and their units must be matched carefully. " * 8)
                for i in range(1, 101)]
    return Session(topic="Adding fractions", subject="maths", practice_mode=mode, notebook=notebook, messages=messages)


def old_notebook(notebook, query):
    active = [(i, b) for i, b in enumerate(notebook) if b.status != "replaced"]
    terms = memory_graph._terms(query)
    chosen, size = [], 0
    for i, b in sorted(active, key=lambda item: (
            len(terms & memory_graph._terms(item[1].text)) / max(1, len(terms)), item[0]), reverse=True):
        if len(chosen) >= 24:
            break
        if size + len(b.text) > 10000 and chosen:
            continue
        chosen.append((i, b))
        size += len(b.text)
    return engine.notebook_view([b for _, b in sorted(chosen)])


def old_prompts(s, text, recalled):
    last = next((m.text for m in reversed(s.messages) if m.role == "pip"), "")
    notebook = old_notebook(s.notebook, f"{text} {last}")
    old_updater = prompts.UPDATER.split("\n\nThe supplied notebook may be a relevant subset.")[0] + prompts._DATA
    parts = [engine.block("notebook", notebook), engine.block("pips_last_message", last),
             engine.block("recalled_context", recalled), engine.block("teacher_message", text)]
    if s.practice_mode == "quick":
        instruction = ("Process one teaching turn. Return the proposed notebook changes and a reply in the requested "
                       "structured format. For the reply, imagine the notebook after applying your proposed changes. "
                       "Use the supplied recent conversation for continuity. Do not use outside facts in the reply."
                       "\n\nNotebook instructions\n" + old_updater + "\n\nReply instructions\n" + prompts.CHAT)
        content = "\n".join([*parts, engine.block("topic", s.topic), engine.block("subject", s.subject),
                             engine.block("study_level", engine.LEVEL_GUIDANCE[s.level]),
                             engine.block("conversation", [{"from": m.role, "text": m.text} for m in s.messages[-12:]])])
        return [instruction + content]
    conversation = [{"from": m.role, "text": m.text} for m in s.messages[-11:]]
    conversation.append({"from": "teacher", "text": text})
    chat = "\n".join([engine.block("topic", s.topic), engine.block("focus", s.topic),
                       engine.block("subject", s.subject), engine.block("study_level", engine.LEVEL_GUIDANCE[s.level]),
                       engine.block("recalled_context", recalled), engine.block("notebook", notebook),
                       engine.block("just_changed", "nothing"), engine.block("conversation", conversation)])
    return [old_updater + "\n".join(parts), prompts.CHAT + chat]


class Capture:
    def __init__(self):
        self.prompts = []

    def call(self, role, instructions, content, schema, **kwargs):
        self.prompts.append(instructions + content)
        if role == "teaching_turn":
            return TeachingTurnOut(drawing_description=None, changes=[], reply="Why?", drawing_needs_confirmation=False)
        if role == "updater":
            return UpdaterOut(drawing_description=None, changes=[])
        return ChatOut(reply="Why?")


def measure(mode):
    s = lesson(mode)
    text = "Why do fractions with different denominators need equivalent fractions before adding?"
    recalled = [{"text": f"Related example {i}: equal parts of a whole.", "topic": "Fractions", "weight": 0.8}
                for i in range(8)]
    before = old_prompts(s, text, recalled)
    model = Capture()
    engine.teach(model, s, text, recalled=recalled)
    counts = [sum(len(p) for p in group) for group in (before, model.prompts)]
    return {"before_chars": counts[0], "after_chars": counts[1],
            "before_est_tokens": ceil(counts[0] / 4), "after_est_tokens": ceil(counts[1] / 4)}


if __name__ == "__main__":
    for mode in ("quick", "exam"):
        print(mode, measure(mode))
