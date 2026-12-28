# TeachBack architecture

This document describes the implemented Photosynthesis pilot. The [backend plan](backend-plan.md) describes processing and limitations. The [frontend plan](frontend-plan.md) describes the interface. Shared deployment and reviewed rankings remain future work.

## Version 1 file map

| Path | Responsibility |
| --- | --- |
| `src/app/` | Next.js pages, layout, global styles and route handlers |
| `src/components/` | Website views, interaction state, diagrams and browser speech |
| `src/features/session/` | Session creation, turn handling, revision transitions and live orchestration |
| `src/features/evidence/` | Curated Photosynthesis claim and link evaluation |
| `src/features/pedagogy/` | Question selection, concept targeting and core-link completion |
| `src/features/assessment/` | On-demand reports and private practice scoring |
| `src/lib/contracts.ts` | Shared types and input schemas |
| `src/lib/http.ts` | Route response and error handling |
| `src/lib/db/sqlite.ts` | Local SQLite repository |
| `src/lib/ai/live.ts` | Optional OpenAI dialogue adapter |
| `src/data/photosynthesis.ts` | Photosynthesis concept and relationship graph |
| `tests/unit/`, `tests/integration/` | Domain, repository and service checks |
| `tests/components/`, `tests/e2e/` | Component and browser checks |
| `scripts/` | Local start, stop and browser installation scripts |
| `.local/` | Default SQLite database, launcher records and logs |

## System shape

One Next.js application serves the React interface and API. Route handlers call domain services. The session service evaluates a learner turn with the local topic rules, selects a question and persists a new revision. The optional live adapter rephrases the selected question. It does not determine evidence or scores.

SQLite stores each session as a JSON record and stores practice checks separately. The default file is `.local/teachback.sqlite`. `TEACHBACK_DB_PATH` overrides the path. This local repository is not a shared database adapter. A hosted multi-instance deployment needs persistent shared storage and a reviewed identity and retention design.

## Data and control flow

1. A learner creates a demo or live session. The service records the opening question and an empty evidence list at revision zero.
2. The browser submits a confirmed turn with a client turn ID and expected revision. Draft text, active panels and speech controls remain browser state.
3. The session service evaluates the turn against curated patterns in the Photosynthesis topic. Accepted evidence references the learner's exact excerpt and turn ID.
4. The question policy selects a focused prompt. In live mode the provider can rephrase it. A provider failure leaves the prior revision intact.
5. The service saves the turn, evidence and events together in the session record. The browser renders Brain, Tree, Map and timeline from the confirmed response.
6. A private check scores the current evidence and saves its result with the session revision. A report is generated on request from the current revision. Later reteaching does not change an already saved check.

## State and phases

The browser owns drafts, selected views, speech controls and local accessibility preferences. SQLite owns confirmed sessions and checks. A session contains its turns, current evidence, visual events, question, phase and revision. Deleting a session also deletes its saved checks.

The phase sequence is teaching, transfer, synthesis and complete. The core links are E01, E04, E06, E07, E08, E09 and E12. A learner can request an incomplete report at any time. Selecting a goal starts targeted reteaching. Evidence states are developing, demonstrated and revisit. Unexplored graph elements have no evidence record.

## Contracts

| Record | Main fields |
| --- | --- |
| Session | ID, topic ID, mode, environment, phase, revision, timestamps, turns, evidence, events and question |
| Turn | ID, speaker and confirmed text |
| Evidence | ID, element ID, state, source turn ID and exact excerpt |
| Visual event | ID, revision, element ID and state |
| Report | Session ID, revision, strengths, revisits, next goal, transfer and completion flags |
| Practice check | ID, session ID, revision, mode, score, dimension scores and item outcomes |

Request schemas use Zod. Shared result types live in `src/lib/contracts.ts`. Reports are computed on demand. The v1 rubric is provisional and uses deterministic evidence rather than a model-generated answer.

## Implemented routes

| Method and path | Behavior |
| --- | --- |
| `GET /api/health` | Report the service identity and optional instance ID |
| `GET /api/config` | Report whether live dialogue is configured |
| `POST /api/sessions` | Create a demo or configured live session |
| `GET /api/sessions` | List local sessions |
| `GET /api/sessions/:id` | Restore a confirmed session |
| `POST /api/sessions/:id/turns` | Submit an explanation, hint or skip |
| `POST /api/sessions/:id/summary` | Generate a report for the current revision |
| `DELETE /api/sessions/:id` | Delete the session and its saved checks |
| `POST /api/assessments` | Create a private practice check |
| `GET /api/assessments/:id` | Retrieve a saved check |

A repeated client turn ID returns the confirmed session. Stale revisions and conflicting IDs return a 409 response. Invalid input returns 400, missing records return 404, and unavailable live dialogue returns 503. Errors contain a code and message.

## Future extensions

A shared persistence adapter, accounts, reviewed assessment forms, public rankings and publication controls remain planned. No leaderboard or publication routes are enabled in v1. The [decision records](decisions/README.md) describe the original design rationale.
