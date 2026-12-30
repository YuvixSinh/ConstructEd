"""Check the landing page's accessible controls and sample leaderboard."""

from html.parser import HTMLParser
from pathlib import Path


class LandingMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


def markup():
    parser = LandingMarkup()
    parser.feed(Path("static/index.html").read_text(encoding="utf-8"))
    return parser.elements


def test_landing_has_labelled_bot_and_learning_controls():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    labels = {attrs.get("for") for tag, attrs in elements if tag == "label"}
    for control in ("subject", "level", "topic"):
        assert control in ids
        assert control in labels
    assert "bot-name" not in ids
    assert ids["settings-bot-name"][0] == "p"
    assert ids["settings-rename"][0] == "button"
    assert ids["app-nav"][1]["aria-label"] == "Main navigation"
    assert ids["level"][0] == "select"
    assert ids["subject"][0] == "select"


def test_leaderboard_has_a_live_list_and_status():
    source = Path("static/index.html").read_text(encoding="utf-8")
    assert 'id="leaderboard-list"' in source
    assert 'id="leaderboard-status"' in source
    assert "Bot leaderboard" in source
    assert "Illustrative scores" not in source


def test_lesson_introduction_has_requested_topic_context():
    source = Path("static/index.html").read_text(encoding="utf-8")
    assert "data-requested-topic" in source
    assert "data-focus-summary" in source


def test_teaching_duration_and_timer_are_accessible():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    labels = {attrs.get("for") for tag, attrs in elements if tag == "label"}
    assert "teaching-minutes" in labels
    assert ids["teaching-minutes"][0] == "select"
    assert ids["teaching-countdown"][1]["role"] == "timer"
    assert ids["teaching-time-status"][1]["role"] == "status"


def test_curriculum_suggestions_are_optional():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    labels = {attrs.get("for") for tag, attrs in elements if tag == "label"}
    assert "topic" in labels
    assert ids["topic"][0] == "input"
    assert "required" not in ids["topic"][1]
    assert "topic-suggestion" not in ids


def test_saved_brains_have_a_labelled_region():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    assert ids["saved-brains"][1]["aria-labelledby"] == "saved-brains-title"
    assert "saved-brain-list" in ids
