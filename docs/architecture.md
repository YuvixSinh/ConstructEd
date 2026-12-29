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
| `app/revision.py` | Generate, validate and cache topic revision notes and diagrams |
| `app/llm.py` | Gemini requests, structured responses and estimated spending |
| `app/views.py` | Browser-facing session and result representations |
| `static/` | Landing page, teaching interface, history and brain visualisation |
| `tests/` | Local functional tests with a mocked model |

## Data flow

A browser creates a learner profile identifier and sends it with a new lesson. The server resolves the profile's stable bot identity, checks the curriculum catalogue and prepares an exam. A new topic starts with an empty notebook. A matching topic, subject and level restores the bot's earlier notebook and evidence. Each lesson has its own chat view, deadline and saved snapshot.

Teaching updates the notebook and saves topic memory. The server enforces the selected deadline. Related ideas from the same bot can be retrieved as context for the updater and chat. The browser's subject and topic sidebar shows notes from the actual stored notebook. Closing a lesson leaves its read-only history available.

## Assessments and points

Gemini generates ten questions for the selected topic and level, each with five distinct one-mark criteria. An independent solve and comparison pass checks the questions before publication. The marker returns earned criteria, which the application validates before awarding marks. Incomplete tests are not published as 50-mark assessments.

The best verified result for each canonical subject, topic and level contributes to a profile's total points. Repeating a test without improving that best does not add points. Leaderboards can filter by level. Older five-mark results remain in history and do not contribute to the new points system.

## Topic memory and visualisation

Memory keys combine the canonical topic, subject and level. Catalogue aliases resolve to the same topic. The SQLite graph stores taught ideas as nodes with activation values and links ideas taught together or sharing terms. Repeated shared teaching evidence reinforces a link's weight. Retrieval scores topic matches and term overlap, then propagates scores over up to two weighted links. The graph can surface related context across topics while each lesson restores only its own topic notebook.

Indexed topic and term seeds and indexed graph edges limit recall to relevant candidates. The catalogue's token index also serves typed topic search without loading every topic. Original explanations and evidence remain available for attribution.

The animated brain visualises this associative graph. Its connections and activation values are application data. Gemini model weights are not trained or changed by teaching. Earlier lesson snapshots are imported on first bot access, with evidence references remapped when identifiers overlap.

## Revision notes

The topic browser opens a dedicated, addressable revision view. A profile-scoped endpoint reads the topic's taught ideas and drawing descriptions, then asks Gemini for compact sections and optional labelled connections. Empty topics do not call Gemini. The server validates source references and marks uncertain ideas for review. It caches successful summaries by a fingerprint of the current ideas and drawing context, so changed teaching produces a new summary. Provider errors are not cached.

## Identity and history

The profile identifier lives in browser storage and identifies one persistent bot. New profiles choose a bot name on the welcome screen. It is not a sign-in account. Clearing browser storage can remove UI access to the profile. Lesson history records the bot's notebook, messages, evidence and completed results. An active session can be resumed by refreshing while the server retains it. Saved history remains available for viewing after a server restart.

Renaming changes the bot's display name while retaining its identity and memory. The current leaderboard entry uses the new name. A full reset retires active lessons, deletes the bot's topic memory and graph, and removes its leaderboard entry. The bot identity and name remain. Historical lesson snapshots and results remain available for read-only viewing and do not restore the cleared memory.

## Storage

The SQLite databases under `.local/` hold curriculum references, bot identities, topic memory, graph links and lesson history. The curriculum is rebuilt when its seed changes. Learner history and leaderboard results come from actual sessions. The app has no cross-device sign-in or shared account recovery.
