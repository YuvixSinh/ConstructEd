# PostgreSQL learner storage

PostgreSQL is optional. Without `LEARNER_DATABASE_URL`, the app continues to use the two SQLite learner files. With it, learner memory and lesson history use the `constructed_memory` and `constructed_brains` schemas in the configured database. The curriculum remains a local SQLite catalogue. PostgreSQL 17 is covered by integration tests.

## New installation

Install `requirements-postgres.txt` alongside the normal application requirements, then set `LEARNER_DATABASE_URL` in the application environment. The database user needs to create the two application schemas and their tables on first startup. Use UTF-8 database encoding. Start one application worker and check `/api/ready`, a teaching turn, a note, a review and lesson history.

The connection pool is bounded per logical store. `LEARNER_DB_POOL_SIZE` defaults to 8. Teaching-memory writes for different bots can overlap. Writes for the same bot and global store operations are coordinated. Other write paths still take the global store lock. PostgreSQL can provide managed storage and more concurrent reads, but the application has not been validated for multi-worker deployment. Active lessons, the background worker and estimated spending still depend on one process. Test the intended workload on the deployment host before admitting a large cohort.

## Move an existing SQLite installation

1. Stop the application and make an offline backup of the SQLite stores and spending ledger. With PostgreSQL disabled, initialize both stores with the current code using `python -c "from app import memory, brains; memory.connect().close(); brains.connect().close()"`. This applies any SQLite schema upgrades. Keep the backup until migration is verified.
2. Create an empty PostgreSQL database and install `requirements-postgres.txt`. Set `LEARNER_DATABASE_URL` to the target database in the environment used for migration. Keep the original SQLite paths available.
3. Preview the source inventory with `python -m tools.migrate_postgres`. Pass `--memory` and `--brains` if the files are outside `.local/` or the corresponding environment variables.
4. Run `python -m tools.migrate_postgres --execute` while the application remains stopped. The tool refuses nonempty target data tables and copies both stores in one target transaction. Schema creation may remain after a failed copy. The preview and result contain counts only.
5. Start one worker with the same `LEARNER_DATABASE_URL`. Check notes, references, reviews and lesson history against the original. Keep the original files until the checks and a PostgreSQL backup and restore exercise succeed.

The migration does not copy the curriculum or spending ledger. Preserve their existing paths separately. Do not run the SQLite and PostgreSQL versions concurrently against changing learner data. The SQLite backup tool does not back up PostgreSQL. Use the database provider's backup and restore facilities.

## Integration checks

The test suite normally runs without PostgreSQL. To run the additional integration tests, install `requirements-postgres.txt` and set `TEST_POSTGRES_DSN` to a disposable PostgreSQL 17 instance. The migration test creates and removes its own uniquely named temporary database, so its test connection must permit database creation. Never point integration tests at a production database. GitHub Actions runs these checks with a disposable service.

The synthetic benchmark also creates and removes its own database. With `TEST_POSTGRES_DSN` set to a disposable instance, run `python -m tools.benchmark_postgres --profiles 20 --topics 100 --ideas 10 --requests 120 --workers 8`.

One local PostgreSQL 17.12 run with 20,000 synthetic ideas recorded graph p95 17 ms, recall p95 55 ms and review write p95 47 ms, at about 103 mixed iterations per second. It measured direct database operations on the development machine. It does not establish HTTP throughput, model latency or production capacity. Results vary with hardware and connection latency.

To measure teaching-write contention, run `python -m tools.benchmark_teaching_writes --workers 6 --writes-per-worker 10 --ideas 6 --repeats 2 --pool-size 8` against a disposable PostgreSQL instance. The tool creates and removes a uniquely named database. On one local run, distinct-bot writes achieved 310–404 writes/s against 219–241 writes/s for a synthetic serialized control. The comparison excludes model calls and background note processing. Same-bot writes still serialize. These small synthetic measurements do not establish production capacity.
