# Got It!

Got It! is a learning-by-teaching web app. A student teaches a curious bot, watches its notebook become a 3D brain, and reviews the bot's knowledge check before and after the lesson.

The app builds on Aarush's implementation and the original [TeachBack plan](Project_Plan_v1.md).

## Run locally

Use Python 3.11 or newer. Create a virtual environment and install the dependencies.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY before starting the server.
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
~~~

Open http://localhost:8000. The saved demo works without a provider key. For live lessons, get a key from [Google AI Studio](https://aistudio.google.com/apikey) and set `GEMINI_API_KEY` in your local `.env` file. Keep that file out of source control, then restart the server if it is already running. The model and estimated spending limit can be changed in `.env`.

## Experience

- Choose a bot name, subject, and study level on the landing page.
- Teach through text or drawings and explore the animated 3D brain.
- Complete the knowledge check and inspect the evidence in the results.
- The leaderboard currently shows explicitly labelled sample entries.

## Tests

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
~~~

Live evaluation scripts in `evals/` call a paid provider and are not part of the normal test suite.

## Project map

- [Product specification](docs/spec.md)
- [Architecture](docs/architecture.md)
- [Task board](docs/tasks.md)
- [Original plan](Project_Plan_v1.md)
- [Aarush's write-up](WRITEUP.md)
