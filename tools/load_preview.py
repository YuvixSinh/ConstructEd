"""Fake model for the local HTTP workload benchmark. Never deploy this app."""
import os
import re
import time

if os.getenv("GETIT_LOAD_PREVIEW") != "1":
    raise RuntimeError("Start this preview through tools.benchmark_http.")

from app import main
from app.models import ProposedChange, TeachingTurnOut


class LoadModel:
    available = True

    def call(self, role, instructions, content, schema, image=None):
        delay = float(os.getenv("GETIT_LOAD_MODEL_DELAY", "0"))
        if delay:
            time.sleep(delay)
        if role != "teaching_turn":
            raise ValueError("The load preview supports quick teaching only.")
        match = re.search(r"<teacher_message>\n(.*?)\n</teacher_message>", content, re.S)
        text = match.group(1) if match else "A fraction represents equal parts."
        return TeachingTurnOut(reply="Could you give an example?", drawing_description=None, drawing_needs_confirmation=False,
                               changes=[ProposedChange(op="add", belief_id=None, new_text=text,
                                                       evidence_type="reason", quote=text)])


main.llm = LoadModel()
app = main.app
