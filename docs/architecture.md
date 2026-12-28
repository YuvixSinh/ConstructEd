# Architecture

## Runtime

The app uses FastAPI with Python and a static HTML, CSS and JavaScript frontend. The server serves the UI and JSON endpoints from the same origin.

## Responsibilities

| Path | Responsibility |
| --- | --- |
| `app/main.py` | HTTP routes and session lifecycle |
| `app/models.py` | Typed session, notebook and assessment models |
| `app/engine.py` | Teaching, notebook updates and exam orchestration |
| `app/prompts.py` | Model prompts and level-appropriate instructions |
| `app/llm.py` | Provider integration and usage accounting |
| `app/views.py` | Browser-facing session and result representations |
| `app/demo.py`, `app/data/` | Recorded demo and curated topics |
| `static/` | Responsive interface, drawing pad and interactive brain |
| `static/vendor/` | Locally bundled Three.js and its license |
| `tests/` | Automated application and interface checks |

## Data flow

The browser sends the topic and learning preferences when creating a session. The server prepares the exam and notebook, then returns a public session view. Each teaching message updates the notebook. The browser maps notebook evidence to the 3D brain and shows the final assessment through the results view.

## Boundaries

Sessions are currently held in memory and expire. Sample leaderboard entries are illustrative frontend data, with no shared rankings or accounts. Live model calls require local provider configuration. A saved demo remains available without a provider key.
