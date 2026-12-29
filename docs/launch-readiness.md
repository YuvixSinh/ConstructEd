# Launch readiness

## Pilot decision and remaining evidence

The initial audience is KS3, GCSE and A-level learners. The pilot offers three
free 15-minute teaching sessions when `PILOT_TRIAL_ENABLED=true`. Two paid tiers
are planned and their prices and entitlements remain undecided. The browser
profile is not a cross-device account. See [the market update](market-update-2026-12-29.md)
and [independent checks](learning-checks.md).

The current product supports independent learner checks, traceable teaching
evidence, focused repair questions, typed linear-equation feedback, optional
teaching help and confirmation of flagged drawing interpretations. See
[focused learning tools](focused-learning-tools.md). These features have not
been validated by a representative teacher or learner study. Before a broad
launch, review subject accuracy and accessibility with learners and teachers,
run a consented pilot, measure delayed follow-up and voluntary return, and test
target-host capacity and actual provider costs. Establish durable accounts,
support and paid fulfilment before selling recurring access. The current
synthetic load results are recorded in [performance](performance-2026-12-29.md).

## Current scope

The app supports a controlled pilot with persistent SQLite storage or a PostgreSQL deployment with coordinated workers. It has a teaching loop, local incremental notes, personal annotations, topic-scoped references, self-rated scheduled recall, a dated revision planner, saved lesson history and optional scored bot checks. References can be pasted or extracted from PDF, DOCX and TXT files in the browser. The learner's own recall and ratings do not generate leaderboard points. References are available as local excerpts and never enter a model prompt automatically.

An optional learner check sends a selected reference to Gemini only after explicit consent. Questions are cached by reference version, and answers are scored locally. Exact quote matching does not verify question quality. Have subject specialists review generated checks before using them to measure learning outcomes.

Full bot checks generate and verify separate papers before and after teaching. This uses additional model calls compared with quick recall. Measure actual usage and cost during the pilot. Exact repeats are rejected against the learner's saved topic history, while semantic paraphrases can still occur.

The optional curriculum study guide makes a model request only when a guide is first requested for a catalogue scope. The shared cache contains generated curriculum content and no learner notes. Review generated explanations and worked examples for accuracy before relying on them.

GCSE maths fractions and linear equations, and A-level differentiation, include original reference notes and 24 locally marked practice questions each, with worked explanations and saved attempts. Other topics can use the existing taught-note, reference and practice workflows. The product has not been demonstrated to improve independent learning outcomes or convert paying users. The [market research](market-competition.md) and [demand analysis](market-demand.md) define an initial paid-pilot experiment. A broad commercial launch remains unvalidated.

## Deployment

The root `render.yaml` is a free preview. Its filesystem is ephemeral. The optional [persistent blueprint](../deploy/render-persistent.yaml) uses a paid Render instance and disk. Applying it can incur hosting charges. Review the plan, disk size and current [Render disk documentation](https://render.com/docs/disks) before provisioning. No infrastructure was provisioned as part of this work.

Use the persistent blueprint as the Render blueprint file, or configure the equivalent service settings. It mounts `/var/data` and places the SQLite databases and spending ledger there. Supply the Gemini key in the deployment environment. The SQLite service runs one Uvicorn worker. A restart can recover saved open lessons within their two-hour lifetime.

The optional [PostgreSQL blueprint](../deploy/render-postgres.yaml) defines a paid web service and database with two workers. Select that file as the Blueprint path and review the proposed resources and costs before deploying. It uses the database's direct connection string and a local, regenerable curriculum catalogue. Existing data must be migrated separately. The [PostgreSQL guide](postgres.md) covers connection budgets and migration. No hosting resources were provisioned during this work. [Render Blueprint reference](https://render.com/docs/blueprint-spec)

`/api/ready` checks the data stores and initializes the catalogue. `/api/health` reports whether live teaching is available. Availability also depends on the configured spending limit. The default $2.50 limit is cumulative and stops new model calls when exhausted. In-flight calls can take the estimate above that limit. An operator must choose an appropriate budget and reconcile the ledger with provider billing. This estimate is not a provider-enforced spending cap.

Run `python -m tools.usage_report` to inspect the last 30 days of locally recorded token and cost estimates by role and model. Use `--from-date` and `--through-date` for another UTC date range. The ledger retains 90 days of aggregate usage and a lifetime spending total. Period totals cover responses with provider usage metadata only. Failed requests, missing metadata and usage before this feature are excluded. Reconcile with provider billing before making cost decisions.

SQLite uses WAL for the learner stores and serializes writes. The persistent disk is attached to one instance. The [PostgreSQL backend](postgres.md) provides shared lesson coordination, estimated usage accounting and bounded connection pools. Teaching-memory writes can overlap across bots. Other write paths still serialize per store. Test the intended traffic on the target host before admitting a large cohort. Provider latency, connection limits and process-local request limits affect real capacity.

## Data operations

The profile menu exports the browser profile's saved lessons, notes, references, reviews, practice and feedback as JSON. It can delete the corresponding live learner records across both stores. Deletion is retried after a partial failure. A completed deletion retains a SHA-256 digest of the random profile identifier and timestamps so an old tab cannot recreate the deleted profile. Pending recovery temporarily retains the identifier. This operation does not erase existing backups, provider records or manually recorded pilot offers. Set and communicate separate retention periods for those systems.

For SQLite, create a backup to a new directory with the app's configured paths:

```powershell
.\.venv\Scripts\python.exe -m tools.backup_data --output backups/pilot-2026-12-29
```

The tool uses SQLite's online backup API for each database, checks each copy and includes the spending ledger when present. Each database is consistent individually. The set is not an atomic cross-database snapshot. Store backups outside the service disk and exercise a restore into a separate environment. For a coordinated restore, stop the app, restore the copies to the configured paths in the new environment and start a single worker. Keep the original data until the restored history has been checked.

For PostgreSQL, use the provider's managed backups and point-in-time recovery as the primary method. The SQLite tool does not include the PostgreSQL schemas. An optional portable archive tool is described in the [PostgreSQL guide](postgres.md#portable-archive).

Browser-local profile identifiers are not cross-device accounts. Clearing browser storage can remove access to a profile. A reset clears topic memory, reviews and leaderboard points, while preserving lesson history and separately saved course references. These retention behaviours matter when designing a pilot.

The aggregate pilot report reads existing lesson records without printing profile identifiers:

```powershell
.\.venv\Scripts\python.exe -m tools.pilot_report
```

It reports lesson completion and week-two returns only for profiles with a full 14-day observation window after their first completion. Payment and refund data can be recorded manually with the pilot sales tool and must be reconciled with actual payment records. Browser-local profiles can undercount or split a person across devices.

The optional in-app pilot survey records usefulness, intended reuse, a UK-pound monthly price range and the main obstacle. Responses are linked to the browser profile and can be edited or removed. Run `python -m tools.feedback_report` for aggregate counts without profile identifiers. Survey responses are self-selected statements of intent. They do not establish actual purchases or retention.

Record actual paid-pilot offers and externally received payments with the operator CLI. Use a non-personal cohort label and record one offer per participant. The tool never collects or transfers money.

```powershell
$offer = python -m tools.pilot_sales offer --cohort alevel-dec --price-pence 400 | ConvertFrom-Json
python -m tools.pilot_sales purchase --offer-id $offer.offer_id --amount-pence 400
python -m tools.pilot_sales refund --offer-id $offer.offer_id --total-pence 100
python -m tools.pilot_sales report
```

Use the returned offer ID for subsequent entries. Refund amounts are cumulative. The report groups actual recorded offers and purchases by cohort and offered price, and shows gross and net receipts after recorded refunds. Supply `--date YYYY-MM-DD` for past events. Keep participant identities and payment details outside this tool. Manual entries require reconciliation with the payment records.

## Optional hosted paid pilot

The offer is hidden by default. To enable it, configure all six variables from
`.env.example` in the deployment environment. Use a published terms page, a
working support address and a one-time GBP Stripe Payment Link for the exact
displayed price and offer. Check the provider configuration and fulfilment
arrangements before inviting learners. Use a new cohort label when the offer
terms change. The app does not verify the price configured at Stripe.

Opening the offer creates a random reference once per browser profile, cohort
and price. The hosted link passes that reference as `client_reference_id` for
manual reconciliation. See [Stripe's link parameter documentation](https://docs.stripe.com/payment-links/url-parameters).
Use `python -m tools.pilot_sales purchase` and `refund` with the existing
reference after checking the provider records. Do not create a second offer
with the CLI for the same checkout. An opened offer is not a payment or a
unique person. Payment confirmation, fulfilment and refunds remain operator
tasks. The app has no automated paid entitlements, subscriptions or cross-device
accounts. Profile deletion removes the local reference-to-profile mapping while
retaining the separate financial offer record.

## Measured local workload

The benchmark creates temporary synthetic SQLite databases. It measures direct graph preview, indexed recall and a small review write, with concurrent workers. It does not measure HTTP, model latency, full teaching writes, real traffic or hosting capacity.

The teaching-context benchmark runs with `python -m tests.context_benchmark`. On a synthetic 150-belief, 100-message lesson, bounded prompts reduced input characters by approximately 57% for quick practice and 38% for exam teaching. The rough token estimates use four characters per token and exclude images, schemas and output. Live provider usage and learning quality still need measurement.

The graph-recall benchmark runs with `python -m tests.recall_benchmark`. On nine hand-labelled synthetic queries, mean precision rose from 0.729 to 0.933 with coverage of 1.0 in both versions. Approximate SQLite virtual-machine steps for a query with 4,000 unrelated nodes fell from 300,000 to 8,600. With 4,000 common-word distractors they fell from 1,256,700 to 14,300. These small fixtures do not establish real-world retrieval accuracy.

```powershell
.\.venv\Scripts\python.exe -m tools.benchmark_storage --profiles 20 --topics 100 --ideas 10 --requests 120 --workers 8
```

On the development machine, 20,000 ideas across 20 profiles produced approximately 16.5 MB of database files. One run recorded graph p95 21 ms, recall p95 34 ms and write p95 84 ms, with about 160 mixed iterations per second. Results varied between runs, particularly writes. A separate 10,000-idea single-profile run recorded graph p95 22 ms, recall p95 98 ms and write p95 18 ms. Re-run after changes and on the target host.

The progress overview has a separate isolated SQLite workload.

```powershell
python -m tools.benchmark_learning_progress --profiles 10 --topics 1000 --attempts 5 --requests 100 --workers 8
```

One local run with 10,000 topics, 50,000 practice attempts and 50,000 review attempts recorded 32.61 ms p95 across 100 direct overview calls with eight threads. This excludes HTTP, live model calls, concurrent writes and PostgreSQL performance. Results vary with hardware and cache state.

## Verification and remaining launch decisions

- Run the Python and JavaScript tests described in the [README](../README.md).
- The optional [browser smoke test](../tools/check_study_ui.py) exercises desktop and mobile flows with an isolated fake model. Install `requirements-ui.txt` and run `python -m tools.check_study_ui` with Edge installed. Use `--channel bundled` with a Playwright-managed Chromium installation.
- Run a small, explicitly budgeted live-provider trial. The automated checks use a fake provider and do not establish real answer quality or cost.
- Have subject specialists review the pilot topics and compare independently scored delayed recall against an equal-time alternative.
- Measure paid conversion, repeat use, refunds and actual model cost. The optional hosted pilot requires manual reconciliation and fulfilment. Subscription billing and cross-device account recovery are not implemented.
- Establish hosting capacity, backup ownership, support and data-retention expectations before opening a public paid service.

The [operator pilot dashboard](pilot-dashboard.md) combines available feedback, recorded offers and refunds, observed return and estimated model usage into an explicitly limited decision report. Its suggested gates are planning thresholds and require real pilot data.
