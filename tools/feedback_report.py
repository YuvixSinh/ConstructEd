"""Summarize voluntary pilot feedback without printing profile identifiers."""
from __future__ import annotations

import json
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv


def main() -> None:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    from app import memory, pilot_feedback

    with closing(memory.connect()) as db:
        rows = db.execute("SELECT usefulness, reuse, monthly_price, main_barrier FROM pilot_feedback").fetchall()
    print(json.dumps(pilot_feedback.aggregate([dict(row) for row in rows]), indent=2))


if __name__ == "__main__":
    main()
