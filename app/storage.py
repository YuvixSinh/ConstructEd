"""Connections for the learner stores, with SQLite as the default."""
from __future__ import annotations

import os
import re
import sqlite3
import threading
import zlib
import atexit
import hashlib
from contextlib import contextmanager
from pathlib import Path
from typing import Callable

_lock = threading.Lock()
_ready: set[tuple[str, Callable]] = set()
_pool_lock = threading.Lock()
_pools = {}
_JSON_PREFIX = b"GIT1\x00"
_SCHEMAS = {"memory": "constructed_memory", "brains": "constructed_brains"}
_LOCKS = {"memory": 381104001, "brains": 381104002}
_BOT_LOCKS = {"memory": 381104011}
_REPLACEMENTS = {
    "revision_drafts": ("bot_id, topic_key", ("sources", "payload")),
    "revision_notes": ("bot_id, topic_key", ("fingerprint", "payload", "updated_at")),
}


class ReadWriteLock:
    """Reentrant exclusive lock with shared scopes for independent bot writes.

    Exclusive scopes coordinate existing read/check/write operations. Shared
    callers must arrange their own per-bot serialization in the database.
    """
    def __init__(self):
        self._condition = threading.Condition(threading.RLock())
        self._writer = None
        self._depth = 0
        self._readers = {}
        self._waiting_writers = 0

    def __enter__(self):
        ident = threading.get_ident()
        with self._condition:
            if self._writer == ident:
                self._depth += 1
                return self
            if ident in self._readers:
                raise RuntimeError("Cannot upgrade a shared learner lock")
            self._waiting_writers += 1
            try:
                self._condition.wait_for(lambda: self._writer is None and not self._readers)
                self._writer, self._depth = ident, 1
            finally:
                self._waiting_writers -= 1
        return self

    def __exit__(self, exc_type, exc, traceback):
        with self._condition:
            self._depth -= 1
            if not self._depth:
                self._writer = None
                self._condition.notify_all()
        return False

    @contextmanager
    def shared(self):
        ident = threading.get_ident()
        with self._condition:
            nested_writer = self._writer == ident
            if not nested_writer:
                self._condition.wait_for(lambda: self._writer is None and
                                         (not self._waiting_writers or ident in self._readers))
                self._readers[ident] = self._readers.get(ident, 0) + 1
        try:
            yield self
        finally:
            if not nested_writer:
                with self._condition:
                    self._readers[ident] -= 1
                    if not self._readers[ident]:
                        del self._readers[ident]
                    self._condition.notify_all()


def pack_json(text: str) -> bytes:
    """Compress large lesson snapshots while retaining compatibility with old JSON."""
    return _JSON_PREFIX + zlib.compress(text.encode("utf-8"), level=3)


def unpack_json(value: str | bytes) -> str:
    if isinstance(value, (bytes, memoryview)):
        value = bytes(value)
        return zlib.decompress(value[len(_JSON_PREFIX):]).decode("utf-8") if value.startswith(_JSON_PREFIX) else value.decode("utf-8")
    return value


class _Row:
    """Support both named and positional access, like sqlite3.Row."""
    def __init__(self, names, values):
        self._names, self._values = names, values

    def __getitem__(self, key):
        return self._values[self._names.index(key)] if isinstance(key, str) else self._values[key]

    def keys(self):
        return self._names

    def __iter__(self):
        return iter(self._values)


class _Cursor:
    def __init__(self, cursor):
        self._cursor = cursor
        self._names = [column.name for column in cursor.description] if cursor.description else []

    def _row(self, row):
        return _Row(self._names, row) if row is not None else None

    def fetchone(self):
        return self._row(self._cursor.fetchone())

    def fetchall(self):
        return [self._row(row) for row in self._cursor.fetchall()]

    def fetchmany(self, size=100):
        return [self._row(row) for row in self._cursor.fetchmany(size)]

    @property
    def rowcount(self):
        return self._cursor.rowcount

    def __iter__(self):
        return (self._row(row) for row in self._cursor)


def _postgres_sql(sql: str) -> str:
    """Translate the small set of SQLite forms used by the learner stores."""
    sql = re.sub(r"\bREAL\b", "DOUBLE PRECISION", sql, flags=re.I)
    sql = re.sub(r"\bBLOB\b", "BYTEA", sql, flags=re.I)
    sql = re.sub(r"\bsnapshot TEXT\b", "snapshot BYTEA", sql, flags=re.I)
    sql = sql.replace("MAX(leaderboard_totals.best_score, excluded.best_score)",
                      "GREATEST(leaderboard_totals.best_score, excluded.best_score)")
    # SQLite accepts an ON clause with CROSS JOIN and uses it to preserve
    # join order. PostgreSQL requires an ordinary JOIN for that form.
    sql = re.sub(r"\bCROSS JOIN nodes n ON\b", "JOIN nodes n ON", sql, flags=re.I)
    ignore = re.search(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", sql, re.I)
    replace = re.search(r"\bINSERT\s+OR\s+REPLACE\s+INTO\s+(\w+)", sql, re.I)
    if ignore:
        sql = re.sub(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", "INSERT INTO", sql, flags=re.I)
        sql = sql.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
    elif replace:
        table = replace.group(1).lower()
        if table not in _REPLACEMENTS:
            raise ValueError(f"Unsupported replacement table {table}")
        key, columns = _REPLACEMENTS[table]
        sql = re.sub(r"\bINSERT\s+OR\s+REPLACE\s+INTO\b", "INSERT INTO", sql, flags=re.I)
        assignments = ", ".join(f"{column}=excluded.{column}" for column in columns)
        sql = sql.rstrip().rstrip(";") + f" ON CONFLICT ({key}) DO UPDATE SET {assignments}"
    # Placeholders in these application queries occur outside SQL string literals.
    return sql.replace("?", "%s")


class PostgresConnection:
    """SQLite-shaped adapter for the application's bounded SQL dialect.

    Global writes take an exclusive store lock. Scoped teaching writes take
    the shared store lock and an exclusive bot lock, in that order.
    Reads use autocommit unless the caller requests a snapshot with BEGIN.
    """
    def __init__(self, connection, namespace: str, pool=None):
        self._connection = connection
        self.namespace = namespace
        self._pool = pool
        self._depth = 0
        self._read_transaction = False

    def _begin_write(self):
        self._connection.execute("BEGIN")
        self._connection.execute("SELECT pg_advisory_xact_lock(%s)", (_LOCKS[self.namespace],))

    @contextmanager
    def bot_write(self, bot_id: str):
        if self.namespace not in _BOT_LOCKS or self._depth or self._read_transaction:
            raise RuntimeError("Bot write must start outside another transaction")
        # The two-integer advisory-lock space is separate from the global
        # bigint lock space. Hash collisions only serialize unrelated bots.
        digest = hashlib.blake2s(bot_id.encode("utf-8"), digest_size=4).digest()
        bot_key = int.from_bytes(digest, "big", signed=True)
        self._connection.execute("BEGIN")
        try:
            self._connection.execute("SELECT pg_advisory_xact_lock_shared(%s)", (_LOCKS[self.namespace],))
            self._connection.execute("SELECT pg_advisory_xact_lock(%s, %s)", (_BOT_LOCKS[self.namespace], bot_key))
        except BaseException:
            self._connection.execute("ROLLBACK")
            raise
        self._depth = 1
        try:
            yield self
        except BaseException as exc:
            self.__exit__(type(exc), exc, exc.__traceback__)
            raise
        else:
            self.__exit__(None, None, None)

    def __enter__(self):
        if self._depth == 0:
            if self._read_transaction:
                raise RuntimeError("Cannot start a write scope inside a read snapshot")
            self._begin_write()
        else:
            self._connection.execute(f"SAVEPOINT learner_scope_{self._depth}")
        self._depth += 1
        return self

    def __exit__(self, exc_type, exc, traceback):
        self._depth -= 1
        if self._depth:
            if exc_type:
                self._connection.execute(f"ROLLBACK TO SAVEPOINT learner_scope_{self._depth}")
            self._connection.execute(f"RELEASE SAVEPOINT learner_scope_{self._depth}")
        else:
            self._connection.execute("ROLLBACK" if exc_type else "COMMIT")
        return False

    def execute(self, sql, params=()):
        command = sql.strip().rstrip(";").upper()
        if command == "BEGIN IMMEDIATE":
            if not self._depth:
                self._begin_write()
                self._depth = 1
            return _Cursor(self._connection.execute("SELECT 1 WHERE FALSE"))
        if command == "BEGIN":
            if self._depth or self._read_transaction:
                raise RuntimeError("Transaction already active")
            self._connection.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
            self._read_transaction = True
            return _Cursor(self._connection.execute("SELECT 1 WHERE FALSE"))
        query = _postgres_sql(sql)
        return _Cursor(self._connection.execute(query, params or None))

    def executemany(self, sql, params):
        cursor = self._connection.cursor()
        cursor.executemany(_postgres_sql(sql), params)
        return _Cursor(cursor)

    def executescript(self, script):
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def commit(self):
        if self._depth or self._read_transaction:
            self._connection.execute("COMMIT")
            self._depth, self._read_transaction = 0, False

    def rollback(self):
        if self._depth or self._read_transaction:
            self._connection.execute("ROLLBACK")
            self._depth, self._read_transaction = 0, False

    def close(self):
        if self._connection is None:
            return
        connection, self._connection = self._connection, None
        if self._pool is None:
            connection.close()
            return
        try:
            if not connection.closed and (self._depth or self._read_transaction):
                connection.execute("ROLLBACK")
        except Exception:
            connection.close()
        finally:
            self._pool.putconn(connection)


@contextmanager
def bot_write(db, bot_id: str):
    """Serialize one bot's writes, coordinating with global store operations."""
    if isinstance(db, PostgresConnection):
        with db.bot_write(bot_id):
            yield db
    else:
        with db:
            db.execute("BEGIN IMMEDIATE")
            yield db


def _get_pool(dsn: str, namespace: str):
    try:
        from psycopg_pool import ConnectionPool
    except ImportError as exc:
        raise RuntimeError("Install requirements-postgres.txt to use PostgreSQL pooling") from exc
    key = (dsn, namespace)
    with _pool_lock:
        if key not in _pools:
            size = int(os.getenv("LEARNER_DB_POOL_SIZE", "8"))
            if not 1 <= size <= 64:
                raise ValueError("LEARNER_DB_POOL_SIZE must be between 1 and 64")
            pool = ConnectionPool(dsn, min_size=1, max_size=size, timeout=15,
                                  kwargs={"autocommit": True}, open=False)
            try:
                pool.open(wait=True, timeout=15)
            except Exception:
                pool.close()
                raise
            _pools[key] = pool
        return _pools[key]


def close_pools(dsn: str | None = None) -> None:
    """Close idle learner pools, for application shutdown or disposable tests."""
    with _pool_lock:
        selected = [_pools.pop(key) for key in list(_pools) if dsn is None or key[0] == dsn]
    for pool in selected:
        pool.close()


atexit.register(close_pools)


def table_exists(db, name: str) -> bool:
    if isinstance(db, PostgresConnection):
        return bool(db.execute("""SELECT 1 FROM information_schema.tables
            WHERE table_schema=current_schema() AND table_name=?""", (name,)).fetchone())
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def connect_postgres(dsn: str, namespace: str, initialize: Callable, *, pooled: bool = False) -> PostgresConnection:
    """Open a PostgreSQL learner store. Psycopg is only needed for this mode."""
    if namespace not in _SCHEMAS:
        raise ValueError("Unknown learner store")
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("Install requirements-postgres.txt to use PostgreSQL") from exc
    pool = _get_pool(dsn, namespace) if pooled else None
    raw = pool.getconn() if pool else psycopg.connect(dsn, autocommit=True)
    db = PostgresConnection(raw, namespace, pool)
    key = ("postgres:" + dsn + ":" + namespace, initialize)
    try:
        with _lock:
            schema = _SCHEMAS[namespace]
            if key not in _ready:
                # Take the store's transaction lock before creating the schema.
                # Separate workers can otherwise race on the first CREATE.
                with db:
                    raw.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
                    raw.execute(f"SET search_path TO {schema}")
                    initialize(db)
                _ready.add(key)
            else:
                raw.execute(f"SET search_path TO {schema}")
        return db
    except Exception:
        db.close()
        raise


def connect(path: Path, initialize: Callable, namespace: str | None = None) -> sqlite3.Connection | PostgresConnection:
    """Open a short-lived connection and initialize each store once per process."""
    dsn = os.getenv("LEARNER_DATABASE_URL")
    if dsn and namespace:
        return connect_postgres(dsn, namespace, initialize, pooled=True)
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
