"""Accessible navigation for the workspace and its stored notes."""

from collections import Counter

from tests.test_landing import markup


def test_notes_library_and_workspace_navigation_are_labelled():
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in markup() if "id" in attrs}
    assert ids["app-nav"][0] == "nav"
    assert ids["app-nav"][1]["aria-label"] == "Main navigation"
    assert ids["screen-library"][0] == "section"
    assert ids["library-search"][0] == "input"
    assert ids["library-subject"][0] == "select"
    assert ids["library-level"][0] == "select"
    assert ids["library-status"][1]["role"] == "status"
    assert "notes-sidebar" not in ids
    assert "meet-beliefs" not in ids


def test_html_ids_are_unique():
    counts = Counter(attrs["id"] for _, attrs in markup() if "id" in attrs)
    assert not {key: count for key, count in counts.items() if count > 1}


def test_leaderboard_level_is_labelled():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    labels = {attrs.get("for") for tag, attrs in elements if tag == "label"}
    assert ids["leaderboard-level"][0] == "select"
    assert "leaderboard-level" in labels
