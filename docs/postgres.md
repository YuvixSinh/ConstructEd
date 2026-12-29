# PostgreSQL learner storage

PostgreSQL is optional. Without `LEARNER_DATABASE_URL`, the app continues to use the two SQLite learner files and a local spending ledger. With it, learner memory, lesson history and aggregate usage use the `constructed_memory`, `constructed_brains` and `constructed_usage` schemas. The curriculum remains a local SQLite catalogue. PostgreSQL 17 is covered by integration tests.

## New installation

Install `requirements-postgres.txt`, then set `LEARNER_DATABASE_URL` in the application environment. The database user needs to create the three application schemas and their tables on first startup. Use UTF-8 database encoding and a direct database connection. Lesson coordination uses session-scoped database connections. Start with one worker, check `/api/ready`, a teaching turn, a note, a review and lesson history, then verify the intended worker count on the target host.

The connection pool is bounded per logical store. `LEARNER_DB_POOL_SIZE` defaults to 8. Teaching-memory writes for different bots can overlap. Writes for the same bot and global store operations are coordinated. Other write paths still take the global store lock. PostgreSQL workers share active-lesson coordination and the estimated usage ledger. Background workers recover pending lesson steps after a 30-second grace period. A provider call interrupted by a crash may be repeated.

`LESSON_GUARD_CONNECTIONS` defaults to 16 dedicated connections per worker. Each worker can also open three pools of up to `LEARNER_DB_POOL_SIZE` connections. Budget for at most `workers × (3 × pool size + guard connections)` per application instance, plus administration and other clients. The optional blueprint uses two workers, pool size four and eight guard connections, for a maximum of 40 application connections. This is a ceiling, not expected steady-state usage. Load-test on the target host before admitting a large cohort.

## Move an existing SQLite installation

1. Stop the application and make an offline backup of the SQLite stores and spending ledger. With PostgreSQL disabled, initialize both stores with the current code using `python -c "from app import memory, brains; memory.connect().close(); brains.connect().close()"`. This applies any SQLite schema upgrades. Keep the backup until migration is verified.
2. Create an empty PostgreSQL database and install `requirements-postgres.txt`. Set `LEARNER_DATABASE_URL` to the target database in the environment used for migration. Keep the original SQLite paths available.
3. Preview the source inventory with `python -m tools.migrate_postgres`. Pass `--memory` and `--brains` if the files are outside `.local/` or the corresponding environment variables.
4. Run `python -m tools.migrate_postgres --execute` while the application remains stopped. The tool refuses nonempty target data tables and copies both stores in one target transaction. Schema creation may remain after a failed copy. The preview and result contain counts only.
5. Make the original `SPEND_PATH` JSON file available to the first PostgreSQL worker. The shared usage schema imports it once. Start one worker with the same `LEARNER_DATABASE_URL`. Pending teaching-memory updates and active-turn retry receipts are copied with lesson history. The worker replays pending updates without another model call. Check notes, references, reviews, lesson history and usage totals against the original. Keep the original files until the checks and a PostgreSQL backup and restore exercise succeed.

The learner migration does not copy the curriculum or spending ledger. The curriculum is regenerated from the seed when needed. The first shared-ledger access imports the configured JSON ledger once. Do not run the SQLite and PostgreSQL versions concurrently against changing learner data. The SQLite backup tool does not back up PostgreSQL. Use the database provider's backup and restore facilities.

## Portable archive

Use managed backups and point-in-time recovery as the primary recovery method. The optional archive tool requires matching PostgreSQL major-version `pg_dump`, `pg_restore` and `psql` binaries. It covers the three app schemas and excludes owners, grants, extensions, other schemas and cluster settings.

With `LEARNER_DATABASE_URL` set to the source, create and verify a new archive. If the tools are not on PATH, add `--pg-bin` followed by the client binary directory to the backup and restore commands.

```powershell
python -m tools.postgres_archive backup --output backup.zip
python -m tools.postgres_archive verify --archive backup.zip
```

For a restore exercise, set `RESTORE_POSTGRES_DSN` to a different, newly created empty database of the same PostgreSQL major version. Keep all other clients disconnected from that target. The restore validates schema, row counts and content checksums before committing.

```powershell
python -m tools.postgres_archive restore --archive backup.zip --fresh-target
python -m tools.postgres_archive verify --archive backup.zip --target
```

The archive contains learner data. Store it privately outside the service disk and test recovery regularly. Creating the snapshot and checksums scans all rows and holds a database snapshot open, so schedule it with the target workload in mind.

## Integration checks

The test suite normally runs without PostgreSQL. To run the additional integration tests, install `requirements-postgres.txt` and set `TEST_POSTGRES_DSN` to a disposable PostgreSQL 17 instance. The migration test creates and removes its own uniquely named temporary database, so its test connection must permit database creation. Never point integration tests at a production database. GitHub Actions runs these checks with a disposable service.

The synthetic benchmark also creates and removes its own database. With `TEST_POSTGRES_DSN` set to a disposable instance, run `python -m tools.benchmark_postgres --profiles 20 --topics 100 --ideas 10 --requests 120 --workers 8`.

One local PostgreSQL 17.12 run with 20,000 synthetic ideas recorded graph p95 17 ms, recall p95 55 ms and review write p95 47 ms, at about 103 mixed iterations per second. It measured direct database operations on the development machine. It does not establish HTTP throughput, model latency or production capacity. Results vary with hardware and connection latency.

To measure teaching-write contention, run `python -m tools.benchmark_teaching_writes --workers 6 --writes-per-worker 10 --ideas 6 --repeats 2 --pool-size 8` against a disposable PostgreSQL instance. The tool creates and removes a uniquely named database. On one local run, distinct-bot writes achieved 310–404 writes/s against 219–241 writes/s for a synthetic serialized control. The comparison excludes model calls and background note processing. Same-bot writes still serialize. These small synthetic measurements do not establish production capacity.

For HTTP-level measurements, run `python -m tools.benchmark_http --postgres --workers 2 --profiles 12 --reads 2 --concurrency 6` with `TEST_POSTGRES_DSN` set to a disposable instance. The tool starts independent local workers, routes requests across them and removes its temporary database. One local run completed 12 quick lessons and 144 requests without errors at approximately 149 requests/s, with teaching p95 around 148 ms. It used an immediate fake model and a small dataset. Real provider latency, larger histories and remote database latency are excluded.

A second run with 24 profiles, 12 concurrent clients, four read cycles and a 100 ms simulated model delay completed 24 lessons and 432 requests without errors. Teaching p95 was 271 ms and notes p95 was 36 ms. The workload mix differs from the first run, so the overall requests-per-second figures are not directly comparable.
