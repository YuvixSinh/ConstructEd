# Get It?

Get It? is a learning-by-teaching website. Each learner profile has one persistent bot. Teach it with text or drawings, revisit its topic memories, and see how it performs on level-appropriate knowledge checks.

## Run locally

Install Python 3.11 or newer, then use the files in the repository root.

1. On Windows, double-click **Start Get It.cmd**. On macOS, double-click **Start Get It.command**.
2. The first run creates a virtual environment, installs dependencies and copies `.env.example` to `.env` if needed. Add your `GEMINI_API_KEY` to `.env` for live lessons. Get a key from [Google AI Studio](https://aistudio.google.com/apikey).
3. The browser opens at http://localhost:8000. Enter or accept a suggested bot name on the welcome screen.
4. Double-click **Stop Get It.cmd** or **Stop Get It.command** to shut down the local server. Keep the start window open while using the app. Restart after changing `.env`.

On macOS, if the launcher is not executable, run `chmod +x "Start Get It.command" "Stop Get It.command"` from Terminal. Linux users can run `python3 tools/local_app.py start` and `python3 tools/local_app.py stop` from the repository root. The start command accepts `--no-browser` if needed.

Keep `.env` private. Without a Gemini key the site can open, but live lessons and revision summaries require one.

### Get a free Gemini API key

1. Sign in to [Google AI Studio](https://aistudio.google.com/apikey) with your Google account.
2. On the **API Keys** page, copy your default key or select **Create API key** and choose a Google Cloud project. If you already have a Cloud project that is not listed, import it from **Dashboard → Projects** first.
3. For eligible projects and models, the free tier has usage limits and does not require setting up paid billing. Google may require project verification. Check [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) and [rate limits](https://aistudio.google.com/rate-limit) for current availability. Avoid enabling paid billing if you only want free-tier use.
4. Open `.env` in the repository root and set `GEMINI_API_KEY=your_key_here`. Save it, stop the app, then start it again. Keep the actual key out of GitHub and screenshots.

Google's free-tier data-use terms differ from paid-tier terms. Review the [Gemini API terms](https://ai.google.dev/gemini-api/terms) before entering personal or sensitive information.

### Manual setup

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY before starting.
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
~~~

For manual startup, stop the server with Ctrl+C in its terminal.

## Using the app

- Name your bot from the global header, then choose a subject, study level, topic and teaching time. The topic picker uses the curriculum catalogue and also accepts custom topics.
- Teach through text or drawings. The brain visualises stored ideas and their weighted connections. Open a topic in the notes browser for compact revision notes and diagrams.
- Search the notes library across subjects and levels, open topic-specific revision and practice links, save your own resource links, and download notes and annotations as Markdown. The download uses saved material without a model request. See [resource coverage](docs/topic-resources.md) for the supported topics and level labels.
- Choose **Quick recall** for a short lesson without an initial exam. After teaching, write what you remember and compare it with the recorded ideas. Quick recall has no verified score or leaderboard points.
- Add course references to a topic from **Manage course material**. Paste text or extract it locally from a PDF, DOCX or UTF-8 TXT file up to 5 MB. Review the extracted text before saving. References can be consulted during teaching and recall. They stay separate from the bot's taught ideas and do not enter AI prompts automatically.
- Choose **Practice** on a saved reference to create five learner questions. With explicit consent, a reference of 40–12,000 characters is sent to Gemini to create a cached check for that version. See supporting excerpts after answering. Attempts and scores are saved to the profile, and do not affect the bot leaderboard.
- Open a topic's notes and choose **Open topic practice** to create five recall questions from its current taught ideas. Creation requires consent and at least three distinct ideas totalling 80 characters. Questions are cached for the selected notes version. The notes may contain errors, so check the answers against course materials.
- For catalogue topics, **Generate study guide** creates a shared curriculum-based guide with a worked example and common mistake. The guide is cached for the topic and scope. No personal notes are sent to generate it. Review generated content against course materials.
- GCSE maths fractions and linear equations, and A-level differentiation, include original reference notes and 24 practice questions per topic. Choose a subtopic for worked explanations and saved results. Marking uses the local question bank.
- Open **Learning progress** to see your saved topics, practice attempts, self-rated reviews and the bot's best knowledge checks. These measures are shown separately.
- Open an **Independent learning check** from a topic's notes. Complete a baseline, an after-study check and a seven-day follow-up. Original banks cover selected topics at KS3, GCSE and A-level. Other catalogue topics can be prepared with two AI passes and shared across learners. See [learning checks](docs/learning-checks.md) for coverage and limitations.
- Pilot deployments can offer three free teaching sessions of up to 15 minutes. Set `PILOT_TRIAL_ENABLED=true` locally to enable the allowance. Paid tiers and prices remain undecided.
- Use **Profile data** to download a JSON copy or permanently delete this browser profile's saved learning data. Deletion requires confirmation. See [data operations](docs/launch-readiness.md#data-operations) for retention details.
- Use **Your review queue** after teaching. Recall a missing term from a saved idea, reveal the notes and rate the attempt. The next review is scheduled locally.
- Open **Revision plan** to set an exam date, daily review time and optional subject focus. The schedule uses saved review dates and opens each suggested review directly.
- Use the optional pilot survey to share usefulness, intended reuse, price expectations and the main obstacle. You can edit or remove your response.
- Operators can optionally display a hosted paid-pilot offer. It is disabled by default and requires manual payment reconciliation and fulfilment. See [launch readiness](docs/launch-readiness.md#optional-hosted-paid-pilot).
- Choose **Full bot knowledge check** to generate a 50-mark exam. The countdown begins when teaching starts. At expiry, finish the selected check.
- Close a lesson to keep its visual history. Later lessons use the same bot and restore knowledge for the selected topic.
- In full-check mode, Gemini generates a fresh, level-appropriate 50-mark paper before teaching and another when the bot sits its final check. Both cover the same scope. Exact repeats in the profile's topic history are rejected.
- Each topic's best completed 50-mark result contributes to the bot's leaderboard points. Improving that result adds points, and learning another topic can add more.

The browser stores a local learner profile identifier. History is associated with that browser and is not a sign-in account. The server stores topic memory, references, reviews, lesson snapshots and the seeded curriculum catalogue under `.local/` by default. Use the [backup and deployment instructions](docs/launch-readiness.md) to preserve data.

An optional PostgreSQL backend stores learner memory, lesson history and estimated model usage. Install `requirements-postgres.txt` and set `LEARNER_DATABASE_URL` to enable it. The curriculum remains local. PostgreSQL supports coordinated lesson workers. SQLite deployments use one worker. See the [PostgreSQL migration guide](docs/postgres.md) before moving existing data and the [optional deployment blueprint](deploy/render-postgres.yaml) for a paid configuration.

Notes update automatically when teaching is saved. Opening notes reads the locally maintained record and makes no Gemini request. The ideas reflect what was taught and may need checking against course materials. Both lesson modes use one combined Gemini request per teaching turn for notebook changes and the bot's reply.

## Curriculum

The catalogue contains 643 topic and level entries across the supported subjects, including French, Spanish and German at KS3, GCSE and A-level. Type in the topic field to see matching names and aliases. A match uses its stored objectives. Unlisted topics can still be scoped by Gemini. See the [curriculum sources and coverage](docs/curriculum.md) for details.

## Tests

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
~~~

With Node.js installed, run the browser module tests in PowerShell as well.

~~~powershell
$testFiles = @(Get-ChildItem tests -Filter '*.test.mjs' | ForEach-Object FullName)
node --test $testFiles
~~~

Tests use isolated local fixtures and mocked provider responses. Live lessons and revision summaries require Gemini access and may incur API charges. The estimated spending limit and model are configurable in `.env`. An optional live API check is available with `python evals/check_api.py` in the activated environment and may incur a charge.

The optional browser smoke test uses an isolated fake model. Install `requirements-ui.txt` and run `python -m tools.check_study_ui` with Edge installed. The [launch guide](docs/launch-readiness.md) also covers storage benchmarks and the persistent deployment template.

For aggregate voluntary survey results, run `python -m tools.feedback_report` in the application environment. Responses are linked to browser profiles and do not establish actual purchases.

Run `python -m tools.usage_report` for locally recorded token and cost estimates by model and role. It covers reported usage metadata and does not replace provider billing.

## Project map

- [Original TeachBack plan](Project_Plan_v1.md)
- [Student learning guide](docs/learning-guide.md)
- [Product specification](docs/spec.md)
- [Architecture](docs/architecture.md)
- [Task board](docs/tasks.md)
- [Product review and paid-pilot plan](docs/product-review.md)
- [Operator pilot dashboard](docs/pilot-dashboard.md)
- [Competitive priorities and validation](docs/competitive-roadmap.md)
- [Demand research](docs/market-demand.md) and [competitor research](docs/market-competition.md)
- [Latest market findings and launch decisions](docs/market-update-2026-12-29.md)
- [Independent checks and pilot reporting](docs/learning-checks.md)
- [Focused learning tools and drawing confirmation](docs/focused-learning-tools.md)
- [Typed linear-equation checking](docs/linear-working.md)
- [Offline question review](docs/outcome-review.md)
- [Launch readiness and storage measurements](docs/launch-readiness.md)
- [Latest synthetic performance measurements](docs/performance-2026-12-29.md)
