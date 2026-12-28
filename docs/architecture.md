# Planned architecture

This is the proposed design. The application has not been scaffolded yet. Update this document as implementation decisions change.

## System overview

Use Next.js and TypeScript for the web app and server routes. Tailwind CSS and accessible primitives support responsive screens. Zod defines shared contracts. React state and a reducer hold workspace state. Start with SVG and accessible lists for visualizations.

| Area | Responsibility |
| --- | --- |
| `src/app/` | Home, topic, workspace, report, check, leaderboard and settings routes |
| `src/components/` | Conversation, speech controls, evidence panel, visual views and result screens |
| `src/features/` | Session transitions, pedagogy, evidence, assessment, reflection and publication |
| `src/lib/` | Model adapter, persistence adapters and shared contracts |
| `src/data/topic-packs/` | Versioned Photosynthesis graph, probes, hints and reviewed assessment fixtures |
| `tests/` | Unit, component, integration and browser tests with deterministic fixtures |

## Frontend

The workspace owns the draft, active mode, selected evidence and session revision. Keep confirmed learning state separate from pending input. A single reducer applies confirmed visual events to Brain, Tree, Map and timeline. The evidence drawer supports keyboard focus and returns focus to the trigger when closed. On narrow screens use tabs with accessible names and preserved draft state.

The report links to source turns and offers targeted reteaching. The check screen shows permitted evidence paths and outcomes. The leaderboard screen previews publication and supports withdrawal. All screens include loading, empty, error and retry states.

## Backend

Routes call session services, which validate inputs, load the pinned topic version, evaluate evidence, select one question and persist the confirmed revision. A live model adapter proposes structured claims and replies. A deterministic adapter serves fixtures. Validate proposed claims against the topic pack and source excerpts. Reject invalid updates and use a curated question with unchanged state.

The assessment service freezes the validated teaching record. A constrained responder constructs answers from that record and a separate evaluator applies the versioned rubric. The publication service accepts eligible reviewed results only. Use SQLite on the local server for guest sessions and Supabase Postgres for shared deployment, results and optional accounts. A browser retains a reference to its guest session for resumption. The deployed app uses the shared repository adapter.

## Contracts

| Contract | Key fields |
| --- | --- |
| Session | ID, topic version, phase, mode, revision, timestamps |
| Turn | Client turn ID, speaker, confirmed text, sequence |
| Evidence | Concept or edge ID, state, source turn, excerpt, superseded reference |
| Visual event | Event ID, revision, type, evidence references |
| Check | Snapshot reference, form and rubric versions, item outcomes, score, mode |
| Publication | Result reference, alias, topic, level, season, scoring version, status |

## Routes

| Method and path | Behavior |
| --- | --- |
| `POST /api/sessions` | Create a private session |
| `GET /api/sessions/:id` | Restore confirmed session state |
| `POST /api/sessions/:id/turns` | Submit a confirmed turn with client ID and expected revision |
| `POST /api/sessions/:id/summary` | Generate or retrieve a revision-specific report |
| `DELETE /api/sessions/:id` | Delete the session and withdraw associated public entries |
| `POST /api/assessments` | Start a practice or eligible ranked check |
| `GET /api/assessments/:id` | Retrieve the private result |
| `GET /api/leaderboards` | List results by topic, level, season and scoring version |
| `POST /api/leaderboards/publish` | Publish an explicitly approved result |
| `DELETE /api/leaderboards/:id` | Withdraw a publication |

Check execution can be synchronous for the pilot. Return the existing result for a repeated client turn ID. A stale revision returns a refresh instruction. Failed processing leaves the last confirmed revision intact.

## State ownership

The server owns confirmed session revisions and evidence. The browser owns drafts, selected views and accessibility preferences. Session phases are teaching, transfer, synthesis and complete. A private report can be generated in any phase. Reteaching opens a new revision and leaves earlier reports attached to their original revision.

For each turn, return the confirmed turn, current revision, evidence changes, visual events and next question. On a stale revision return the current revision so the client can refresh without losing its draft. A check references a frozen revision and a rubric version.

## Operations

Browser speech is optional. Keep raw audio out of storage by default. Document retention, provider processing and deletion behavior before live use. Local demo data is labelled and cannot enter rankings. Configure the model and database through environment settings when those integrations are implemented. Deploy the app to Vercel and shared data to Supabase when the relevant milestone is ready.

The local persistence path is for the guest demo. Shared ranked results require a reviewed identity and consent flow. Review classroom requirements before enabling public boards for students. See [the decision records](decisions/README.md) for rationale.
