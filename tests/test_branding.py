"""The public website uses the current product name."""

from pathlib import Path


def test_public_brand_is_get_it():
    page = Path("static/index.html").read_text(encoding="utf-8")
    icon = Path("static/icon.svg").read_text(encoding="utf-8")
    assert "<title>Get It?" in page
    assert "> Get It?</button>" in page
    assert "Got It!" not in page
    assert "<title>Get It?</title>" in icon
