"""Create a new local backup directory of the app's SQLite databases."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def backup(output: Path, sources: dict[str, Path], spend: Path | None = None) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"created_at": datetime.now(timezone.utc).isoformat(), "databases": [], "spend": False}
    for name, source in sources.items():
        if not source.is_file():
            continue
        destination = output / f"{name}.sqlite3"
        with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as src:
            with closing(sqlite3.connect(destination)) as dst:
                src.backup(dst)
                if dst.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    raise RuntimeError(f"Backup validation failed for {name}.")
        manifest["databases"].append(name)
    if spend and spend.is_file():
        shutil.copy2(spend, output / "spend.json")
        manifest["spend"] = True
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New directory to create")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    sources = {name: Path(os.getenv(f"{name.upper()}_DB", ROOT / ".local" / f"{name}.sqlite3"))
               for name in ("memory", "brains", "curriculum")}
    spend = Path(os.getenv("SPEND_PATH", ROOT / ".spend.json"))
    print(json.dumps(backup(args.output, sources, spend), indent=2))


if __name__ == "__main__":
    main()
