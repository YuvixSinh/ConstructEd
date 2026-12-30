import copy
import json

import pytest

from tools import teacher_review as review


def sample():
    return {
        "outcome:one:A:A1": {"bank": "outcome", "subject": "biology", "level": "standard",
                             "question": {"prompt": "First?", "correct_index": 0}},
        "practice:two:q1": {"bank": "practice", "level": "A-level",
                            "question": {"prompt": "Second?", "correct_index": 1}},
    }


def test_pending_by_default_and_coverage_tracks_real_decisions():
    current = sample()
    packet = review.make_packet(current)
    assert review.report(packet, current)["counts"]["pending"] == 2
    assert not review.report(packet, current)["ready"]
    review.record(packet, current, "outcome:one:A:A1", "approve", "Teacher 1", "2026-12-29", "")
    result = review.report(packet, current)
    assert result["counts"]["approve"] == 1
    assert {(g["subject"], g["level"], g["bank"], g["approved"]) for g in result["coverage"]} == {
        ("biology", "standard", "outcome", 1), ("maths", "challenge", "practice", 0)}
    review.record(packet, current, "practice:two:q1", "approve", "Teacher 2", "2026-12-29", "")
    assert review.report(packet, current)["ready"]


def test_changed_questions_lose_approval_on_sync_and_unchanged_decisions_survive():
    current = sample()
    packet = review.make_packet(current)
    for key in current:
        review.record(packet, current, key, "approve", "Teacher", "2026-12-29", "")
    changed = copy.deepcopy(current)
    changed["outcome:one:A:A1"]["question"]["correct_index"] = 1
    changed["outcome:new:B:B1"] = {"bank": "outcome", "subject": "physics", "level": "foundation"}
    del changed["practice:two:q1"]
    result = review.report(packet, changed)
    assert result["counts"]["stale"] == result["counts"]["missing"] == result["counts"]["removed"] == 1
    with pytest.raises(ValueError, match="Sync"):
        review.record(packet, changed, "outcome:one:A:A1", "approve", "Teacher", "2026-12-29", "")
    synced = review.sync_packet(packet, changed)
    assert review.report(synced, changed)["counts"]["pending"] == 2
    assert review.entries(synced)["outcome:one:A:A1"]["review"]["reviewer"] == ""
    assert review.entries(synced)["outcome:one:A:A1"]["review"]["reason"] == "Content changed."


def test_reviews_require_reviewer_date_and_reason_for_negative_decisions():
    current = sample()
    packet = review.make_packet(current)
    key = "outcome:one:A:A1"
    for decision, reviewer, stamp, notes in (
        ("approve", "", "2026-12-29", ""),
        ("approve", "Teacher", "not a date", ""),
        ("revise", "Teacher", "2026-12-29", ""),
        ("reject", "Teacher", "2026-12-29", ""),
    ):
        with pytest.raises(ValueError):
            review.record(packet, current, key, decision, reviewer, stamp, notes)
    review.record(packet, current, key, "revise", "Teacher", "2026-12-29", "Clarify the prompt.")
    assert review.report(packet, current)["counts"]["revise"] == 1
    review.entries(packet)[key]["content"]["question"]["prompt"] = "Edited packet"
    result = review.report(packet, current)
    assert not result["packet_intact"] and result["counts"]["stale"] == 1


def test_cli_export_decide_report_sync(tmp_path, monkeypatch):
    current = sample()
    monkeypatch.setattr(review, "assessment_items", lambda *args, **kwargs: current)
    path = tmp_path / "review.json"
    assert review.main(["export", "--output", str(path)]) == 0
    original = path.read_bytes()
    assert review.main(["export", "--output", str(path)]) == 2
    assert path.read_bytes() == original
    assert review.main(["decide", str(path), "--key", "outcome:one:A:A1", "--decision", "approve",
                        "--reviewer", "Teacher", "--reviewed-at", "2026-12-29"]) == 0
    assert review.main(["report", str(path), "--json"]) == 1
    current["outcome:one:A:A1"]["question"]["prompt"] = "Changed?"
    assert review.main(["sync", str(path)]) == 0
    packet = json.loads(path.read_text(encoding="utf-8"))
    assert review.report(packet, current)["counts"]["pending"] == 2


def test_batch_requires_each_explicit_decision_and_is_atomic():
    current = sample()
    packet = review.make_packet(current)
    decision = {"key": "outcome:one:A:A1", "decision": "approve", "reviewer": "Teacher",
                "reviewed_at": "2026-12-29"}
    with pytest.raises(ValueError):
        review.record_batch(packet, current, [decision, {**decision, "key": "missing"}])
    assert review.report(packet, current)["counts"]["pending"] == 2
    with pytest.raises(ValueError):
        review.record_batch(packet, current, [decision, decision])
    updated = review.record_batch(packet, current, [decision])
    assert review.report(updated, current)["counts"]["approve"] == 1
    assert review.report(packet, current)["counts"]["approve"] == 0


def test_real_assessment_inventory_includes_sources_and_multiple_levels():
    content = review.assessment_items()
    assert len(content) > 100
    assert {item["bank"] for item in content.values()} == {"practice", "outcome"}
    assert all("source_urls" in item for item in content.values() if item["bank"] == "practice")
    assert review.assessment_items("outcome", "not-a-topic") == {}
