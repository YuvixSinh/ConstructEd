"""Shared PostgreSQL storage for aggregate, estimated model usage.

The first connection imports the existing file ledger once, if present. Stop
file-backed workers before switching databases and keep that file available to
the first PostgreSQL worker. No prompt, response or learner data is recorded.
"""
from __future__ import annotations

import json
import threading
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from . import storage

USAGE_KEY = "_usage_v1"
USAGE_DAYS = 90
_INIT_LOCK = 381104003
_ready: set[str] = set()
_init_lock = threading.Lock()


class LedgerError(Exception):
    """The shared ledger could not be initialized, read or written."""


def _increment(connection, day, purpose, role, model, values):
    responses, incoming, cached, outgoing, cost = values
    connection.execute("""INSERT INTO constructed_usage.usage_daily
        (day, purpose, role, model, responses, input_tokens, cached_tokens, output_tokens, estimated_usd)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (day, purpose, role, model) DO UPDATE SET
        responses=usage_daily.responses+EXCLUDED.responses,
        input_tokens=usage_daily.input_tokens+EXCLUDED.input_tokens,
        cached_tokens=usage_daily.cached_tokens+EXCLUDED.cached_tokens,
        output_tokens=usage_daily.output_tokens+EXCLUDED.output_tokens,
        estimated_usd=usage_daily.estimated_usd+EXCLUDED.estimated_usd""",
        (day, purpose, role, model, responses, incoming, cached, outgoing, Decimal(str(cost))))


def _import_file(connection, path: Path):
    if not path.is_file():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    for purpose, total in data.items():
        if purpose == USAGE_KEY or not isinstance(total, (float, int)):
            continue
        connection.execute("INSERT INTO constructed_usage.spend_totals VALUES (%s, %s)",
                           (purpose, Decimal(str(total))))
    for day, purposes in data.get(USAGE_KEY, {}).items():
        parsed = date.fromisoformat(day)
        for purpose, roles in purposes.items():
            for role, models in roles.items():
                for model, values in models.items():
                    _increment(connection, parsed, purpose, role, model, (
                        values.get("responses", 0), values.get("input_tokens", 0),
                        values.get("cached_tokens", 0), values.get("output_tokens", 0),
                        values.get("estimated_usd", 0)))


def _initialize(pool, dsn: str, legacy_path: Path):
    with _init_lock:
        if dsn in _ready:
            return
        with pool.connection() as connection, connection.transaction():
            # Coordinate the one-time import across application processes.
            connection.execute("SELECT pg_advisory_xact_lock(%s)", (_INIT_LOCK,))
            connection.execute("CREATE SCHEMA IF NOT EXISTS constructed_usage")
            connection.execute("""CREATE TABLE IF NOT EXISTS constructed_usage.ledger_meta (
                key TEXT PRIMARY KEY, value TEXT NOT NULL)""")
            connection.execute("""CREATE TABLE IF NOT EXISTS constructed_usage.spend_totals (
                purpose TEXT PRIMARY KEY, estimated_usd NUMERIC NOT NULL)""")
            connection.execute("""CREATE TABLE IF NOT EXISTS constructed_usage.usage_daily (
                day DATE NOT NULL, purpose TEXT NOT NULL, role TEXT NOT NULL, model TEXT NOT NULL,
                responses BIGINT NOT NULL, input_tokens BIGINT NOT NULL, cached_tokens BIGINT NOT NULL,
                output_tokens BIGINT NOT NULL, estimated_usd NUMERIC NOT NULL,
                PRIMARY KEY (day, purpose, role, model))""")
            imported = connection.execute("SELECT 1 FROM constructed_usage.ledger_meta WHERE key='initialized'").fetchone()
            if not imported:
                _import_file(connection, legacy_path)
                connection.execute("INSERT INTO constructed_usage.ledger_meta VALUES ('initialized', '1')")
        _ready.add(dsn)


class PostgresLedger:
    def __init__(self, dsn: str, legacy_path: str | Path):
        self.dsn, self.legacy_path = dsn, Path(legacy_path)

    def _pool(self):
        # Reuse the application's bounded pools and shutdown lifecycle.
        pool = storage._get_pool(self.dsn, "usage")
        _initialize(pool, self.dsn, self.legacy_path)
        return pool

    def total(self, purpose: str) -> float:
        try:
            with self._pool().connection() as connection:
                row = connection.execute("SELECT estimated_usd FROM constructed_usage.spend_totals WHERE purpose=%s",
                                         (purpose,)).fetchone()
                return float(row[0]) if row else 0.0
        except Exception as exc:
            raise LedgerError("Shared usage ledger is unavailable") from exc

    def add(self, day: date, purpose: str, role: str, model: str, values: tuple):
        try:
            with self._pool().connection() as connection, connection.transaction():
                connection.execute("""INSERT INTO constructed_usage.spend_totals VALUES (%s, %s)
                    ON CONFLICT (purpose) DO UPDATE SET
                    estimated_usd=spend_totals.estimated_usd+EXCLUDED.estimated_usd""",
                    (purpose, Decimal(str(values[4]))))
                _increment(connection, day, purpose, role, model, values)
                connection.execute("DELETE FROM constructed_usage.usage_daily WHERE day < %s",
                                   (day - timedelta(days=USAGE_DAYS - 1),))
        except Exception as exc:
            raise LedgerError("Shared usage ledger is unavailable") from exc

    def snapshot(self) -> dict:
        """Return the same aggregate shape as the local JSON ledger."""
        try:
            with self._pool().connection() as connection, connection.transaction():
                connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                totals = connection.execute("SELECT purpose, estimated_usd FROM constructed_usage.spend_totals").fetchall()
                rows = connection.execute("""SELECT day, purpose, role, model, responses, input_tokens,
                    cached_tokens, output_tokens, estimated_usd FROM constructed_usage.usage_daily
                    ORDER BY day, purpose, role, model""").fetchall()
            data = {purpose: float(cost) for purpose, cost in totals}
            history = data[USAGE_KEY] = {}
            for day, purpose, role, model, responses, incoming, cached, outgoing, cost in rows:
                history.setdefault(day.isoformat(), {}).setdefault(purpose, {}).setdefault(role, {})[model] = {
                    "responses": responses, "input_tokens": incoming, "cached_tokens": cached,
                    "output_tokens": outgoing, "estimated_usd": float(cost)}
            return data
        except Exception as exc:
            raise LedgerError("Shared usage ledger is unavailable") from exc
