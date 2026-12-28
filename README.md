# Got It!

Got It! is a learning-by-teaching website. Create a bot, teach it with your own text or drawings, then see how it performs on a level-appropriate knowledge check.

## Run locally

Use Python 3.11 or newer. From the repository root in PowerShell

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY before starting.
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
~~~

Open http://localhost:8000. Get a key from [Google AI Studio](https://aistudio.google.com/apikey). Keep the key in `.env`. Restart the server after changing it.

## Using the app

- Choose a bot name, topic, subject, study level and teaching time.
- Teach through text or drawings. The brain visualises the notebook as it grows.
- The countdown begins when teaching starts. At expiry, finish the knowledge check.
- Close a bot to archive its visual history. A new lesson creates a new bot.
- Completed checks appear on the leaderboard. Each browser profile has at most one current leaderboard entry.

The browser stores a local learner profile identifier. History is associated with that browser and is not a sign-in account. The server stores lesson snapshots and the seeded curriculum catalogue under `.local/`.

## Curriculum

The catalogue contains scoped examples across KS3, GCSE and A-level. A matching topic uses its stored objectives. Unlisted topics can still be scoped by Gemini. References point to Department for Education subject content. The catalogue is a starting point and does not cover every exam board specification.

## Tests

~~~powershell
.\.venv\Scripts\python.exe -m pytest
~~~

Tests use local fixtures and mocked provider responses. Live lessons require Gemini access and may incur API charges. The estimated spending limit and model are configurable in `.env`.

## Project map

- [Original TeachBack plan](Project_Plan_v1.md)
- [Product specification](docs/spec.md)
- [Architecture](docs/architecture.md)
- [Task board](docs/tasks.md)
