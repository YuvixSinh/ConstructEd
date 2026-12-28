# Architecture

## Runtime

FastAPI serves the static website and JSON API. The browser uses Three.js for the interactive brain, with a static fallback and reduced-motion support.

| Area | Responsibility |
| --- | --- |
| `app/main.py` | Session lifecycle, timed teaching and API routes |
| `app/engine.py` | Generate and check exams, update notebooks and assess results |
| `app/curriculum.py` | Seed and query the level-specific curriculum catalogue |
| `app/data/curriculum.psv` | Editable topic aliases, scopes and learning objectives |
| `app/brains.py` | Store lesson snapshots, history and result-backed leaderboard entries |
| `app/memory.py` | Maintain one bot per local profile, restore topic memory and import earlier lessons |
| `app/memory_graph.py` | Build weighted links and retrieve related ideas |
| `app/memory_api.py` | Expose bot identity, topic history and graph endpoints |
| `app/llm.py` | Gemini requests, structured responses and estimated spending |
| `app/views.py` | Browser-facing session and result representations |
| `static/` | Landing page, teaching interface, history and brain visualisation |
| `tests/` | Local functional tests with a mocked model |

## Data flow

A browser creates a learner profile identifier and sends it with a new lesson. The server resolves the profile's stable bot identity, checks the curriculum catalogue and prepares an exam. A new topic starts with an empty notebook. A matching topic, subject and level restores the bot's earlier notebook and evidence. Each lesson has its own chat view, deadline and saved snapshot.

Teaching updates the notebook and saves topic memory. The server enforces the selected deadline. Related ideas from the same bot can be retrieved as context for the updater and chat. Completing an exam updates the profile's latest leaderboard entry. Closing a lesson leaves its read-only history available.

## Topic memory and visualisation

Memory keys combine the canonical topic, subject and level. Catalogue aliases resolve to the same topic. The SQLite graph stores taught ideas as nodes with activation values and links ideas taught together or sharing terms. Repeated shared teaching evidence reinforces a link's weight. Retrieval scores topic matches and term overlap, then propagates scores over up to two weighted links. The graph can surface related context across topics while each lesson restores only its own topic notebook.

The animated brain visualises this associative graph. Its connections and activation values are application data. Gemini model weights are not trained or changed by teaching. Earlier lesson snapshots are imported on first bot access, with evidence references remapped when identifiers overlap.

## Identity and history

The profile identifier lives in browser storage and identifies one persistent bot. It is not a sign-in account. Clearing browser storage can remove UI access to the profile. Lesson history records the bot's notebook, messages, evidence and completed results. An active session can be resumed by refreshing while the server retains it. Saved history remains available for viewing after a server restart.

Renaming changes the bot's display name while retaining its identity and memory. The current leaderboard entry uses the new name. A full reset retires active lessons, deletes the bot's topic memory and graph, and removes its leaderboard entry. The bot identity and name remain. Historical lesson snapshots and results remain available for read-only viewing and do not restore the cleared memory.

## Storage

The SQLite databases under `.local/` hold curriculum references, bot identities, topic memory, graph links and lesson history. The curriculum is rebuilt when its seed changes. Learner history and leaderboard results come from actual sessions. The app has no cross-device sign-in or shared account recovery.
