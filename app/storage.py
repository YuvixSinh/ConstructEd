"""SQLite connection setup shared by the application stores."""
from __future__ import annotations

import sqlite3
import threading
import zlib
from pathlib import Path
from typing import Callable

_lock = threading.Lock()
_ready: set[tuple[str, Callable]] = set()

_JSON_PREFIX = b"GIT1\x00"


def pack_json(text: str) -> bytes:
    """Compress large lesson snapshots while retaining compatibility with old JSON."""
    return _JSON_PREFIX + zlib.compress(text.encode("utf-8"), level=3)


def unpack_json(value: str | bytes) -> str:
    if isinstance(value, bytes):
        return zlib.decompress(value[len(_JSON_PREFIX):]).decode("utf-8") if value.startswith(_JSON_PREFIX) else value.decode("utf-8")
    return value


def connect(path: Path, initialize: Callable) -> sqlite3.Connection:
    """Open a short-lived connection and initialize each database once per process.

    WAL lets readers continue while a writer commits. SQLite still serializes
    writers and the database files must live on a local persistent volume.
    """
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    key = (str(path), initialize)
    with _lock:
        if key not in _ready:
            try:
                db.execute("PRAGMA journal_mode=WAL")
                initialize(db)
                db.commit()
            except Exception:
                db.close()
                raise
            _ready.add(key)
    return db
