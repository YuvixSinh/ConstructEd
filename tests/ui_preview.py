"""Isolated quick-lesson model for the browser smoke test only."""
import os
import json
import re
import tempfile
from pathlib import Path

_folder = tempfile.TemporaryDirectory(prefix="get-it-ui-")
os.environ["LEARNER_DATABASE_URL"] = ""
for _name in ("MEMORY_DB", "BRAINS_DB", "CURRICULUM_DB", "SPEND_PATH"):
    os.environ[_name] = str(Path(_folder.name) / (_name + ".sqlite3"))
os.environ.update({"PILOT_COHORT": "ui-preview", "PILOT_PRICE_PENCE": "400",
    "PILOT_OFFER_DESCRIPTION": "One month of guided pilot participation.",
    "PILOT_PAYMENT_LINK": "https://buy.stripe.com/test_example",
    "PILOT_TERMS_URL": "https://example.org/pilot-terms", "PILOT_SUPPORT_EMAIL": "help@example.org"})

from app import main
from app.learner_checks import CheckOutput
from app.models import ProposedChange, TeachingTurnOut


class PreviewModel:
    available = True

    def __init__(self):
        from tests.test_engine import FakeLLM
        self.exam_model = FakeLLM()

    def call(self, role, instructions, content, schema, image=None):
        if role == "teaching_turn" and image:
            return TeachingTurnOut(reply="Could you explain the label?", drawing_description="The label may be 3 or 8.",
                                   drawing_needs_confirmation=True, drawing_focus=[0.25, 0.25, 0.75, 0.75], changes=[])
        confirmed = re.search(r"<confirmed_drawing_description>\n(.*?)\n</confirmed_drawing_description>", content, re.S)
        if role == "teaching_turn" and confirmed:
            text = confirmed.group(1)
            return TeachingTurnOut(reply="Could you give me an example?", drawing_description=None, drawing_needs_confirmation=False,
                                   changes=[ProposedChange(op="add", belief_id=None, new_text=text,
                                                           evidence_type="reason", quote=text)])
        if role == "outcome_draft":
            return schema(questions=[{"prompt": f"Original curriculum question {i + 1}?",
                                      "options": ["Correct", "Other", "Another"],
                                      "correct_index": 0, "explanation": "Explanation."} for i in range(9)])
        if role == "outcome_verify":
            return schema(answers=[{"correct_index": 0, "ambiguous": False} for _ in range(9)])
        if role == "study_guide":
            if json.loads(content)["topic"] == "Plant transport":
                return schema.model_validate({
                    "title": "Plant transport",
                    "sections": [
                        {"heading": "Xylem", "points": ["Xylem carries water and mineral ions."]},
                        {"heading": "Phloem", "points": ["Phloem transports dissolved sugars."]},
                    ],
                    "worked_example": {"question": "Which tissue carries water?", "steps": ["Identify the tissue."],
                                       "answer": "Xylem carries water and mineral ions."},
                    "common_mistake": {"mistake": "Phloem carries water upwards only.",
                                       "correction": "Xylem carries water; phloem transports sugars."},
                })
            return schema.model_validate({
                "title": "Photosynthesis",
                "sections": [
                    {"heading": "Inputs", "points": ["Plants use light, water and carbon dioxide."]},
                    {"heading": "Products", "points": ["Photosynthesis produces glucose and oxygen."]},
                ],
                "worked_example": {"question": "Why does a plant need light?", "steps": ["Identify the energy source."],
                                   "answer": "Light supplies energy for photosynthesis."},
                "common_mistake": {"mistake": "Plants get their food from soil.",
                                   "correction": "Plants make glucose by photosynthesis."},
            })
        if role == "learner_check":
            return CheckOutput(questions=[{"question": f"Practice question {i + 1}?",
                "options": ["First", "Second", "Third", "Fourth"], "correct_option": i % 4,
                "quote": content[:min(100, len(content))]} for i in range(5)])
        match = re.search(r"<teacher_message>\n(.*?)\n</teacher_message>", content, re.S)
        text = match.group(1) if match else "A denominator names equal parts."
        if role == "updater":
            from app.models import UpdaterOut
            return UpdaterOut(drawing_description=None, changes=[
                ProposedChange(op="add", belief_id=None, new_text=text, evidence_type="reason", quote=text)])
        if role != "teaching_turn":
            return self.exam_model.call(role, instructions, content, schema, image)
        return TeachingTurnOut(reply="Could you give me an example?", drawing_description=None, drawing_needs_confirmation=False,
                               changes=[ProposedChange(op="add", belief_id=None, new_text=text,
                                                       evidence_type="reason", quote=text)])


main.llm = PreviewModel()
app = main.app
