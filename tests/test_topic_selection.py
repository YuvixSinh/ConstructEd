"""A chosen subject must not silently change when a topic is resolved."""
from app import curriculum


def test_lookup_respects_selected_subject_and_science_group():
    assert curriculum.lookup("Photosynthesis", "maths", "standard") is None
    assert curriculum.lookup("Photosynthesis", "biology", "standard")["subject"] == "biology"
    assert curriculum.lookup("Photosynthesis", "science", "standard")["subject"] == "biology"
    assert curriculum.lookup("Differentiation", "science", "challenge") is None
    assert curriculum.lookup("Differentiation", "other", "challenge")["subject"] == "maths"
