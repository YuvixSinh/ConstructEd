"""Optional paid Gemini check. Run explicitly with python evals/check_api.py."""
import sys
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from app.llm import LLM, LLMError, Spend


class Check(BaseModel):
    ok: bool


def main():
    llm = LLM(Spend("dev", 1.0, str(ROOT / ".spend.json")))
    try:
        result = llm.call("chat", "Return the requested JSON.", "Set ok to true.", Check)
    except LLMError as e:
        sys.exit(str(e))
    print("Gemini structured output works." if result.ok else "Gemini returned an unexpected answer.")


if __name__ == "__main__":
    main()
