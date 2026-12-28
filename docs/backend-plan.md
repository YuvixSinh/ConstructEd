# Backend implementation plan

## Implemented v1

The application uses Next.js route handlers, Zod request schemas and a local Node SQLite repository. Node 22.13 or newer is required for the built-in SQLite module. [Architecture](architecture.md) describes the intended module boundaries. [Topic content](topic-content.md) describes the proposed Photosynthesis content.

The session service owns confirmed turns, evidence, events, phase and revision. The browser owns drafts and preferences. SQLite stores each session as a revisioned JSON record and stores private checks separately. This local repository is not a shared multi-user deployment.

## Dialogue and evidence

- Guided demo sessions use deterministic question selection and evidence evaluation. The evaluator matches curated patterns and records exact source excerpts. It can miss unfamiliar phrasing and requires clarification for ambiguous explanations.
- Live sessions use the OpenAI Chat Completions API to rephrase a selected beginner question. The server validates the structured response and accepts one short question. Evidence and phase transitions remain deterministic.
- Configure `OPENAI_API_KEY` and `OPENAI_MODEL` on the server to enable live mode. The model must support structured JSON responses. `GET /api/config` reports whether configuration is present, not whether the provider is reachable.
- Live requests send the submitted learner text and selected question to the provider. A timeout, unsuccessful response or invalid output returns a recoverable error without saving the turn. Demo sessions remain explicitly labelled.
- Core links E01, E04, E06, E07, E08, E09 and E12 lead to transfer and synthesis. The learner can select a concept or link for targeted reteaching.

## Local persistence

The default database is `.local/teachback.sqlite`. Set `TEACHBACK_DB_PATH` to use a different file. The application creates the default directory on demand. A confirmed turn is saved together with its evidence and events. A revision comparison prevents stale submissions from overwriting newer work.

Private checks save the result and revision used for scoring. Reports are generated from the current session on request. Deleting a session also deletes its saved checks. Back up the local file if its contents need to be retained. Define retention and consent policies before using the app beyond local demonstration.

## API examples

All request and response bodies are JSON. Successful responses wrap the resource in the named property.

Create a guided demo session with `POST /api/sessions`.

```json
{"topicId":"photosynthesis","mode":"text","environment":"demo"}
```

The response contains `{"session": ...}`. Use its `id` and `revision` in subsequent requests. List sessions with `GET /api/sessions` and resume one with `GET /api/sessions/:id`.

Submit an explanation with `POST /api/sessions/:id/turns`.

```json
{"clientTurnId":"turn-1","expectedRevision":0,"text":"Light provides energy for photosynthesis."}
```

The response contains the updated `session`, including `turns`, `evidence`, `events` and `question`. Use a new client turn ID for a new action. Retry the same ID and text after a failed request. Optional `goalId` selects a concept or relationship. Set `action` to `hint` or `skip` with empty text to request a non-teaching action.

Generate a current report with `POST /api/sessions/:id/summary` and a body such as `{"revision":1}`. The response contains `report`. Start a private check with `POST /api/assessments`.

```json
{"sessionId":"SESSION_ID","revision":1,"mode":"practice"}
```

The response contains `assessment`. Retrieve it with `GET /api/assessments/:id`. Delete a session with `DELETE /api/sessions/:id`.

## Failure behavior

Errors contain an `error` object with `code` and `message`. Keep the draft until a successful response.

| Status | Example | Client action |
| --- | --- | --- |
| 400 | Invalid fields or empty explanation | Correct the input |
| 404 | Session or check not found | Return to My sessions |
| 409 | Stale revision or conflicting turn ID | Refresh the session and retry the draft |
| 503 | Live mode unavailable or provider failure | Retry or explicitly start a demo session |
| 500 | Unexpected processing or storage failure | Preserve the draft and retry |

## Private scoring

The provisional rubric assigns 25 points to concept coverage, 35 to causal links, 20 to selected misconception criteria and 20 to transfer. Each dimension awards credit for demonstrated items. The result records the score and supported items for the requested revision. These scores are formative and require educator review before ranked use.

## Verification

Run `npm test` for domain and integration tests. The suite covers the full deterministic learning loop, local persistence, repeated turns, targeted reteaching and mocked live success and failure. Run `npx tsc --noEmit` for type checking. A real provider call requires a configured model and key and is outside the automated test suite.

## Deferred work

Shared Supabase persistence, account management, public rankings, reviewed equivalent assessment forms, publication and withdrawal are not implemented. Their proposed design remains in the [feature catalog](feature-catalog.md) and [work board](tasks.md). Review educational criteria, consent and retention before enabling a wider pilot.
