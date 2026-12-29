"""Back up or verify Get It? PostgreSQL data using native PostgreSQL tools.

Use your provider's managed backups and point-in-time recovery as the primary
mechanism. This optional portable archive covers only the three app schemas.
Requires psycopg and matching PostgreSQL pg_dump, pg_restore and psql binaries.
The source and target DSNs are read from environment variables, never argv.

  python -m tools.postgres_archive backup --output backup.zip --pg-bin /path/to/bin
  python -m tools.postgres_archive verify --archive backup.zip
  python -m tools.postgres_archive restore --archive backup.zip --fresh-target --pg-bin /path/to/bin
  python -m tools.postgres_archive verify --archive backup.zip --target

Set LEARNER_DATABASE_URL to the source and RESTORE_POSTGRES_DSN to a newly
created, empty, dedicated target database. Do not allow other connections to
the target during restore. Override variable names with --source-dsn-env and
--target-dsn-env. Restore commits only after schema, row-count and content
checks pass. Owners, grants, other schemas, cluster settings and extensions
are not included. Keep the archive private and test restore before relying on it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

SCHEMAS = ("constructed_memory", "constructed_brains", "constructed_usage")
SCHEMA_SQL = "'constructed_memory','constructed_brains','constructed_usage'"
FORMAT = 1
CHUNK = 1024 * 1024

# These application schemas currently contain ordinary tables and indexes.
# Reject unsupported objects so the manifest cannot silently omit their data.
UNSUPPORTED = f"""SELECT n.nspname, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
    WHERE n.nspname IN ({SCHEMA_SQL}) AND c.relkind NOT IN ('r','i')
    UNION ALL SELECT n.nspname, p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
    WHERE n.nspname IN ({SCHEMA_SQL})
    UNION ALL SELECT n.nspname, t.typname FROM pg_type t JOIN pg_namespace n ON n.oid=t.typnamespace
    WHERE n.nspname IN ({SCHEMA_SQL}) AND t.typtype <> 'c' AND t.typelem=0
    UNION ALL SELECT n.nspname, g.tgname FROM pg_trigger g JOIN pg_class c ON c.oid=g.tgrelid
    JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname IN ({SCHEMA_SQL}) AND NOT g.tgisinternal"""

CATALOG = {
    "schemas": f"SELECT nspname AS name FROM pg_namespace WHERE nspname IN ({SCHEMA_SQL})",
    "tables": f"""SELECT n.nspname AS schema_name, c.relname AS table_name, c.relpersistence AS persistence,
        c.relrowsecurity AS row_security, c.relforcerowsecurity AS force_row_security
        FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname IN ({SCHEMA_SQL}) AND c.relkind='r'""",
    "columns": f"""SELECT n.nspname AS schema_name, c.relname AS table_name, a.attname AS column_name,
        a.attnum AS position, format_type(a.atttypid,a.atttypmod) AS type_name, a.attnotnull AS not_null,
        a.attidentity AS identity_kind, a.attgenerated AS generated_kind, pg_get_expr(d.adbin,d.adrelid) AS default_expr,
        CASE WHEN a.attcollation=0 THEN NULL ELSE cn.nspname||'.'||co.collname END AS collation_name
        FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        LEFT JOIN pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum
        LEFT JOIN pg_collation co ON co.oid=a.attcollation LEFT JOIN pg_namespace cn ON cn.oid=co.collnamespace
        WHERE n.nspname IN ({SCHEMA_SQL}) AND c.relkind='r' AND a.attnum>0 AND NOT a.attisdropped""",
    "constraints": f"""SELECT n.nspname AS schema_name, c.relname AS table_name, k.conname AS name,
        pg_get_constraintdef(k.oid,true) AS definition, k.convalidated AS validated
        FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname IN ({SCHEMA_SQL})""",
    "indexes": f"""SELECT n.nspname AS schema_name, c.relname AS table_name, i.relname AS name,
        pg_get_indexdef(i.oid) AS definition FROM pg_index x JOIN pg_class i ON i.oid=x.indexrelid
        JOIN pg_class c ON c.oid=x.indrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname IN ({SCHEMA_SQL})""",
}

FRESH = """NOT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname NOT IN ('pg_catalog','information_schema','public')
        AND left(nspname,3)<>'pg_')
    AND NOT EXISTS (SELECT 1 FROM pg_depend d JOIN pg_namespace n ON n.oid=d.refobjid
        WHERE d.refclassid='pg_namespace'::regclass AND n.nspname='public')
    AND NOT EXISTS (SELECT 1 FROM pg_largeobject_metadata)
    AND NOT EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public')
    AND NOT EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public')
    AND NOT EXISTS (SELECT 1 FROM pg_type t JOIN pg_namespace n ON n.oid=t.typnamespace WHERE n.nspname='public')
    AND NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname<>'plpgsql')
    AND NOT EXISTS (SELECT 1 FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid())"""


def catalog_query(query):
    return f'''SELECT coalesce(jsonb_agg(to_jsonb(q) ORDER BY to_jsonb(q)::text COLLATE "C"),'[]'::jsonb)
        FROM ({query}) q'''


def checksum_query(sql, schema, table):
    # Hash each row, then hash sorted hashes in 256 buckets. The small outer
    # aggregate bounds the final string size, even for large learner tables.
    return sql.SQL('''WITH hashes AS MATERIALIZED (
        SELECT encode(sha256(convert_to(to_jsonb(t)::text,'UTF8')),'hex') AS h FROM {}.{} t
    ), buckets AS (
        SELECT left(h,2) AS bucket, count(*) AS n,
          encode(sha256(convert_to(string_agg(h,'' ORDER BY h COLLATE "C"),'UTF8')),'hex') AS digest
        FROM hashes GROUP BY left(h,2)
    ) SELECT coalesce(sum(n),0)::bigint,
        encode(sha256(convert_to(coalesce(string_agg(bucket||digest,'' ORDER BY bucket COLLATE "C"),''),'UTF8')),'hex')
      FROM buckets''').format(sql.Identifier(schema), sql.Identifier(table))


def snapshot(connection):
    from psycopg import sql

    unsupported = connection.execute(UNSUPPORTED).fetchall()
    if unsupported:
        raise ValueError(f"Unsupported objects in app schemas: {unsupported[:5]}")
    catalog = {name: connection.execute(catalog_query(query)).fetchone()[0] for name, query in CATALOG.items()}
    if {row["name"] for row in catalog["schemas"]} != set(SCHEMAS):
        raise ValueError("All three app schemas must exist before taking a backup.")
    tables = []
    for table in catalog["tables"]:
        schema, name = table["schema_name"], table["table_name"]
        count, digest = connection.execute(checksum_query(sql, schema, name)).fetchone()
        tables.append({"schema": schema, "table": name, "rows": count, "sha256": digest})
    return {"catalog": catalog, "tables": tables}


def configure_snapshot(connection):
    connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    connection.execute("SET LOCAL search_path=pg_catalog")
    connection.execute("SET LOCAL TIME ZONE 'UTC'")
    connection.execute("SET LOCAL extra_float_digits=3")
    connection.execute("SET LOCAL bytea_output='hex'")
    connection.execute("SET LOCAL row_security=off")


def binary(name, directory):
    found = shutil.which(name, path=str(directory)) if directory else shutil.which(name)
    if not found:
        raise ValueError(f"Cannot find {name}. Supply --pg-bin with the PostgreSQL binary directory.")
    return found


def pg_env(dsn):
    from psycopg import pq
    from psycopg.conninfo import conninfo_to_dict

    options = conninfo_to_dict(dsn)
    envvars = {option.keyword.decode(): option.envvar.decode() for option in pq.Conninfo.get_defaults() if option.envvar}
    unsupported = set(options) - set(envvars)
    if unsupported or ("service" in options and len(options) > 1):
        raise ValueError("Use a DSN with libpq environment-compatible options, or a service name alone.")
    return {**os.environ, **{envvars[key]: value for key, value in options.items()}}


def copy_hash(source, target=None):
    digest = hashlib.sha256()
    while block := source.read(CHUNK):
        digest.update(block)
        if target is not None:
            target.write(block)
    return digest.hexdigest()


def error_tail(file):
    file.seek(0, os.SEEK_END)
    file.seek(max(0, file.tell() - 2000))
    return file.read().decode("utf-8", errors="replace").strip()


def backup(dsn, output, pg_dump):
    import psycopg

    output = Path(output)
    created = False
    try:
        with psycopg.connect(dsn, autocommit=True) as connection, connection.transaction():
            configure_snapshot(connection)
            exported, dbname, version = connection.execute("""SELECT pg_export_snapshot(), current_database(),
                current_setting('server_version_num')::int""").fetchone()
            manifest = {"format": FORMAT, "source_database": dbname, "server_major": version // 10000,
                        "created_utc": datetime.now(timezone.utc).isoformat(), **snapshot(connection)}
            args = [pg_dump, "--format=custom", "--no-owner", "--no-privileges", f"--snapshot={exported}",
                    *(f"--schema={schema}" for schema in SCHEMAS)]
            with output.open("xb") as file, zipfile.ZipFile(file, "w", compression=zipfile.ZIP_STORED) as archive:
                created = True
                with tempfile.TemporaryFile() as errors:
                    process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=errors, env=pg_env(dsn))
                    try:
                        with archive.open("database.dump", "w", force_zip64=True) as dest, closing(process.stdout) as src:
                            manifest["dump_sha256"] = copy_hash(src, dest)
                        if process.wait() != 0:
                            raise RuntimeError("pg_dump failed: " + error_tail(errors))
                    finally:
                        if process.poll() is None:
                            process.kill(); process.wait()
                archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, sort_keys=True))
    except BaseException:
        if created:
            output.unlink(missing_ok=True)
        raise
    return manifest


def read_archive(path):
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != ["database.dump", "manifest.json"]:
            raise ValueError("Unexpected archive entries.")
        manifest = json.loads(archive.read("manifest.json"))
        if manifest.get("format") != FORMAT or set(manifest.get("catalog", {})) != set(CATALOG):
            raise ValueError("Unsupported archive manifest.")
        with archive.open("database.dump") as data:
            if copy_hash(data) != manifest.get("dump_sha256"):
                raise ValueError("Archive dump checksum does not match its manifest.")
        return manifest


def assertions(manifest):
    from psycopg import sql

    parts = ["SET LOCAL search_path=pg_catalog;", "SET LOCAL TIME ZONE 'UTC';",
             "SET LOCAL extra_float_digits=3;", "SET LOCAL bytea_output='hex';", "SET LOCAL row_security=off;"]
    for name, query in CATALOG.items():
        expected = sql.Literal(json.dumps(manifest["catalog"][name], ensure_ascii=False))
        parts.append(sql.SQL("SELECT 1 / CASE WHEN ({}) = {}::jsonb THEN 1 ELSE 0 END;").format(
            sql.SQL(catalog_query(query)), expected).as_string())
    for table in manifest["tables"]:
        schema, name = table["schema"], table["table"]
        if schema not in SCHEMAS:
            raise ValueError("Unexpected schema in manifest.")
        query = checksum_query(sql, schema, name)
        parts.append(sql.SQL("SELECT 1 / CASE WHEN (SELECT n = {} AND digest = {} FROM ({}) checked(n,digest)) THEN 1 ELSE 0 END;").format(
            sql.Literal(table["rows"]), sql.Literal(table["sha256"]), query).as_string())
    return "\n".join(parts) + "\n"


def restore(dsn, path, pg_restore, psql):
    import psycopg

    manifest = read_archive(path)
    checks = assertions(manifest)
    with psycopg.connect(dsn, autocommit=True) as connection:
        dbname, version, fresh = connection.execute(f"SELECT current_database(), current_setting('server_version_num')::int, ({FRESH})").fetchone()
        if dbname == manifest["source_database"] or not fresh:
            raise ValueError("Restore requires a different, empty database with no other connections.")
        if version // 10000 != manifest["server_major"]:
            raise ValueError("Restore requires the same PostgreSQL major version as the source.")
    preflight = f"SELECT 1 / CASE WHEN ({FRESH}) THEN 1 ELSE 0 END;\n"
    with (zipfile.ZipFile(path) as archive, archive.open("database.dump") as data,
          tempfile.TemporaryFile() as restore_errors, tempfile.TemporaryFile() as psql_errors):
        dump = subprocess.Popen([pg_restore, "--file=-", "--no-owner", "--no-privileges"],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=restore_errors)
        target = subprocess.Popen([psql, "--no-psqlrc", "--single-transaction", "--set=ON_ERROR_STOP=1", "--quiet", "--file=-"],
                                  stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=psql_errors, env=pg_env(dsn))
        pump_errors = []

        def feed():
            try:
                with closing(dump.stdin):
                    shutil.copyfileobj(data, dump.stdin, CHUNK)
            except Exception as exc:
                pump_errors.append(exc)

        thread = threading.Thread(target=feed, daemon=True)
        thread.start()
        try:
            target.stdin.write(preflight.encode("utf-8"))
            with closing(dump.stdout):
                shutil.copyfileobj(dump.stdout, target.stdin, CHUNK)
            thread.join()
            if dump.wait() or pump_errors:
                raise RuntimeError("pg_restore failed: " + error_tail(restore_errors))
            target.stdin.write(("\n" + checks).encode("utf-8"))
            target.stdin.close()
            if target.wait() != 0:
                raise RuntimeError("Restore or transactional validation failed: " + error_tail(psql_errors))
        except BrokenPipeError as exc:
            target.wait()
            raise RuntimeError("Restore or transactional validation failed: " + error_tail(psql_errors)) from exc
        finally:
            # Never close an unfinished psql input normally, which could commit.
            for process in (target, dump):
                if process.poll() is None:
                    process.kill(); process.wait()
            thread.join(timeout=5)
    return manifest


def verify_target(dsn, manifest):
    import psycopg

    with psycopg.connect(dsn, autocommit=True) as connection, connection.transaction():
        configure_snapshot(connection)
        version = connection.execute("SELECT current_setting('server_version_num')::int").fetchone()[0]
        if version // 10000 != manifest["server_major"]:
            raise ValueError("Verification requires the same PostgreSQL major version as the source.")
        actual = snapshot(connection)
    if actual != {key: manifest[key] for key in ("catalog", "tables")}:
        raise ValueError("Target schema, row counts or checksums differ from the archive.")


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("backup", "restore", "verify"):
        command = sub.add_parser(name)
        if name == "backup":
            command.add_argument("--output", required=True, type=Path)
            command.add_argument("--source-dsn-env", default="LEARNER_DATABASE_URL")
        else:
            command.add_argument("--archive", required=True, type=Path)
            command.add_argument("--target-dsn-env", default="RESTORE_POSTGRES_DSN")
        if name == "restore":
            command.add_argument("--fresh-target", action="store_true", required=True)
        if name == "verify":
            command.add_argument("--target", action="store_true", help="Also compare the target database")
        if name != "verify":
            command.add_argument("--pg-bin", type=Path)
    args = parser.parse_args()

    def dsn(key):
        value = os.getenv(key)
        if not value:
            raise ValueError(f"Set the {key} environment variable.")
        return value

    try:
        if args.command == "backup":
            manifest = backup(dsn(args.source_dsn_env), args.output, binary("pg_dump", args.pg_bin))
        elif args.command == "restore":
            manifest = restore(dsn(args.target_dsn_env), args.archive, binary("pg_restore", args.pg_bin), binary("psql", args.pg_bin))
        else:
            manifest = read_archive(args.archive)
            if args.target:
                verify_target(dsn(args.target_dsn_env), manifest)
        print(json.dumps({"status": "ok", "tables": len(manifest["tables"]),
                          "rows": sum(t["rows"] for t in manifest["tables"])}))
    except (ValueError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
