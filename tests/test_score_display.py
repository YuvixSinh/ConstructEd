"""Accessible score and progress regions for knowledge checks."""

from tests.test_landing import markup


def test_leaderboard_explains_progression_and_topic_bests():
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in markup() if "id" in attrs}
    assert ids["leaderboard-scoring-help"][0] == "p"
    assert ids["profile-topic-bests"][1]["aria-labelledby"] == "topic-bests-title"
    assert ids["topic-bests-list"][0] == "ul"


def test_results_have_a_progress_summary():
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in markup() if "id" in attrs}
    assert ids["result-progress"][1]["role"] == "status"


def test_topic_suggestions_are_an_accessible_combobox():
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in markup() if "id" in attrs}
    topic = ids["topic"][1]
    assert topic["role"] == "combobox"
    assert topic["aria-controls"] == "topic-options"
    assert topic["aria-autocomplete"] == "list"
    assert ids["topic-options"][1]["role"] == "listbox"
    assert "topic-suggestion" not in ids and "brain-topic-filter" not in ids
