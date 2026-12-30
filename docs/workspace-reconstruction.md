# Workspace reconstruction

## Product structure

| Destination | Primary purpose |
| --- | --- |
| Home | Choose a direction or resume an existing teaching session. |
| Teach | Set up a lesson, explain to the bot and let it take a fresh test. |
| Learn | Study a topic independently and choose a suitable practice activity. |
| Notes | Find saved topics and read notes built from teaching. Add annotations to the existing notes. |
| Progress | View learner results, bot results and upcoming work separately. |
| Settings | Manage the bot and browser profile. |

Topic links retain their existing URLs. Workspace destinations also have URLs so
refresh and browser history work. The interface uses compact spacing, restrained
colour and responsive layouts. Optional tools open only when selected.

## Existing data

Topic saves now store notebook entries and messages as individual parts. Only
changed parts are written. Older inline snapshots remain readable and move to
the new format when next saved. Topic notes still update in the background from
taught ideas. An unchanged teaching turn does not queue another notes job.
Profile export returns the original notebook and message structure, and reset
and deletion remove the associated parts.

Lesson snapshots and topic snapshots serve different purposes. The lesson
record retains the state needed to resume and assess a lesson. Topic records
hold the current reusable notebook. The current topic parts are not a complete
history of every snapshot. Belief history remains attached to each belief.
SQLite remains the local default and the same schema is supported by the
existing PostgreSQL adapter.

## Local verification

The isolated HTTP benchmark completed 12 quick lessons and 144 requests with
six concurrent clients and no errors. It used SQLite and a fake model with no
added delay. This is a small local workload and does not establish production
capacity or real model latency. Reproduce it with
`python -m tools.benchmark_http --profiles 12 --reads 2 --concurrency 6`.
Use the existing PostgreSQL benchmark against a disposable instance before
choosing production capacity.

## Feature decisions

- Independent practice is separate from teaching and bot assessment. Structured
  checks, worked problems and diagnostics open individually where available.
- Progress keeps learner evidence, bot performance and scheduled work separate.
- Notes contain taught content and topic resources. An annotation adds to the
  saved teaching record and refreshes the notes without requesting a rewrite.
- GCSE is the first area for detailed review. KS3 and A-level remain available.
  A curriculum entry or generated question is not evidence of teacher approval.
- Existing drawing confirmation, evidence links, focused working, fraction
  diagnostics and force challenges remain available. Further diagnostic
  expansion should follow subject review and learner feedback.

## Remaining decisions and validation

The browser profile is still guest-local. Optional accounts and cross-device
sync require a chosen identity and recovery service and a migration policy for
existing guest data. No account service is configured here.

Teacher review requires actual subject specialists. Record reviews against the
specific content version and revisit changed material. Do not treat automated
tests as teacher approval or as evidence of learning gains. Real learner
usability testing and load testing against the intended deployment remain
necessary before making production readiness claims.
The [offline review workflow](teacher-review.md) records decisions and reports
coverage. It does not approve content automatically or change live question
availability.

Pricing, payments and commercial launch decisions remain deferred.
