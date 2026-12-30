"""Check the accessible controls for persistent bot settings."""

from tests.test_landing import markup


def test_reset_requires_a_labelled_confirmation():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    assert ids["settings-reset"][0] == "button"
    assert ids["reset-memory-dialog"][0] == "dialog"
    assert ids["reset-memory-dialog"][1]["aria-labelledby"] == "reset-memory-title"
    assert ids["reset-memory-dialog"][1]["aria-describedby"] == "reset-memory-description"
    assert ids["reset-memory-confirm"][0] == "button"
    assert ids["reset-memory-cancel"][0] == "button"
    assert ids["reset-memory-error"][1]["role"] == "alert"


def test_rename_has_labelled_input_and_cancel():
    elements = markup()
    ids = {attrs["id"]: (tag, attrs) for tag, attrs in elements if "id" in attrs}
    labels = {attrs.get("for") for tag, attrs in elements if tag == "label"}
    assert ids["rename-bot-dialog"][0] == "dialog"
    assert ids["rename-bot-dialog"][1]["aria-labelledby"] == "rename-bot-title"
    assert "rename-bot-name" in labels
    assert ids["rename-bot-name"][1]["maxlength"] == "24"
    assert ids["rename-bot-cancel"][0] == "button"
