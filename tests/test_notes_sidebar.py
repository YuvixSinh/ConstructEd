"""Accessible navigation for the learner's stored notes and rankings."""

from tests.test_landing import markup


def test_notes_sidebar_has_a_global_toggle_and_close_control():
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in markup() if "id" in attrs}
    assert ids["notes-toggle"][1]["aria-controls"] == "notes-sidebar"
    assert ids["notes-toggle"][1]["aria-expanded"] == "false"
    assert ids["notes-sidebar"][0] == "aside"
    assert ids["notes-sidebar"][1]["aria-labelledby"] == "notes-title"
    assert ids["notes-close"][0] == "button"
    assert ids["notes-backdrop"][1]["aria-hidden"] == "true"
    assert "meet-beliefs" not in ids


def test_leaderboard_level_is_labelled():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    labels = {attrs.get("for") for tag, attrs in elements if tag == "label"}
    assert ids["leaderboard-level"][0] == "select"
    assert "leaderboard-level" in labels
