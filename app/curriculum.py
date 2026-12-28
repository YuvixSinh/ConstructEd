"""A small, seeded curriculum catalogue for level-specific lesson planning."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sqlite3
import threading
import unicodedata
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "app" / "data" / "curriculum.psv"
DB_PATH = Path(os.getenv("CURRICULUM_DB", ROOT / ".local" / "curriculum.sqlite3"))
LEVELS = ("foundation", "standard", "challenge")
SUBJECTS = ("maths", "science", "biology", "chemistry", "physics", "computing",
            "english", "history", "geography", "other")
SCIENCES = ("biology", "chemistry", "physics")
router = APIRouter()
_lock = threading.Lock()
_initialized: set[tuple[str, str]] = set()

KS3 = "https://www.gov.uk/government/collections/national-curriculum"
GCSE = {
    "maths": "https://www.gov.uk/government/publications/gcse-mathematics-subject-content-and-assessment-objectives",
    "biology": "https://www.gov.uk/government/publications/gcse-single-science",
    "chemistry": "https://www.gov.uk/government/publications/gcse-single-science",
    "physics": "https://www.gov.uk/government/publications/gcse-single-science",
    "computing": "https://www.gov.uk/government/publications/gcse-computer-science/gcse-subject-content-for-computer-science",
    "english": "https://www.gov.uk/government/publications/gcse-english-language-and-gcse-english-literature-new-content",
    "history": "https://www.gov.uk/government/publications/gcse-history",
    "geography": "https://www.gov.uk/government/publications/gcse-geography",
}
ALEVEL = {
    "maths": "https://www.gov.uk/government/publications/gce-as-and-a-level-mathematics",
    "biology": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-science",
    "chemistry": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-science",
    "physics": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-science",
    "computing": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-computer-science",
    "english": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-english-literature",
    "history": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-history",
    "geography": "https://www.gov.uk/government/publications/gce-as-and-a-level-geography",
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    text = " ".join(re.findall(r"[^\W_]+", text, flags=re.UNICODE))
    return re.sub(r"^(?:an? introduction to|introduction to|basics of|explain|what is) ", "", text)


def source(subject: str, level: str) -> str:
    return KS3 if level == "foundation" else (GCSE if level == "standard" else ALEVEL)[subject]


def _connect() -> sqlite3.Connection:
    path = Path(DB_PATH)
    fingerprint = hashlib.sha256(SEED.read_bytes()).hexdigest()
    key = (str(path.resolve()), fingerprint)
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(path, timeout=10)
        db.row_factory = sqlite3.Row
        if key not in _initialized:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS topics (
                    topic TEXT NOT NULL, subject TEXT NOT NULL, level TEXT NOT NULL,
                    focus TEXT NOT NULL, objectives TEXT NOT NULL, aliases TEXT NOT NULL,
                    source TEXT NOT NULL, PRIMARY KEY (topic, subject, level)
                );
                CREATE TABLE IF NOT EXISTS aliases (
                    alias TEXT NOT NULL, topic TEXT NOT NULL, subject TEXT NOT NULL,
                    level TEXT NOT NULL, PRIMARY KEY (alias, topic, subject, level)
                );
                CREATE TABLE IF NOT EXISTS metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
            """)
            stored = db.execute("SELECT value FROM metadata WHERE name='seed'").fetchone()
            if not stored or stored["value"] != fingerprint:
                with db:
                    db.execute("DELETE FROM aliases")
                    db.execute("DELETE FROM topics")
                    with SEED.open(encoding="utf-8-sig", newline="") as stream:
                        for row in csv.reader(stream, delimiter="|"):
                            if not row or row[0].startswith("#"):
                                continue
                            if len(row) != 9:
                                raise ValueError(f"Invalid curriculum row: {row[0]}")
                            subject, topic, alias_text, *scopes = row
                            aliases = [a.strip() for a in alias_text.split("~") if a.strip()]
                            for i, level in enumerate(LEVELS):
                                focus, goals = scopes[i * 2:i * 2 + 2]
                                objectives = [g.strip() for g in goals.split(";") if g.strip()]
                                db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                                           (topic, subject, level, focus, json.dumps(objectives),
                                            json.dumps(aliases), source(subject, level)))
                                for alias in {normalize(topic), *(normalize(a) for a in aliases)}:
                                    db.execute("INSERT OR IGNORE INTO aliases VALUES (?, ?, ?, ?)",
                                               (alias, topic, subject, level))
                    db.execute("INSERT OR REPLACE INTO metadata VALUES ('seed', ?)", (fingerprint,))
            _initialized.add(key)
    return db


def _public(row: sqlite3.Row) -> dict:
    result = dict(row)
    for field in ("objectives", "aliases"):
        result[field] = json.loads(result[field])
    return result


def lookup(topic: str, subject: str, level: str) -> dict | None:
    if level not in LEVELS:
        return None
    with closing(_connect()) as db:
        rows = db.execute("""
            SELECT t.* FROM aliases a JOIN topics t
            ON t.topic=a.topic AND t.subject=a.subject AND t.level=a.level
            WHERE a.alias=? AND a.level=?
        """, (normalize(topic), level)).fetchall()
    preferred = [row for row in rows if row["subject"] == subject]
    if len(preferred) == 1:
        return _public(preferred[0])
    if len(rows) == 1:
        return _public(rows[0])
    return None  # Ambiguous and unlisted topics use the examiner's custom scope.


def topics(subject: str, level: str) -> list[dict]:
    if level not in LEVELS or subject not in SUBJECTS:
        return []
    with closing(_connect()) as db:
        if subject == "other":
            rows = db.execute("SELECT * FROM topics WHERE level=? ORDER BY subject, topic", (level,)).fetchall()
        elif subject == "science":
            rows = db.execute("SELECT * FROM topics WHERE level=? AND subject IN ('biology','chemistry','physics') ORDER BY subject, topic", (level,)).fetchall()
        else:
            rows = db.execute("SELECT * FROM topics WHERE level=? AND subject=? ORDER BY topic", (level, subject)).fetchall()
    return [_public(row) for row in rows]


@router.get("/api/curriculum")
def catalogue(level: str = "standard", subject: str = "maths"):
    if level not in LEVELS or subject not in SUBJECTS:
        raise HTTPException(422, "Choose a recognised subject and study level.")
    return {"topics": topics(subject, level)}
