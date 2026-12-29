# Synthetic performance measurements

Measured locally on 29 December 2026 with a disposable PostgreSQL 17 instance.
The benchmark used 30 synthetic profiles, 100 topics per profile, eight ideas
per topic and eight workers. It seeded 24,000 nodes and ran 200 iterations.
The machine also ran tests during part of the measurement.

| Operation | Median | 95th percentile |
| --- | ---: | ---: |
| Graph preview | 8.53 ms | 13.91 ms |
| Related-idea recall | 22.37 ms | 30.19 ms |
| Review-schedule write | 10.83 ms | 19.10 ms |

The workload completed 168.12 iterations per second after seeding. Each
iteration includes all three operations. This measures local database work
over a synthetic dataset. It excludes HTTP, model latency, full teaching
snapshots, public deployment infrastructure and long-running load.

Reproduce on a disposable PostgreSQL instance with
`TEST_POSTGRES_DSN` set and run
`python -m tools.benchmark_postgres --profiles 30 --topics 100 --ideas 8 --requests 200 --workers 8`.
The benchmark creates and removes its own uniquely named database.

The synthetic long-lesson context benchmark estimated full-lesson prompt
input at 5,208 tokens before bounded context and 1,694 after the combined
teaching turn. The estimate uses four characters per token. Provider usage
records give the actual token counts for live requests. Both quick and full
lessons now use one model request per teaching turn.

## Local HTTP workload

Two application workers shared a disposable PostgreSQL 17 database. The
synthetic run used 32 profiles, 12 concurrent clients, ten read cycles per
profile and 50 ms of simulated model latency per teaching call. It completed
1,152 HTTP requests and 32 lessons without errors in 3.895 seconds.

| Operation | Median | 95th percentile |
| --- | ---: | ---: |
| Teaching | 103.83 ms | 197.54 ms |
| Notes reads | 36.18 ms | 132.90 ms |
| Quick check | 100.88 ms | 193.88 ms |

The observed aggregate rate was 295.75 requests per second for this
read-heavy local mix. This short run does not establish production capacity.
It excludes live provider latency, public networking and sustained traffic.

With `TEST_POSTGRES_DSN` set to a disposable instance, run
`python -m tools.benchmark_http --postgres --workers 2 --profiles 32 --reads 10 --concurrency 12 --model-delay 0.05`.
The tool creates and drops a uniquely named temporary database.

## Independent-check history

Run `python -m tools.benchmark_outcome_progress --profiles 10 --checks 1000 --requests 100 --workers 8`
to measure a bounded progress overview and an older-check page on isolated
synthetic SQLite data. The local run seeded 10,000 studies and 20,000 results.
The overview measured 33.27 ms p95 and the older-check page 6.71 ms p95 across
100 iterations. This measures direct database and application calls, including
connection setup. It excludes HTTP, concurrent writes and live hosting.

## Repeated practice history

Run `python -m tools.benchmark_progress_history --topics 30 --repeats 1000 --requests 10`
to measure the overview with repeated taught, review and worked-practice
attempts in isolated SQLite stores. On the development machine the median
fell from 131.49 ms to 64.08 ms and p95 from 166.46 ms to 68.61 ms after
replacing history window ranking with indexed latest-row lookups. These are
short direct-call measurements, excluding HTTP, concurrent writes and hosting.
Counts still scan the relevant index entries, so larger histories require
measurement on the intended deployment.
