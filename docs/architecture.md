# Architecture

## Runtime

FastAPI serves the static website and JSON API. The browser uses Three.js for the interactive brain, with a static fallback and reduced-motion support.

The root start and stop files run `tools/local_app.py`. The launcher prepares the virtual environment on first use and manages the local server through a project-local control file. It opens the browser after startup.

| Area | Responsibility |
| --- | --- |
| `app/main.py` | Session lifecycle, timed teaching and API routes |
| `app/engine.py` | Generate and check exams, update notebooks and assess results |
| `app/curriculum.py` | Seed and query the level-specific curriculum catalogue |
| `app/data/` | Editable topic aliases, scopes and learning objectives |
| `app/brains.py` | Store lesson snapshots and history |
| `app/progress.py` | Validate 50-mark results and publish best-per-topic points |
| `app/memory.py` | Maintain one bot per local profile, restore topic memory and import earlier lessons |
| `app/memory_graph.py` | Build weighted links and retrieve related ideas |
| `app/memory_api.py` | Expose bot identity, topic history and graph endpoints |
| `app/revision.py` | Maintain incremental topic notes and optionally generate polished summaries |
| `app/review.py` | Schedule self-rated topic reviews and produce local recall prompts |
| `app/topic_practice.py` | Cache optional learner questions for a bounded snapshot of active taught ideas and store attempts |
| `app/learning_progress.py` | Read bounded topic activity and aggregate learner, review and bot results separately |
| `app/profile_data.py` | Export profile data and coordinate retryable deletion across learner stores |
| `app/materials.py` | Store and index topic-scoped references for local excerpts |
| `app/storage.py` | Initialize SQLite stores and compress lesson snapshots |
| `app/llm.py` | Gemini requests, structured responses and estimated spending |
| `app/views.py` | Browser-facing session and result representations |
| `static/` | Landing page, teaching interface, history and brain visualisation |
| `tests/` | Local functional tests with a mocked model |

## Data flow

A browser creates a learner profile identifier and sends it with a new lesson. The server resolves the profile's stable bot identity and checks the curriculum catalogue. Quick recall starts without generating an exam. Full checks prepare an exam. A new topic starts with an empty notebook. A matching topic, subject and level restores the bot's earlier notebook and evidence. Each lesson has its own chat view, deadline and saved snapshot.

Teaching updates the notebook and saves topic memory. The server enforces the selected deadline. Related ideas from the same bot can be retrieved as context for the updater and chat. The browser's subject and topic sidebar shows notes from the actual stored notebook. Closing a lesson leaves its read-only history available.

Quick recall combines the notebook update and reply in one model request. If a proposed change is rejected, the app uses a neutral follow-up question. Full checks use separate updater and chat requests. Teaching prompts select up to 24 relevant or recent beliefs for larger notebooks. Full exam marking still uses the complete notebook.

## Assessments and points

Gemini generates ten questions for the selected topic and level, each with five distinct one-mark criteria. An independent solve and comparison pass checks the questions before publication. The marker returns earned criteria, which the application validates before awarding marks. Incomplete tests are not published as 50-mark assessments.

Each new full-check lesson requests a fresh exam from the model. When teaching ends, the final sitting generates and checks another paper on the same scope. Recent question text is supplied to guide variation, and an indexed history rejects exact question repeats for the same profile, topic and level, including after rewriting. The check normalises case, spacing, Unicode and trailing punctuation. It cannot detect every semantic paraphrase. The two papers can differ in difficulty, so score changes are approximate. Retrying an interrupted sitting can reuse its already prepared paper.

The best verified result for each canonical subject, topic and level contributes to a profile's total points. Repeating a test without improving that best does not add points. Leaderboards can filter by level. Older five-mark results remain in history and do not contribute to the new points system.

## Topic memory and visualisation

Memory keys combine the canonical topic, subject and level. Catalogue aliases resolve to the same topic. The SQLite graph stores taught ideas as nodes with activation values and links ideas taught together or sharing terms. Repeated shared teaching evidence reinforces a link's weight. Retrieval scores topic matches and term overlap, then propagates scores over up to two weighted links. The graph can surface related context across topics while each lesson restores only its own topic notebook.

Indexed topic and term seeds and indexed graph edges limit recall to relevant candidates. The catalogue's token index also serves typed topic search without loading every topic. Original explanations and evidence remain available for attribution.

The animated brain visualises this associative graph. Its connections and activation values are application data. Gemini model weights are not trained or changed by teaching. Earlier lesson snapshots are imported on first bot access, with evidence references remapped when identifiers overlap.

## Revision notes

The topic browser opens a dedicated, addressable revision view. Notes update locally when teaching is saved. Unchanged points are retained, changed points are replaced, and stale diagram references are removed. New points use the taught text and mark doubted ideas for review. The browser reads these notes without a model request. An optional POST endpoint can generate a polished, source-validated summary and diagram, cached by a fingerprint of the taught ideas.

Quick recall saves the learner's own written explanation for comparison with recorded ideas. It does not assign marks or publish leaderboard points. Full checks retain the scored bot exam.

The review queue schedules topics using self-ratings. A local cloze prompt rotates through active saved ideas as successful reviews accumulate. Saved reference text is indexed by topic and terms. Recall can show up to four matching excerpts without a model request. References remain separate from the taught notebook.

The revision planner places saved reviews before the learner's exam date within a daily time budget. It opens the selected review directly. The schedule is recalculated from current review dates when opened. PDF, DOCX and TXT files are extracted in the browser for editing before reference text is saved.

Optional learner checks are generated from a selected saved reference after explicit consent. The app stores the source version and five questions locally. It checks that each quoted excerpt occurs in the source and scores selected answers deterministically. A quote match does not establish that a generated question or answer is factually correct. These checks do not use the bot's taught notebook or award leaderboard points. Deleting the reference also deletes its cached checks.

Each completed practice attempt stores the selected options and score for its reference version. A repeated submission with the same attempt identifier is counted once. Repeating the same questions can improve scores through familiarity, so these scores do not establish independent learning gains. Deleting the reference also deletes its attempts.

Topic practice uses up to 40 active taught ideas and 12,000 characters. It requires explicit consent to send those ideas to the model. Questions are cached by a fingerprint of the selected ideas and versioned when those ideas change. Scoring uses the saved questions and an idempotent attempt identifier. Taught notes may contain errors. The progress overview uses indexed aggregate queries and bounded recent lists, with separate labels for learner practice, self-rated reviews and bot assessments.

Teaching queues a local note update in the same transaction as the topic save. A background worker coalesces pending updates per topic and retries after a restart. Reading notes processes any pending update for that topic before returning. No model request is required for these updates.

Optional curriculum study guides use only the catalogue topic, level and objectives. A shared cache reuses each guide across profiles. A short lease coalesces concurrent generation and expires after a worker interruption. Generated guides remain separate from taught notes and can be included in Markdown downloads. Their factual accuracy requires review.

Teaching prompts select a bounded working set of current changes, recent corrections and relevant older ideas. Long beliefs can be sent as marked excerpts and cannot be replaced using an excerpt alone. Full exam marking retains the complete notebook. The selection uses lexical matching, so relevant older ideas can still be omitted.

## Identity and history

The profile identifier lives in browser storage and identifies one persistent bot. New profiles choose a bot name on the welcome screen. It is not a sign-in account. Clearing browser storage can remove UI access to the profile. Lesson history records the bot's notebook, messages, evidence and completed results. Open sessions can be recovered from saved snapshots after a process restart within their two-hour lifetime. Interrupted background steps are reported for retry.

Renaming changes the bot's display name while retaining its identity and memory. The current leaderboard entry uses the new name. A full reset retires active lessons, deletes the bot's topic memory and graph, and removes its leaderboard entry. The bot identity and name remain. Historical lesson snapshots and results remain available for read-only viewing and do not restore the cleared memory.

## Storage

The SQLite databases under `.local/` by default hold curriculum references, bot identities, topic memory, graph links, course material, reviews and lesson history. Topic memory stores drawing descriptions without duplicating image data. Lesson snapshots retain the original drawings. Compressed snapshot parts are shared across lessons, and unused parts are removed when a snapshot changes. Older inline snapshots remain readable. Indexed summaries, paginated histories and bounded graph previews limit response sizes. Materialized leaderboard totals avoid repeated whole-table aggregation. The curriculum is rebuilt when its seed changes.

SQLite learner stores use WAL and require a persistent local disk. SQLite deployments use one worker. See [launch readiness](launch-readiness.md) for deployment, backup and workload details.

An optional PostgreSQL adapter stores learner memory, history and estimated model usage in separate schemas. Curriculum remains in SQLite. Teaching-memory writes coordinate per bot, while global store operations retain exclusive access. The adapter supports consistent read snapshots. PostgreSQL workers coordinate active lessons using bounded per-profile database connections and recover interrupted background steps after a grace period. See the [migration guide](postgres.md) for connection budgeting and deployment limits.

Teaching commits the lesson snapshot, a pending memory update and any retry receipt together. A background worker applies the memory update and acknowledges it. Replaying an unacknowledged update is safe. Profile reads and subsequent lesson transitions finish pending updates before using topic memory. Receipts expire with the lesson and are removed on close. A retry with the same turn ID and content returns the saved response. A failure before the lesson commit can require another model call.
