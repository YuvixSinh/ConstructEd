"""Curriculum lookup and public catalogue contract checks."""

import pytest
from fastapi.testclient import TestClient

from app.curriculum import lookup
from app.main import app


def test_differentiation_has_a_bounded_a_level_scope():
    entry = lookup("Differentiation", "maths", "challenge")
    assert entry is not None
    assert entry["subject"] == "maths" and entry["level"] == "challenge"
    assert entry["focus"] and entry["objectives"] and entry["source"]
    assert all(isinstance(item, str) and item for item in entry["objectives"])


def test_lookup_normalizes_and_resolves_aliases():
    entry = lookup("Differentiation", "maths", "challenge")
    assert lookup("  DIFFERENTIATION  ", "maths", "challenge") == entry
    assert entry["aliases"]
    assert lookup(entry["aliases"][0], "maths", "challenge") == entry
    assert lookup("Differentiation", "other", "challenge") == entry


def test_unknown_topic_uses_generated_scope_fallback():
    assert lookup("An unlisted topic 98271", "maths", "standard") is None


def test_each_subject_has_scoped_content_at_each_level():
    from app.curriculum import topics

    subjects = ("maths", "biology", "chemistry", "physics", "computing", "english", "history", "geography")
    for subject in subjects:
        for level in ("foundation", "standard", "challenge"):
            entries = topics(subject, level)
            assert len(entries) >= 15
            for entry in entries:
                assert entry["focus"] and len(entry["objectives"]) >= 2
                assert entry["source"].startswith("https://www.gov.uk/")
                assert lookup(entry["topic"], subject, level) == entry


@pytest.mark.parametrize("subject", ["business", "economics", "psychology", "sociology", "religious_studies"])
@pytest.mark.parametrize("level", ["foundation", "standard", "challenge"])
def test_new_subject_scopes_are_available(subject, level):
    from app.curriculum import topics

    entries = topics(subject, level)
    assert len(entries) >= 4
    for entry in entries:
        assert entry["subject"] == subject and entry["level"] == level
        assert len(entry["objectives"]) >= 2 and entry["source"].startswith("https://www.gov.uk/")
        assert lookup(entry["topic"], subject, level) == entry
    response = TestClient(app).get("/api/curriculum", params={"subject": subject, "level": level})
    assert response.status_code == 200 and len(response.json()["topics"]) == len(entries)


@pytest.mark.parametrize("level", ["foundation", "standard", "challenge"])
def test_catalogue_lists_level_specific_maths_topics(level):
    response = TestClient(app).get("/api/curriculum", params={"level": level, "subject": "maths"})
    assert response.status_code == 200
    topics = response.json()["topics"]
    assert topics
    assert all(topic["level"] == level and topic["subject"] == "maths" for topic in topics)
    assert all(topic["focus"] and topic["objectives"] for topic in topics)
