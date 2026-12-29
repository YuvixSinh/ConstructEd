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
