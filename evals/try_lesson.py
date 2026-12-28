"""Teach the forces topic once, and show the outline for some custom topics. Read the output by eye."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from app import engine, views
from app.llm import LLM, Spend
from app.models import Session

LESSON = [
    "Moving things don't need a push to keep moving. A push changes the speed or direction. Slide a book and it stops because friction pushes back on it, not because the push ran out.",
    "Add up the forces: ones in opposite directions cancel. If they balance, the speed stays the same, even if it's already moving. If one side is bigger, it speeds up or slows down towards the bigger side.",
]


def new_llm():
    return LLM(Spend("dev", 1.50, str(ROOT / ".spend.json")))


def forces():
    llm, s = new_llm(), Session(topic="Forces and motion", featured="forces")
    engine.prepare(llm, s)
    out = [f"\n## Forces: {[m.answer for m in s.before.marks]}"]
    for t in LESSON:
        out.append("PIP: " + engine.teach(llm, s, t).text)
    engine.finish(llm, s)
    out += [f"{s.before.score} -> {s.after.score} brain={views.brain(s)}"]
    out += [f"  {m.score} {m.answer} | {m.feedback}" for m in s.after.marks] + [str(c) for c in s.after.corrections]
    return "\n".join(out)


def outline(topic):
    exam, beliefs = engine.write_exam(new_llm(), topic)
    return "\n".join([f"\n## {topic}: covers {exam.covers}", *(f"   {q.text} => {q.correct_answer}" for q in exam.questions)])


with ThreadPoolExecutor(3) as pool:
    jobs = [pool.submit(forces), pool.submit(outline, "Why we have seasons"), pool.submit(outline, "How photosynthesis works")]
    for j in jobs:
        print(j.result())
