# Get It?

Get It? is a learning-by-teaching website. Each learner profile has one persistent bot. Teach it with text or drawings, revisit its topic memories, and see how it performs on level-appropriate knowledge checks.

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

- Name your bot from the global header, then choose a subject, study level, topic and teaching time. The topic picker uses the curriculum catalogue and also accepts custom topics.
- Teach through text or drawings. The brain visualises stored ideas and their weighted connections. Open a topic to inspect its history.
- The countdown begins when teaching starts. At expiry, finish the knowledge check.
- Close a lesson to keep its visual history. Later lessons use the same bot and restore knowledge for the selected topic.
- Gemini generates a fresh, level-appropriate knowledge check for each lesson. The check samples the selected topic's scope and carries 50 marks.
- Each topic's best completed 50-mark result contributes to the bot's leaderboard points. Improving that result adds points, and learning another topic can add more.

The browser stores a local learner profile identifier. History is associated with that browser and is not a sign-in account. The server stores topic memory, lesson snapshots and the seeded curriculum catalogue under `.local/`. Back up this directory to preserve the data.

## Curriculum

The catalogue contains 574 topic and level entries across the supported subjects. Type in the topic field to see matching names and aliases. A match uses its stored objectives. Unlisted topics can still be scoped by Gemini. See the [curriculum sources and coverage](docs/curriculum.md) for details.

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
