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
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, HTTPException

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "app" / "data" / "curriculum.psv"
TOPIC_SEED = ROOT / "app" / "data" / "catalogue_topics.psv"
DB_PATH = Path(os.getenv("CURRICULUM_DB", ROOT / ".local" / "curriculum.sqlite3"))
LEVELS = ("foundation", "standard", "challenge")
SUBJECTS = ("maths", "science", "biology", "chemistry", "physics", "computing",
            "english", "history", "geography", "business", "economics", "psychology", "sociology",
            "religious_studies", "french", "spanish", "german", "other")
SCIENCES = ("biology", "chemistry", "physics")
router = APIRouter()
_lock = threading.Lock()
_initialized: set[tuple[str, str]] = set()


@lru_cache(maxsize=8)
def _seed_digest(seed: Path, topics: Path, _stats: tuple) -> str:
    return hashlib.sha256(seed.read_bytes() + topics.read_bytes() + b"topic-index-v1").hexdigest()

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
    "business": "https://www.gov.uk/government/publications/gcse-business",
    "economics": "https://www.gov.uk/government/publications/gcse-economics",
    "psychology": "https://www.gov.uk/government/publications/gcse-psychology",
    "sociology": "https://www.gov.uk/government/publications/gcse-sociology",
    "religious_studies": "https://www.gov.uk/government/publications/gcse-religious-studies",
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
    "business": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-business",
    "economics": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-economics",
    "psychology": "https://www.gov.uk/government/publications/gce-subject-level-conditions-and-requirements-for-psychology",
    "sociology": "https://www.gov.uk/government/publications/gce-as-and-a-level-for-sociology",
    "religious_studies": "https://www.gov.uk/government/publications/gce-as-and-a-level-religious-studies",
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    text = " ".join(re.findall(r"[^\W_]+", text, flags=re.UNICODE))
    return re.sub(r"^(?:an? introduction to|introduction to|basics of|explain|what is) ", "", text)


def source(subject: str, level: str, topic: str = "") -> str:
    if subject in ("french", "spanish", "german"):
        if level == "foundation":
            return ("https://www.gov.uk/government/publications/national-curriculum-in-england-languages-progammes-of-study/"
                    "national-curriculum-in-england-languages-progammes-of-study")
        if level == "standard":
            return "https://www.gov.uk/government/publications/gcse-french-german-and-spanish-subject-content"
        code = {"french": "7652", "spanish": "7692", "german": "7662"}[subject]
        return f"https://www.aqa.org.uk/subjects/{subject}/a-level/{subject}-{code}/specification/subject-content/grammar"
    if level == "foundation":
        if subject in ("business", "economics", "sociology"):
            return "https://www.gov.uk/government/publications/national-curriculum-in-england-citizenship-programmes-of-study"
        if subject == "psychology":
            return "https://www.gov.uk/government/publications/national-curriculum-in-england-science-programmes-of-study"
        if subject == "religious_studies":
            return "https://www.gov.uk/government/publications/religious-education-guidance-in-english-schools-non-statutory-guidance-2010"
        name = "science" if subject in SCIENCES else {"maths": "mathematics"}.get(subject, subject)
        return ("https://www.gov.uk/government/publications/"
                f"national-curriculum-in-england-{name}-programmes-of-study")
    if level == "challenge" and subject == "english" and topic in {
        "Discourse analysis", "Language acquisition", "Language change",
        "Language and identity", "Language representation", "Language variation",
    }:
        return "https://www.gov.uk/government/publications/gce-as-and-a-levels-for-english-language"
    return (GCSE if level == "standard" else ALEVEL)[subject]


def _connect() -> sqlite3.Connection:
    path = Path(DB_PATH)
    stats = tuple((s.st_mtime_ns, s.st_size) for s in (SEED.stat(), TOPIC_SEED.stat()))
    fingerprint = _seed_digest(SEED, TOPIC_SEED, stats)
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
                CREATE TABLE IF NOT EXISTS topic_tokens (
                    subject TEXT NOT NULL, level TEXT NOT NULL, token TEXT NOT NULL,
                    topic TEXT NOT NULL, PRIMARY KEY(subject, level, token, topic)
                );
                CREATE TABLE IF NOT EXISTS metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
            """)
            stored = db.execute("SELECT value FROM metadata WHERE name='seed'").fetchone()
            if not stored or stored["value"] != fingerprint:
                with db:
                    db.execute("DELETE FROM aliases")
                    db.execute("DELETE FROM topic_tokens")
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
                                if topic == "Differentiation" and level != "challenge":
                                    continue
                                focus, goals = scopes[i * 2:i * 2 + 2]
                                objectives = [g.strip() for g in goals.split(";") if g.strip()]
                                db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                                           (topic, subject, level, focus, json.dumps(objectives),
                                            json.dumps(aliases), source(subject, level, topic)))
                                for alias in {normalize(topic), *(normalize(a) for a in aliases)}:
                                    db.execute("INSERT OR IGNORE INTO aliases VALUES (?, ?, ?, ?)",
                                               (alias, topic, subject, level))
                    with TOPIC_SEED.open(encoding="utf-8-sig", newline="") as stream:
                        for row in csv.reader(stream, delimiter="|"):
                            if not row or row[0].startswith("#"):
                                continue
                            subject, levels, topic, alias_text, concept_text = row
                            aliases = [a.strip() for a in alias_text.split("~") if a.strip()]
                            concepts = [c.strip() for c in concept_text.split(";") if c.strip()]
                            for code in levels:
                                level = {"F": "foundation", "S": "standard", "C": "challenge"}[code]
                                exists = db.execute(
                                    "SELECT topic FROM topics WHERE subject=? AND level=?",
                                    (subject, level)).fetchall()
                                if any(normalize(r["topic"]) == normalize(topic) for r in exists):
                                    continue
                                if level == "foundation" and subject in ("business", "economics", "psychology", "sociology"):
                                    focus = f"{topic} · KS3 preparation for {subject}"
                                else:
                                    focus = f"{topic} at {dict(foundation='KS3', standard='GCSE', challenge='A-level')[level]}"
                                objectives = [f"Explain {c} in the context of {topic}" for c in concepts]
                                db.execute("INSERT INTO topics VALUES (?, ?, ?, ?, ?, ?, ?)",
                                           (topic, subject, level, focus, json.dumps(objectives),
                                            json.dumps(aliases), source(subject, level, topic)))
                                for alias in {normalize(topic), *(normalize(a) for a in aliases)}:
                                    db.execute("INSERT OR IGNORE INTO aliases VALUES (?, ?, ?, ?)",
                                               (alias, topic, subject, level))
                    for row in db.execute("SELECT alias, topic, subject, level FROM aliases").fetchall():
                        db.executemany("INSERT OR IGNORE INTO topic_tokens VALUES (?, ?, ?, ?)",
                                       [(row["subject"], row["level"], token, row["topic"])
                                        for token in set(row["alias"].split())])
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
    if subject == "other":
        eligible = rows
    elif subject == "science":
        eligible = [row for row in rows if row["subject"] in SCIENCES]
    else:
        eligible = [row for row in rows if row["subject"] == subject]
    exact = [row for row in eligible if normalize(row["topic"]) == normalize(topic)]
    if len(exact) == 1:
        return _public(exact[0])
    if len(eligible) == 1:
        return _public(eligible[0])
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


def search(subject: str, level: str, query: str) -> list[dict]:
    """Rank typed matches against topic names and aliases in the selected catalogue."""
    term = normalize(query)
    if not term or subject not in SUBJECTS or level not in LEVELS:
        return []
    subjects = SCIENCES if subject == "science" else (
        tuple(s for s in SUBJECTS if s not in ("science", "other")) if subject == "other" else (subject,))
    prefix = term.split()[0]
    placeholders = ",".join("?" for _ in subjects)
    with closing(_connect()) as db:
        rows = db.execute(f"""
            SELECT DISTINCT t.* FROM topic_tokens i JOIN topics t
            ON t.topic=i.topic AND t.subject=i.subject AND t.level=i.level
            WHERE i.subject IN ({placeholders}) AND i.level=? AND i.token>=? AND i.token<?
        """, (*subjects, level, prefix, prefix + chr(0x10ffff))).fetchall()
    ranked = []
    for row in rows:
        entry = _public(row)
        names = [normalize(entry["topic"]), *(normalize(a) for a in entry["aliases"])]
        scores = []
        for name in names:
            if term == name:
                scores.append(0)
            elif name.startswith(term):
                scores.append(1)
            elif term in name:
                scores.append(2)
            elif all(any(word.startswith(part) for word in name.split()) for part in term.split()):
                scores.append(3)
        if scores:
            ranked.append((min(scores), entry["topic"].casefold(), entry))
    return [entry for _, _, entry in sorted(ranked, key=lambda item: item[:2])[:12]]


@router.get("/api/curriculum")
def catalogue(level: str = "standard", subject: str = "maths", q: str | None = None):
    if level not in LEVELS or subject not in SUBJECTS:
        raise HTTPException(422, "Choose a recognised subject and study level.")
    return {"topics": search(subject, level, q) if q is not None else topics(subject, level)}
