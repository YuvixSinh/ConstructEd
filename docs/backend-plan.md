# Backend implementation plan

## Scope

Build the Photosynthesis pilot as modular services inside Next.js. [Architecture](architecture.md) owns routes, state ownership and shared fields. [Topic content](topic-content.md) proposes C01–C11 and E01–E12 with example fixtures. Review the content with an educator before ranked use.

## Services and dependencies

| Service | Inputs | Output |
| --- | --- | --- |
| Topic loader | Topic ID and version | Validated concepts, edges, criteria, hints and prompts |
| Session | Session ID, confirmed turn and expected revision | New confirmed revision and next question |
| Dialogue adapter | Current question, relevant topic context and learner turn | Candidate claims and short beginner reply |
| Evidence evaluator | Pack criteria, learner turn, candidate claims and prior evidence | Accepted transitions and rejected candidates with reasons |
| Question policy | Evidence state, phase, prior questions and learner-selected goal | One question, type and optional hint level |
| Event builder | Accepted evidence transitions | Stable events referencing the new revision |
| Reflection | Session revision and optional check | Strengths, revisits and next goal with source references |
| Assessment | Frozen revision and versioned form | Restricted responses, item outcomes and score |
| Publication | Eligible result, chosen alias and explicit confirmation | Public listing or a reason it cannot be published |
| Repository | Typed operations for sessions, checks and publications | Persisted data or a recoverable failure |

Keep domain rules as pure functions where possible. Route handlers translate request and response data. The live adapter proposes information only. It cannot directly change stored evidence, scores or phase. The deterministic adapter returns fixture-based candidates for development and tests.

## Session lifecycle

1. Create a session with the topic pack version, selected mode and demo/live flag. Record the opening question at revision zero.
2. Accept confirmed text, client turn ID, expected revision and an optional selected goal. Trim outer whitespace. Reject empty text or a length above the documented limit with a field-level message. Start with a proposed 2,000 character limit and test boundary values.
3. If this client turn ID was already confirmed in this session, return the original result. If the same ID has different text, request a new submission. If the expected revision is stale, return the current revision and preserve the draft in the UI.
4. Load the pinned topic pack and current evidence. Evaluate the learner turn against pack criteria. Candidate claims must refer to an exact excerpt of this turn. A named concept alone does not demonstrate an edge.
5. Select one next question. Prefer a consequential contradiction, then prerequisite, missing link, example, transfer and synthesis. Use the selected goal when prerequisites allow. Avoid repeating an unchanged question more than twice without offering a hint or skip.
6. Validate the proposed reply and transitions. If a live reply is unusable, use a curated question and mark candidate evidence as unconfirmed. If processing or persistence fails, retain the prior confirmed revision and return a retryable outcome.
7. Persist the learner turn, partner turn, evidence transitions and events together as one revision. Return the new revision with the next question and status. Resume reads the same confirmed state.
8. Generate an incomplete report at any point. Reteaching opens a new revision with a selected goal. Prior reports and checks retain their original revision reference.

## Evidence rules

Each criterion has a stable ID, target concept or edge, acceptable paraphrases, required relationship meaning and common contradictory claims. The model may suggest paraphrases, but accepted evidence must satisfy the pack criterion. Include educator-reviewed examples in fixtures.

| Current input | Evidence outcome | Visual consequence |
| --- | --- | --- |
| No relevant claim | No transition | No new highlight |
| Correct term without explanation | Developing concept | Label as developing |
| Accurate claim meeting a criterion | Demonstrated concept | Highlight with source excerpt |
| Explicit accurate causal link | Demonstrated edge | Highlight the labelled connection |
| Contradiction of a criterion | Revisit with source | Show a question marker and gentle prompt |
| Corrected contradiction | Supersede prior interpretation | Show current evidence and revision history |
| Ambiguous statement | Ask for clarification | Do not award the uncertain relationship |

Use separate evidence records for concepts and edges. Do not infer a link from two terms in a sentence. Repeated paraphrases do not add duplicate credit. If two claims conflict, keep the edge in revisit until a later explanation resolves the contradiction. A hint alone never supplies learner evidence. Persist the learner's own explanation after help and label the hint context for review.

Visual events reference the evidence ID, affected concept/edge ID, transition, source turn and revision. Derive Brain, Tree and Map from the same confirmed record. Timeline replay reads historical events and never changes current state.

## Phase transitions

| From | Condition | To |
| --- | --- | --- |
| Teaching | Essential links and a clarification opportunity are addressed | Transfer |
| Teaching | Learner pauses or ends early | Keep phase and create incomplete report on request |
| Transfer | New scenario response recorded | Synthesis |
| Transfer | Response is unclear | Ask one focused follow-up |
| Synthesis | Concise synthesis recorded and required criteria satisfied | Complete |
| Synthesis | Important contradiction remains | Teaching with a targeted goal |
| Complete | Learner chooses reteach | Teaching in a new revision |
| Any phase | Learner requests private report | Same phase, report references that revision |

A learner need not make a misconception to complete the clarification opportunity. Skipping an unresolved essential item keeps it unexplored or developing. Check eligibility is separate from the session phase. Private practice can show missing links, while ranking requires complete evidence and review.
## Restricted checks and scoring

Freeze the exact evidence snapshot and pack version at check start. Select a versioned form with a blueprint covering concepts, causal links, misconception handling and transfer. Each item names required criteria and an expected response structure. Construct an answer from demonstrated evidence only. If a required link is missing, return an explicit insufficient-evidence outcome. Do not use the tutoring model to fill gaps.

An independent evaluator compares each constructed answer with the form rubric. Start with binary criterion credit for the pilot and report matched criterion IDs. Within each dimension, divide earned criterion points by available points. Multiply by the dimension weight and sum the four values for a score out of 100. Proposed weights are coverage 25, causal links 35, misconception handling 20 and transfer 20. Retain unrounded dimension values and round only the displayed total to one decimal. Review weights, partial credit and equivalent forms with educators before ranked use.

A form must have at least one criterion in each weighted dimension. Reject an incomplete form during authoring. Store check ID, session revision, snapshot, topic/form/rubric versions, item outcomes, dimension results, score and mode. Re-running the same snapshot and form must yield the same result. Explain what was demonstrated and what would improve the record.

Practice is unlimited and cannot be published. Demo results cannot rank. Ranked eligibility requires a completed live session, reviewed form and rubric, and the approved attempt policy. The proposed policy is one ranked attempt per topic and level per day, with the season best displayed. Confirm season boundaries and identity handling before enabling publication. Ties share rank. Group by topic, level, season and scoring version. Public entries show only the chosen alias and result metadata. Withdrawal removes the listing and deletion withdraws associated entries.

## Persistence and retention

Use one repository interface with SQLite locally and Supabase Postgres in shared deployment. Version schema migrations and fixtures. Store sessions, turns, evidence, visual events, reports, checks, item outcomes and publications as separate records with stable IDs. Apply a turn revision together. Enforce uniqueness of client turn ID within a session and event ID within a revision. Test the same repository contract against both adapters.

The browser retains a guest resume reference and local interface preferences. Confirmed state belongs to the repository. Document guest expiration, session deletion, public withdrawal, provider processing and retention before live pilot use. Keep raw audio out of storage by default. Confirm speech text before storing it. Do not collect transcript content as analytics.

## Failure behavior

| Failure | Backend result | UI consequence |
| --- | --- | --- |
| Empty or oversized turn | Validation reason for the text field | Keep draft and show correction |
| Duplicate confirmed turn | Original result | No duplicate bubble or event |
| Stale revision | Current revision and refresh instruction | Preserve draft while refreshing |
| Provider unavailable | Retryable failure | Offer retry or a separate demo session |
| Invalid candidate response | Curated fallback with no unsupported evidence | Show one question and unchanged learning state |
| Persistence failure | No new confirmed revision | Keep draft and offer retry |
| Missing assessment criteria | Insufficient-evidence outcome | Show what to teach next |
| Ineligible ranked result | Eligibility reason | Offer private practice |
| Publication fails | No new public entry | Preserve preview and allow retry |
| Session deleted | Deletion and withdrawal outcome | Clear local resume reference after confirmation |

## Test-first build sequence

1. **Contracts and topic loader.** Test duplicate IDs, missing edge endpoints, absent criteria and incomplete forms. Validate all proposed topic references.
2. **Session repository.** Test create, resume, repeated submission, mismatched duplicate, stale revision, rollback on save failure and deletion.
3. **Evidence and question policy.** Test term-only, accurate link, contradiction, correction, irrelevant text, hint and skip. Check source excerpts and one-question selection.
4. **Dialogue adapters.** Test deterministic fixtures, invalid structured output and provider failure. Confirm no unsupported state changes.
5. **Reflection and checks.** Test incomplete reports, frozen revisions, missing links, exact score calculations and repeatability.
6. **Publication.** Test review gates, practice/demo exclusion, attempt policy, grouping, ties, preview confirmation, withdrawal and deletion.
7. **Shared deployment.** Run the repository suite against the shared adapter. Verify resume, check, publication and withdrawal end to end using labelled fixtures.

Record commands and results in [the work board](tasks.md) once the test runner exists. Live provider and educator-review checks remain separate from deterministic automated tests.