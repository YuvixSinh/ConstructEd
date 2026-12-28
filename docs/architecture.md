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
| `app/llm.py` | Gemini requests, structured responses and estimated spending |
| `app/views.py` | Browser-facing session and result representations |
| `static/` | Landing page, teaching interface, history and brain visualisation |
| `tests/` | Local functional tests with a mocked model |

## Data flow

A browser creates a learner profile identifier and sends it with a new lesson. The server checks the curriculum catalogue, prepares an exam and starts an empty bot notebook. Teaching updates the notebook and the saved snapshot. The server enforces the selected deadline.

Closing a bot retires its active session and leaves a read-only history snapshot. Completing an exam updates the profile's leaderboard entry. The browser stores the profile identifier locally, so clearing browser storage loses access to that history through the UI.

## Storage

The SQLite databases under `.local/` hold curriculum references and actual session history. The curriculum is rebuilt when its seed changes. Learner history is not seeded. The app has no cross-device sign-in or shared account recovery.
