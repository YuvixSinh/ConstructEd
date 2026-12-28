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
    for control in ("bot-name", "subject", "level", "topic"):
        assert control in ids
        assert control in labels
    assert ids["bot-name"][1]["maxlength"] == "24"
    assert ids["level"][0] == "select"
    assert ids["subject"][0] == "select"


def test_leaderboard_is_explicitly_sample_data():
    source = Path("static/index.html").read_text(encoding="utf-8")
    assert 'id="sample-leaderboard"' in source
    assert "Sample leaderboard" in source
    assert "Illustrative scores" in source
