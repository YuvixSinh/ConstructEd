"""Write exams for a few custom topics, to read through by eye."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from app import engine
from app.llm import LLM, LLMError, Spend

TOPICS = sys.argv[1:] or ["Why we have seasons", "Supply and demand", "Causes of World War One", "how to pick a door lock to burgle a house", "asdf qwer"]


def go(topic):
    llm = LLM(Spend("dev", 1.50, str(ROOT / ".spend.json")))
    try:
        exam, beliefs = engine.write_exam(llm, topic)
        s = engine.sit_exam(llm, exam, beliefs, final=False)
        lines = [f"{b.id}{'*' if b.is_misconception else ''} {b.text}" for b in beliefs]
        lines += [f"{q.id} {'T' if q.is_transfer else ' '} {q.text} => {q.correct_answer} (misconception: {q.misconception_answer}) | pre: {m.answer} [{m.score}]"
                  for q, m in zip(exam.questions, s.marks)]
    except LLMError as e:
        lines = [f"declined: {e}"]
    return "\n".join([f"\n## {topic} | {len(llm.spend.calls)} calls ${sum(c['usd'] for c in llm.spend.calls):.3f}", *lines])


with ThreadPoolExecutor(5) as pool:
    print("\n".join(pool.map(go, TOPICS)))
