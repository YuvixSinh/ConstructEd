"""Isolated quick-lesson model for the browser smoke test only."""
import os
import re
import tempfile
from pathlib import Path

_folder = tempfile.TemporaryDirectory(prefix="get-it-ui-")
os.environ["LEARNER_DATABASE_URL"] = ""
for _name in ("MEMORY_DB", "BRAINS_DB", "CURRICULUM_DB", "SPEND_PATH"):
    os.environ[_name] = str(Path(_folder.name) / (_name + ".sqlite3"))

from app import main
from app.learner_checks import CheckOutput
from app.models import ProposedChange, TeachingTurnOut


class PreviewModel:
    available = True

    def call(self, role, instructions, content, schema, image=None):
        if role == "learner_check":
            return CheckOutput(questions=[{"question": f"Practice question {i + 1}?",
                "options": ["First", "Second", "Third", "Fourth"], "correct_option": i % 4,
                "quote": content[:min(100, len(content))]} for i in range(5)])
        if role != "teaching_turn":
            raise ValueError("The preview supports quick recall only.")
        match = re.search(r"<teacher_message>\n(.*?)\n</teacher_message>", content, re.S)
        text = match.group(1) if match else "A denominator names equal parts."
        return TeachingTurnOut(reply="Could you give me an example?", drawing_description=None,
                               changes=[ProposedChange(op="add", belief_id=None, new_text=text,
                                                       evidence_type="reason", quote=text)])


main.llm = PreviewModel()
app = main.app
