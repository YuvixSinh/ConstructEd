import copy
import json

import pytest

from tools import outcome_review as review


def sample():
    return {"outcome:one:A:A1": {"question": {"prompt": "First?", "correct_index": 0}},
            "practice:two:q1": {"question": {"prompt": "Second?", "correct_index": 1}}}


def approve(packet):
    for item in packet["items"]:
        item["review"] = {"decision": "approve", "reviewer": "Teacher A", "notes": ""}


def test_reproducible_and_review_decisions():
    content = sample()
    packet = review.packet_for(content)
    assert review.canonical(packet) == review.canonical(review.packet_for(dict(reversed(list(content.items())))))
    assert review.audit(packet, content)["counts"]["pending"] == 2
    approve(packet)
    assert review.audit(packet, content)["ready"]
    packet["items"][0]["review"]["decision"] = "revise"
    assert review.audit(packet, content)["counts"]["invalid"] == 1
    packet["items"][0]["review"]["notes"] = "Ambiguous wording"
    report = review.audit(packet, content)
    assert report["counts"]["revise"] == 1 and not report["ready"]


def test_detects_stale_missing_removed_and_edited_snapshot():
    content = sample()
    packet = review.packet_for(content)
    approve(packet)
    newer = copy.deepcopy(content)
    newer["outcome:one:A:A1"]["question"]["correct_index"] = 1
    del newer["practice:two:q1"]
    newer["practice:three:q1"] = {"question": {"prompt": "New?"}}
    report = review.audit(packet, newer)
    assert report["packet_integrity"] and report["inventory_changed"]
    assert {f["state"] for f in report["findings"]} == {"stale", "missing", "removed"}
    packet["items"][0]["content"]["question"]["prompt"] = "Edited in packet?"
    assert not review.audit(packet, content)["packet_integrity"]
    assert not review.audit(packet, content)["ready"]
    packet["items"].append(packet["items"][0])
    with pytest.raises(ValueError, match="unique key"):
        review.audit(packet, content)


def test_real_banks_and_scopes():
    outcome = review.items("outcome", "gcse-fractions")
    practice = review.items("practice")
    assert len(outcome) == 18 and practice
    assert all(x["bank"] == "outcome" and x["topic_id"] == "gcse-fractions" for x in outcome.values())
    assert all(x["bank"] == "practice" for x in practice.values())
    for item in [*outcome.values(), *practice.values()]:
        q = item["question"]
        assert q["prompt"] and q["explanation"] and 0 <= q["correct_index"] < len(q["options"])
    with pytest.raises(ValueError, match="No questions"):
        review.items("outcome", "missing-topic")


def test_cli_exclusive_export_and_report(tmp_path, capsys):
    path = tmp_path / "review.json"
    args = ["export", "--bank", "outcome", "--topic", "gcse-fractions", "--output", str(path)]
    assert review.main(args) == 0
    original = path.read_bytes()
    assert review.main(args) == 2 and path.read_bytes() == original
    assert review.main(["report", str(path), "--json"]) == 1
    packet = json.loads(path.read_text(encoding="utf-8"))
    approve(packet)
    path.write_text(json.dumps(packet), encoding="utf-8")
    assert review.main(["report", str(path), "--json"]) == 0
    assert '"ready": true' in capsys.readouterr().out
