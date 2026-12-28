"""Check the handwritten featured exams with the same blind solving pass used for custom topics."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
from app import engine
from app.llm import LLM, Spend


def check(key):
    llm = LLM(Spend("dev", 1.50, str(ROOT / ".spend.json")))
    exam, _ = engine.load_featured(key)
    return key, engine.check_exam(llm, exam), llm.spend.calls


with ThreadPoolExecutor(2) as pool:
    for key, disputed, calls in pool.map(check, engine.FEATURED):
        print(key, "OK: solver agrees on every question" if not disputed else json.dumps(disputed, indent=1))
        print("  cost $%.4f" % sum(c["usd"] for c in calls), calls)
