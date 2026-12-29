"""Build and audit offline review packets for original independent question banks."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FORMAT = "get-it-outcome-review-v1"
DECISIONS = ("pending", "approve", "revise", "reject")


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def digest(value) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def items(bank: str = "all", topic: str | None = None, *, require_topic: bool = True) -> dict:
    """Return only authored content, with the same options and keys as the application."""
    from app import authored_practice, outcome_bank

    if bank not in ("all", "outcome", "practice"):
        raise ValueError("Unknown bank selection.")
    result = {}

    def add(key, content):
        if key in result:
            raise ValueError(f"Duplicate question key {key}.")
        result[key] = content

    if bank in ("all", "outcome"):
        for ident, meta in sorted(outcome_bank.TOPICS.items()):
            if topic and ident != topic:
                continue
            for form in outcome_bank.FORMS:
                for q in outcome_bank.questions(ident, form):
                    add(f"outcome:{ident}:{form}:{q['id']}",
                        {"bank": "outcome", "version": outcome_bank.VERSION, "topic_id": ident,
                         **meta, "form": form, "question": q})
    if bank in ("all", "practice"):
        content = authored_practice.bank()
        for entry in sorted(content["topics"], key=lambda t: t["id"]):
            if topic and entry["id"] != topic:
                continue
            for q in entry["questions"]:
                add(f"practice:{entry['id']}:{q['id']}",
                    {"bank": "practice", "version": content["version"], "topic_id": entry["id"],
                     **{k: entry[k] for k in ("title", "topic", "subject", "level", "level_key") if k in entry},
                     "question": q})
    if topic and not result and require_topic:
        raise ValueError(f"No questions found for topic {topic} in {bank}.")
    return dict(sorted(result.items()))


def inventory_fingerprint(content: dict) -> str:
    return digest({key: digest(value) for key, value in sorted(content.items())})


def packet_for(content: dict, bank: str = "all", topic: str | None = None) -> dict:
    return {"format": FORMAT, "scope": {"bank": bank, "topic": topic},
            "content_fingerprint": inventory_fingerprint(content),
            "items": [{"key": key, "fingerprint": digest(value), "content": value,
                       "review": {"decision": "pending", "reviewer": "", "notes": ""}}
                      for key, value in sorted(content.items())]}


def audit(packet: dict, current: dict) -> dict:
    if not isinstance(packet, dict) or packet.get("format") != FORMAT or not isinstance(packet.get("items"), list):
        raise ValueError("Unrecognised review packet format.")
    entries = {}
    for entry in packet["items"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("key"), str) or entry["key"] in entries:
            raise ValueError("Every packet item needs a unique key.")
        entries[entry["key"]] = entry
    counts = Counter({"approve": 0, "revise": 0, "reject": 0, "pending": 0,
                      "stale": 0, "missing": 0, "removed": 0, "invalid": 0})
    findings = []
    for key in sorted(set(entries) | set(current)):
        entry = entries.get(key)
        if key not in current:
            state = "removed"
        elif not entry:
            state = "missing"
        elif (entry.get("fingerprint") != digest(current[key]) or "content" not in entry
              or digest(entry["content"]) != entry.get("fingerprint")):
            state = "stale"
        else:
            review = entry.get("review")
            if not isinstance(review, dict):
                state = "invalid"
            else:
                decision = review.get("decision")
                notes, reviewer = review.get("notes", ""), review.get("reviewer", "")
                if (decision not in DECISIONS or not isinstance(notes, str) or not isinstance(reviewer, str)
                        or (decision in ("revise", "reject") and not notes.strip())):
                    state = "invalid"
                else:
                    state = decision
        counts[state] += 1
        if state != "approve":
            findings.append({"key": key, "state": state})
    current_fingerprint = inventory_fingerprint(current)
    packet_content = {key: entry.get("content") for key, entry in entries.items()}
    packet_integrity = packet.get("content_fingerprint") == inventory_fingerprint(packet_content)
    return {"format": FORMAT, "current_fingerprint": current_fingerprint,
            "packet_fingerprint": packet.get("content_fingerprint"), "packet_integrity": packet_integrity,
            "inventory_changed": packet.get("content_fingerprint") != current_fingerprint,
            "counts": dict(counts), "ready": bool(current) and packet_integrity and counts["approve"] == len(current)
            and not findings, "findings": findings}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="Write a reproducible editable JSON packet")
    export.add_argument("--bank", choices=("all", "outcome", "practice"), default="all")
    export.add_argument("--topic", help="Exact topic ID, such as gcse-fractions")
    export.add_argument("--output", type=Path, required=True)
    report = commands.add_parser("report", help="Compare an edited packet with current bank content")
    report.add_argument("packet", type=Path)
    report.add_argument("--json", action="store_true", help="Print machine-readable report")
    args = parser.parse_args(argv)
    try:
        if args.command == "export":
            content = items(args.bank, args.topic)
            packet = packet_for(content, args.bank, args.topic)
            # Exclusive creation avoids overwriting a teacher's work.
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(packet, stream, ensure_ascii=False, indent=2, allow_nan=False)
                stream.write("\n")
            print(f"Wrote {len(content)} items to {args.output}.")
            return 0
        packet = json.loads(args.packet.read_text(encoding="utf-8"))
        if not isinstance(packet, dict) or not isinstance(packet.get("scope"), dict):
            raise ValueError("Packet scope is missing.")
        scope = packet["scope"]
        result = audit(packet, items(scope.get("bank", "all"), scope.get("topic"), require_topic=False))
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("Ready for use" if result["ready"] else "Review required")
            print(" ".join(f"{key}={value}" for key, value in result["counts"].items()))
            if not result["packet_integrity"]:
                print("Packet content was edited. Export a fresh packet before reviewing.")
            for finding in result["findings"]:
                print(f"{finding['state']}: {finding['key']}")
        return 0 if result["ready"] else 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Review packet error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
