# Backend implementation plan

## Services

| Service | Responsibility |
| --- | --- |
| Topic pack | Load a pinned version of concepts, edges, criteria, hints and prompts. |
| Session | Create, resume, submit confirmed turns, maintain revisions and delete sessions. |
| Pedagogy | Evaluate claims against pack criteria and select one next question. |
| Dialogue adapter | Produce structured candidate claims and a beginner reply through a live or deterministic provider. |
| Evidence | Validate source excerpts, record current and superseded claims, emit visual events. |
| Assessment | Freeze the teaching record, construct restricted responses and score them with a separate rubric. |
| Reflection | Produce revision-specific strengths, revisits, transfer and next steps. |
| Publication | Check eligibility, record explicit opt-in and withdraw public results. |
| Persistence | Use local SQLite for guest sessions and Supabase Postgres for shared deployment through matching repository adapters. |

## Turn lifecycle

1. Accept a confirmed text turn, client turn ID and expected session revision. Reject empty or oversized text with a recoverable message.
2. Return the previous result for a repeated client turn ID. If the revision is stale, ask the client to refresh.
3. Load the pinned pack and current evidence. Evaluate candidate claims against known IDs and exact source excerpts.
4. Select one question using contradiction, prerequisite, relationship, example, transfer and synthesis priorities.
5. Validate the structured reply and proposed transitions. On invalid output, use a curated question and leave evidence unchanged.
6. Save the confirmed turn, evidence changes and visual events as one revision. Return the new state and a concise status.

Keep raw model prose separate from learning state. A model suggestion alone cannot demonstrate a relationship. An accurate learner explanation is required. Retain the history of corrected claims and record which version of the pack was used.

## Contracts and failure behavior

Define shared Zod schemas for session, turn, evidence, visual event, report, check and publication. Use stable IDs and version fields. Responses distinguish invalid input, stale revision, unavailable provider and successful confirmation. Failed processing does not replace the last confirmed state.

The [architecture](architecture.md) owns the route list. Add contract tests for creation, retry, stale revisions, refresh, deletion and revision-specific reports. Store speech transcripts only after learner confirmation. Do not retain raw audio by default.

## Assessment and publication

Freeze the validated record at check start. Build responses from its claims and links, reporting insufficient teaching when evidence is missing. Score with a separate versioned rubric. Record form, pack, rubric, snapshot and item outcomes so the result is reproducible.

Use the proposed 25/35/20/20 coverage, causal links, misconception handling and transfer weights only as a pilot starting point. Educator review and equivalent forms are prerequisites for ranking. Group boards by topic, level, season and scoring version. Keep practice and demo results ineligible. Define attempt limits and a correction process before publication is enabled.

Publication requires an explicit preview and opt-in. Public records contain only alias, topic, level, season and result metadata. Withdrawal removes the public listing. Session deletion also withdraws associated entries. Define the retention period and provider processing disclosures before live pilot use.

## Build order

1. Shared contracts, pack schema, fixtures and local repository.
2. Session lifecycle and deterministic pedagogy with integration tests.
3. Live dialogue adapter and validated evidence transitions.
4. Reflection and reproducible private checks.
5. Shared persistence, reviewed ranked eligibility and publication.
6. Deployment configuration, recovery checks and pilot documentation.
