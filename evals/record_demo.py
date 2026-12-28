"""Record one real session for demo mode. Nothing is edited afterwards."""
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from app import engine
from app.llm import LLM, Spend
from app.models import Session

LESSONS = [
    ("1/2 + 1/3 is 5/6.", False),
    ("Adding the tops and the bottoms can't be right. Think about 3/4 + 1/4. That's four quarters, which makes 1 whole. Your way gives 4/8, which is only a half.", False),
    ("", True),
    ("When the bottoms are different, make them match first. Multiply the two bottoms to get the new bottom, and multiply each top by the other fraction's bottom. Then add the tops and keep the new bottom.", False),
]
llm = LLM(Spend("dev", 1.50, str(ROOT / ".spend.json")))
s = Session(topic="Adding fractions", featured="fractions")
engine.prepare(llm, s)
start, steps = s.model_dump(), []
png = "data:image/png;base64," + base64.b64encode((ROOT / "static" / "demo-drawing.png").read_bytes()).decode()
for text, drawing in LESSONS:
    engine.teach(llm, s, text, png if drawing else None)
    steps.append({"messages": [m.model_dump() for m in s.messages[-2:]], "notebook": [b.model_dump() for b in s.notebook]})
    print("PIP:", s.messages[-1].face, s.messages[-1].text)
engine.finish(llm, s)
print(s.before.score, "->", s.after.score, [(m.answer, m.score, m.feedback) for m in s.after.marks], s.after.corrections)
(ROOT / "app/data/demo_fractions.json").write_text(
    json.dumps({"start": start, "lessons": steps, "after": s.after.model_dump()}, ensure_ascii=False, indent=1), encoding="utf-8")
