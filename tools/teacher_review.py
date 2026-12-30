"""Record and report offline reviews of the app's original assessment items."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import outcome_review

FORMAT = "get-it-teacher-review-v1"
STATES = ("approve", "revise", "reject", "pending", "stale", "missing", "removed", "invalid")
LEVELS = {"ks3": "foundation", "gcse": "standard", "a-level": "challenge",
          "a level": "challenge", "foundation": "foundation", "standard": "standard", "challenge": "challenge"}


def assessment_items(bank="all", topic=None):
    content = outcome_review.items(bank, topic, require_topic=False)
    if bank in ("all", "practice"):
        from app import authored_practice
        sources = {item["id"]: item.get("source_urls", []) for item in authored_practice.bank()["topics"]}
        for item in content.values():
            if item["bank"] == "practice":
                item["source_urls"] = sources[item["topic_id"]]
    return content


def pending(reason=None):
    review = {"decision": "pending", "reviewer": "", "reviewed_at": "", "notes": ""}
    if reason:
        review["reason"] = reason
    return review


def valid_review(review):
    if not isinstance(review, dict):
        return False
    decision = review.get("decision")
    if decision == "pending":
        return True
    if decision not in ("approve", "revise", "reject"):
        return False
    reviewer, stamp, notes = (review.get(key) for key in ("reviewer", "reviewed_at", "notes"))
    if not all(isinstance(value, str) for value in (reviewer, stamp, notes)) or not reviewer.strip():
        return False
    try:
        if date.fromisoformat(stamp).isoformat() != stamp:
            return False
    except ValueError:
        return False
    return decision == "approve" or bool(notes.strip())


def make_packet(content, bank="all", topic=None):
    return {"format": FORMAT, "scope": {"bank": bank, "topic": topic},
            "content_fingerprint": outcome_review.inventory_fingerprint(content),
            "items": [{"key": key, "fingerprint": outcome_review.digest(value), "content": deepcopy(value),
                       "review": pending()} for key, value in sorted(content.items())]}


def entries(packet):
    if not isinstance(packet, dict) or packet.get("format") != FORMAT or not isinstance(packet.get("items"), list):
        raise ValueError("Unrecognised teacher-review packet.")
    result = {}
    for entry in packet["items"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("key"), str) or entry["key"] in result:
            raise ValueError("Each item needs a unique key.")
        result[entry["key"]] = entry
    return result


def item_state(entry, current):
    if entry is None:
        return "missing"
    fingerprint = outcome_review.digest(current)
    if (entry.get("fingerprint") != fingerprint or "content" not in entry
            or outcome_review.digest(entry["content"]) != fingerprint):
        return "stale"
    review = entry.get("review")
    return review["decision"] if valid_review(review) else "invalid"


def sync_packet(packet, current):
    """Retain decisions only for unchanged, valid content. Never approve a new item."""
    old = entries(packet)
    fresh = make_packet(current, **scope_of(packet))
    for entry in fresh["items"]:
        prior = old.get(entry["key"])
        state = item_state(prior, entry["content"])
        if state in ("approve", "revise", "reject", "pending"):
            entry["review"] = dict(prior["review"])
        elif state in ("stale", "invalid"):
            entry["review"] = pending("Content changed." if state == "stale" else "Previous review was incomplete.")
    return fresh


def scope_of(packet):
    scope = packet.get("scope") if isinstance(packet, dict) else None
    if (not isinstance(scope, dict) or scope.get("bank") not in ("all", "outcome", "practice")
            or (scope.get("topic") is not None and not isinstance(scope["topic"], str))):
        raise ValueError("Invalid review scope.")
    return {"bank": scope["bank"], "topic": scope.get("topic")}


def report(packet, current):
    old = entries(packet)
    counts = Counter({state: 0 for state in STATES})
    groups = defaultdict(Counter)
    findings = []
    for key, content in sorted(current.items()):
        state = item_state(old.get(key), content)
        counts[state] += 1
        subject = content.get("subject", "maths")
        level = content.get("level_key", content.get("level", "unknown"))
        level = LEVELS.get(str(level).lower(), str(level))
        groups[(subject, level, content.get("bank", "unknown"))][state] += 1
        if state != "approve":
            findings.append({"key": key, "state": state})
    for key in sorted(set(old) - set(current)):
        counts["removed"] += 1
        findings.append({"key": key, "state": "removed"})
    snapshot = {key: entry.get("content") for key, entry in old.items()}
    intact = packet.get("content_fingerprint") == outcome_review.inventory_fingerprint(snapshot)
    coverage = [{"subject": subject, "level": level, "bank": bank, "total": sum(states.values()),
                 "approved": states["approve"], "states": dict(states)}
                for (subject, level, bank), states in sorted(groups.items())]
    return {"format": FORMAT, "total": len(current), "counts": dict(counts), "packet_intact": intact,
            "ready": bool(current) and intact and not findings, "coverage": coverage, "findings": findings}


def record(packet, current, key, decision, reviewer, reviewed_at, notes):
    if decision not in ("approve", "revise", "reject"):
        raise ValueError("Choose approve, revise or reject.")
    if not all(isinstance(value, str) for value in (reviewer, reviewed_at, notes)):
        raise ValueError("Reviewer, review date and notes must be text.")
    review = {"decision": decision, "reviewer": reviewer.strip(), "reviewed_at": reviewed_at, "notes": notes.strip()}
    if not valid_review(review):
        raise ValueError("A reviewer and ISO review date are required. Revise and reject also require notes.")
    old = entries(packet)
    if key not in current or item_state(old.get(key), current[key]) not in ("approve", "revise", "reject", "pending", "invalid"):
        raise ValueError("Item is missing or stale. Sync the packet before reviewing it.")
    old[key]["review"] = review


def record_batch(packet, current, decisions):
    """Apply explicit per-item decisions together, or leave the packet untouched."""
    if not isinstance(decisions, list) or not decisions:
        raise ValueError("A batch must contain a non-empty list of decisions.")
    updated = deepcopy(packet)
    seen = set()
    for entry in decisions:
        if not isinstance(entry, dict) or not isinstance(entry.get("key"), str) or entry["key"] in seen:
            raise ValueError("Each batch decision needs a unique item key.")
        seen.add(entry["key"])
        record(updated, current, entry["key"], entry.get("decision"), entry.get("reviewer", ""),
               entry.get("reviewed_at", ""), entry.get("notes", ""))
    return updated


def write_packet(path, packet, *, create=False):
    text = json.dumps(packet, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if create:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        return
    # Replace only after the new packet has been fully written.
    temp = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", newline="\n", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(text)
        temp.replace(path)
    finally:
        if temp and temp.exists():
            temp.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    export = sub.add_parser("export", help="Create a new packet with all decisions pending")
    export.add_argument("--bank", choices=("all", "outcome", "practice"), default="all")
    export.add_argument("--topic")
    export.add_argument("--output", type=Path, required=True)
    for name in ("sync", "report", "decide", "decide-batch"):
        command = sub.add_parser(name)
        command.add_argument("packet", type=Path)
        if name == "decide-batch":
            command.add_argument("--decisions", type=Path, required=True)
        if name == "report":
            command.add_argument("--json", action="store_true")
        if name == "decide":
            command.add_argument("--key", required=True)
            command.add_argument("--decision", choices=("approve", "revise", "reject"), required=True)
            command.add_argument("--reviewer", required=True, help="Reviewer-supplied name or identifier")
            command.add_argument("--reviewed-at", required=True, help="Actual review date in YYYY-MM-DD format")
            command.add_argument("--notes", default="")
    args = parser.parse_args(argv)
    try:
        if args.command == "export":
            content = assessment_items(args.bank, args.topic)
            if not content:
                raise ValueError("No assessment items match this scope.")
            write_packet(args.output, make_packet(content, args.bank, args.topic), create=True)
            print(f"Created {len(content)} pending items.")
            return 0
        packet = json.loads(args.packet.read_text(encoding="utf-8"))
        current = assessment_items(**scope_of(packet))
        if args.command == "sync":
            before = entries(packet)
            stale = sum(item_state(before.get(key), value) == "stale" for key, value in current.items())
            fresh = sync_packet(packet, current)
            write_packet(args.packet, fresh)
            print(f"Synced {len(current)} items. Reset {stale} changed items to pending.")
            return 0
        if args.command == "decide":
            record(packet, current, args.key, args.decision, args.reviewer, args.reviewed_at, args.notes)
            write_packet(args.packet, packet)
            print("Recorded the supplied review decision.")
            return 0
        if args.command == "decide-batch":
            decisions = json.loads(args.decisions.read_text(encoding="utf-8"))
            updated = record_batch(packet, current, decisions)
            write_packet(args.packet, updated)
            print(f"Recorded {len(decisions)} supplied review decisions.")
            return 0
        result = report(packet, current)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("All current items approved." if result["ready"] else "Review required.")
            print(" ".join(f"{state}={result['counts'][state]}" for state in STATES))
            for row in result["coverage"]:
                print(f"{row['subject']} / {row['level']} / {row['bank']}: {row['approved']}/{row['total']} approved")
            if not result["packet_intact"]:
                print("Packet content changed. Sync and review affected items.")
        return 0 if result["ready"] else 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Teacher review error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
