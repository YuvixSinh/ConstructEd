"""Copy an offline SQLite learner store into empty PostgreSQL schemas.

The preview reads source files only. Stop the application before executing a
copy. The curriculum catalogue remains in SQLite.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from contextlib import closing, ExitStack
from pathlib import Path

MARKERS = {"progress_migrations", "review_migrations", "topic_link_migrations"}
IDENTIFIER = re.compile(r"^[a-z_][a-z_0-9]*$")


def source_tables(db: sqlite3.Connection) -> dict[str, int]:
    tables = [row[0] for row in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    if any(not IDENTIFIER.fullmatch(name) for name in tables):
        raise ValueError("Unexpected source table name")
    return {name: db.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            for name in tables if name not in MARKERS}


def open_source(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise FileNotFoundError(path)
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    db.execute("BEGIN")
    return db


def plan(paths: dict[str, Path]) -> dict:
    with ExitStack() as stack:
        return {kind: source_tables(stack.enter_context(closing(open_source(path))))
                for kind, path in paths.items()}


def migrate(paths: dict[str, Path], dsn: str) -> dict:
    import psycopg
    from psycopg import sql
    from app import brains, memory, storage

    initializers = {"memory": memory._initialize, "brains": brains._initialize}
    schemas = {"memory": "constructed_memory", "brains": "constructed_brains"}
    if paths.keys() != initializers.keys():
        raise ValueError("Both memory and brains sources are required")
    # Check existing data before schema initialization can run any backfills.
    with psycopg.connect(dsn) as preflight:
        for schema in schemas.values():
            tables = preflight.execute("""SELECT table_name FROM information_schema.tables
                WHERE table_schema=%s AND table_type='BASE TABLE'""", (schema,)).fetchall()
            for (table,) in tables:
                if table in MARKERS:
                    continue
                query = sql.SQL("SELECT COUNT(*) FROM {}.{}").format(sql.Identifier(schema), sql.Identifier(table))
                if preflight.execute(query).fetchone()[0]:
                    raise ValueError(f"Target must be empty: {schema}.{table}")
    # Initialize the target schemas with the same definitions as the app.
    for kind, initialize in initializers.items():
        with closing(storage.connect_postgres(dsn, kind, initialize)):
            pass
    with ExitStack() as stack:
        sources = {kind: stack.enter_context(closing(open_source(path))) for kind, path in paths.items()}
        inventory = {kind: source_tables(db) for kind, db in sources.items()}
        target = stack.enter_context(psycopg.connect(dsn))
        # One transaction covers both schemas. A failed copy rolls back both.
        for kind, tables in inventory.items():
            schema = schemas[kind]
            columns_by_table = {}
            for table, count in tables.items():
                columns = target.execute("""SELECT column_name, data_type FROM information_schema.columns
                    WHERE table_schema=%s AND table_name=%s ORDER BY ordinal_position""", (schema, table)).fetchall()
                if not columns:
                    raise ValueError(f"Target table missing: {schema}.{table}")
                columns_by_table[table] = dict(columns)
            existing = target.execute("""SELECT table_name FROM information_schema.tables
                WHERE table_schema=%s AND table_type='BASE TABLE'""", (schema,)).fetchall()
            missing = {table for (table,) in existing} - set(tables) - MARKERS
            if missing:
                raise ValueError(f"Source {kind} needs an application schema upgrade first: {sorted(missing)}")
            for (table,) in existing:
                if table in MARKERS:
                    continue
                query = sql.SQL("SELECT COUNT(*) FROM {}.{}").format(sql.Identifier(schema), sql.Identifier(table))
                if target.execute(query).fetchone()[0]:
                    raise ValueError(f"Target must be empty: {schema}.{table}")
            for table in tables:
                source = sources[kind]
                names = [row[1] for row in source.execute(f'PRAGMA table_info("{table}")')]
                if set(names) != set(columns_by_table[table]):
                    raise ValueError(f"Column mismatch: {schema}.{table}; upgrade the source first")
                query = sql.SQL("INSERT INTO {}.{} ({}) VALUES ({})").format(
                    sql.Identifier(schema), sql.Identifier(table),
                    sql.SQL(", ").join(map(sql.Identifier, names)),
                    sql.SQL(", ").join(sql.Placeholder() for _ in names))
                rows = source.execute(f'SELECT * FROM "{table}"')
                with target.cursor() as cursor:
                    while batch := rows.fetchmany(250):
                        converted = [tuple(value.encode("utf-8") if isinstance(value, str)
                                           and columns_by_table[table][name] == "bytea" else value
                                           for name, value in zip(names, row)) for row in batch]
                        cursor.executemany(query, converted)
                check = sql.SQL("SELECT COUNT(*) FROM {}.{}").format(sql.Identifier(schema), sql.Identifier(table))
                if target.execute(check).fetchone()[0] != tables[table]:
                    raise ValueError(f"Row count mismatch: {schema}.{table}")
        return inventory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--memory", type=Path, default=Path(os.getenv("MEMORY_DB", ".local/memory.sqlite3")))
    parser.add_argument("--brains", type=Path, default=Path(os.getenv("BRAINS_DB", ".local/brains.sqlite3")))
    parser.add_argument("--execute", action="store_true", help="Copy to the empty target schemas")
    args = parser.parse_args()
    paths = {"memory": args.memory, "brains": args.brains}
    if args.execute:
        dsn = os.getenv("LEARNER_DATABASE_URL", "").strip()
        if not dsn:
            parser.error("Set LEARNER_DATABASE_URL for the target database")
        result = migrate(paths, dsn)
    else:
        result = plan(paths)
    print(json.dumps({"mode": "copied" if args.execute else "preview", "tables": result}, indent=2))


if __name__ == "__main__":
    main()
