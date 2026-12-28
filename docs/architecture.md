# TeachBack architecture

This document describes the Photosynthesis website and its planned extensions. Update it when boundaries change. The [backend plan](backend-plan.md) defines processing rules and test cases. The [frontend plan](frontend-plan.md) defines presentation behavior.

## Version 1 file map

| Path | Responsibility |
| --- | --- |
| `src/app/` | Next.js pages, layouts, styles and route handlers |
| `src/components/` | Reusable website views, interaction state and browser speech |
| `src/features/` | Session, evidence, pedagogy and assessment domain behavior |
| `src/lib/contracts.ts` | Shared request and result types |
| `src/lib/db/` | Local SQLite repository |
| `src/lib/ai/` | Optional live dialogue adapter |
| `src/data/` | Versioned Photosynthesis content |
| `tests/unit/`, `tests/integration/` | Domain and persistence checks |
| `tests/components/`, `tests/e2e/` | Component and browser checks |
| `scripts/` | Start and stop launchers |
| `.local/` | Local runtime data and logs, excluded from Git |

Version 1 runs locally with SQLite. Shared deployment, reviewed rankings and classroom features remain future work. A hosted deployment needs a persistent repository adapter before learner sessions can be relied on across instances.

## System shape

Use one Next.js application with TypeScript. Server route handlers call application services, which use domain functions and repository interfaces. Keep domain functions independent of React, route handlers, model providers and database libraries. Start with SQLite locally and Supabase Postgres for shared deployment. The same domain tests and repository contract tests apply to both adapters.

| Area | Responsibility | Dependency direction |
| --- | --- | --- |
| `src/app/` | Pages, layouts and HTTP route handlers | Calls application services and UI components |
| `src/components/` | Conversation, speech controls, learning views, evidence and results | Receives typed view data and emits user actions |
| `src/features/session/` | Session lifecycle, confirmed turns and revision transitions | Calls pedagogy, evidence and repositories |
| `src/features/pedagogy/` | Question priority, hints, transfer and synthesis | Reads topic packs and evidence |
| `src/features/evidence/` | Claim evaluation, provenance and visual events | Pure domain rules over topic and turn data |
| `src/features/assessment/` | Frozen checks, response construction and scoring | Reads frozen evidence and versioned rubrics |
| `src/features/reflection/` | Revision-specific reports and reteaching goals | Reads evidence and check outcomes |
| `src/features/leaderboard/` | Eligibility, publication, withdrawal and board grouping | Reads reviewed results through repositories |
| `src/lib/ai/` | Live and deterministic dialogue adapters | Returns candidate structured dialogue to session services |
| `src/lib/db/` | Repository interfaces and SQLite/Postgres adapters | Implements persistence operations |
| `src/lib/contracts/` | Shared schemas, types and response envelopes | Imported by routes, services and UI |
| `src/data/topic-packs/` | Versioned concepts, links, prompts and fixtures | Read by topic loader |
| `tests/` | Domain, component, repository, integration and browser tests | Exercises public boundaries |

## Data and control flow

1. A learner starts a session. The session service pins a topic-pack version and creates the initial question and empty evidence record.
2. The browser submits a confirmed turn with a client turn ID and expected revision. Drafts, active panels and speech controls stay in browser state.
3. The service loads the session and pinned pack. Dialogue proposes claims and a reply. Evidence evaluation checks the claims against the source turn and pack criteria.
4. Pedagogy selects the next question. The service records the turn, evidence changes and visual events together as one new revision.
5. The browser replaces its confirmed state from the response. Brain, Tree, Map and timeline all render that same revision.
6. A check freezes a revision. The responder uses only demonstrated claims and links, and the evaluator scores against a separate rubric. A report references the frozen revision and source turns.
7. An eligible ranked result can be published after an explicit preview and opt-in. Board queries return only publication fields.

## Ownership of state

| State | Owner | Lifetime |
| --- | --- | --- |
| Draft text, selected tab, drawer and speech playback | Browser | While editing; draft recovery follows the documented preference |
| Accessibility preferences and guest resume reference | Browser | Until reset or cleared |
| Confirmed turns, evidence and visual events | Session repository | Until session deletion or retention expiry |
| Topic pack and rubric | Versioned project data | Retain versions used by existing reports |
| Check snapshot and results | Assessment repository | Immutable for that check; follow retention policy |
| Public alias and result listing | Publication repository | Until withdrawal or expiry |

SQLite supports local development and guest sessions. Supabase Postgres backs the deployed application through the same repository interface. A browser keeps a guest resume reference. Define the guest identity and retention policy before shared deployment. Do not depend on server process memory for durable state.

## Session phases

| Phase | Entry | Exit |
| --- | --- | --- |
| Teaching | New session or targeted reteaching | Essential links and a clarification opportunity are demonstrated |
| Transfer | Core teaching criteria met | Learner submits a new-context explanation or chooses to pause |
| Synthesis | Transfer response recorded | Learner submits a concise synthesis |
| Complete | Required evidence and responses recorded | Check, report or start a new reteaching revision |

An incomplete report is available in every phase. A pause retains the phase. Skipping a question does not create evidence. Reteaching creates a new revision and leaves previous checks and reports tied to their original revision. The check is a separate record and does not change the teaching evidence.

## Contracts

Define shared Zod schemas before building dependent screens. Use stable identifiers, explicit schema versions and ISO timestamps. Keep IDs from topic packs separate from session-local IDs. The proposed Photosynthesis IDs and example evidence are in [topic content](topic-content.md).

| Contract | Required fields |
| --- | --- |
| Session | ID, topic ID, pack version, phase, mode, revision, created and updated times |
| Turn | ID, client turn ID for learner submissions, speaker, confirmed text, sequence, timestamp |
| Evidence | Concept or edge ID, state, source turn ID, exact excerpt, criterion ID, superseded evidence ID when applicable |
| Visual event | Event ID, session revision, event type, affected IDs, evidence references |
| Turn result | Confirmed learner turn, partner reply, question type, revision, evidence changes, visual events, phase |
| Report | ID, session ID, revision, strengths, revisits, transfer outcome, next goal, source references |
| Check | ID, session ID, frozen revision, pack/form/rubric versions, mode, item outcomes, score, eligibility |
| Publication | ID, result reference, alias, topic, level, season, scoring version, status, published time |

Evidence states are `unexplored`, `developing`, `demonstrated` and `revisit`. Unexplored items have no learner evidence. Demonstrated edges require evidence of the relationship, not just two named concepts. A correction supersedes the current interpretation while retaining its history.

## Route contract and extensions

Paths are relative to the app. Define request and response schemas alongside each route. All successful responses include the schema version. Error responses include a stable reason, a readable message and whether a retry is appropriate.

| Method and path | Input | Output |
| --- | --- | --- |
| `POST /api/sessions` | Topic ID, mode, demo or live selection | Session, opening question, initial record |
| `GET /api/sessions` | Current guest context | Resumable session summaries and last saved times |
| `GET /api/sessions/:id` | Session ID | Confirmed session, turns, evidence, events and current question |
| `PATCH /api/sessions/:id` | Mode or pause state, expected revision | Updated session metadata without submitting a draft |
| `POST /api/sessions/:id/turns` | Client turn ID, expected revision, confirmed text, optional chosen goal | Turn result and current revision |
| `POST /api/sessions/:id/summary` | Revision | Existing or newly generated report for that revision |
| `DELETE /api/sessions/:id` | Session ID | Deletion and associated publication withdrawal outcome |
| `POST /api/assessments` | Session ID, revision, practice or ranked mode | Check ID, status and private result |
| `GET /api/assessments/:id` | Check ID | Frozen check result and evidence paths |
| `GET /api/leaderboards` | Topic, level, season and scoring version | Paginated public results and next-page cursor |
| `POST /api/leaderboards/publish` | Eligible result ID, alias, explicit confirmation | Public entry and board group |
| `PATCH /api/leaderboards/:id` | Updated alias and confirmation | Updated public entry |
| `DELETE /api/leaderboards/:id` | Publication ID | Withdrawal outcome |
| `POST /api/assessments/:id/corrections` | Reason for private review | Confirmation or recoverable validation message |

The turn ID makes a repeated submission return the original confirmed result. A stale revision returns the latest revision and a refresh instruction. A failed operation leaves the previous confirmed revision intact. Invalid input is shown beside the relevant control. An unavailable dialogue provider offers retry or a separately labelled demo.

## Deployment and operations

Use local SQLite for development and Supabase Postgres for shared deployment on Vercel. Keep schema migrations and sample data versioned. Run repository contract tests against each adapter as part of its milestone. Demo fixtures are labelled and cannot produce ranked results.

Keep raw audio out of storage by default. Before a live pilot, document guest expiration, provider processing, deletion and public withdrawal behavior. Explain the use of live processing before starting it. Record only necessary product events and collect pilot feedback with consent.

The [decision records](decisions/README.md) explain the modular application and evidence-driven checks.
