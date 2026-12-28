# TeachBack

TeachBack is a responsive learning website. Learners explain Photosynthesis to a curious AI beginner, inspect evidence of their explanations, and complete a restricted Bot Knowledge Check.

## Run locally

Use Node.js 22.13 or newer and npm.

1. Run `npm ci` from the repository root.
2. On Windows, open `Start-TeachBack.cmd`. The launcher opens the website at `http://127.0.0.1:3000`.
3. Open `Stop-TeachBack.cmd` to stop the launched server.

On macOS or Linux, use `npm run app:start` and `npm run app:stop`. The same commands work on Windows. Set `TEACHBACK_PORT` before starting to choose another port. Use `npm run app:start -- --no-open` to leave the browser closed.

The launcher starts the Next.js development server and writes its process record and logs to `.local/`. It stops only the instance it started. For foreground development, run `npm run dev` and stop it with Ctrl+C. To serve a production build, run `npm run build` followed by `npm run start`.

## Optional live AI

The labelled demo works without an API key. To enable live beginner questions, copy `.env.example` to `.env.local` and set `OPENAI_API_KEY` and `OPENAI_MODEL` to values for an OpenAI model that supports structured responses. Restart the website after changing these values.

Live dialogue sends the learner’s explanation and teaching goal to OpenAI. Provider usage may incur charges. Evidence and scoring remain controlled by the local topic rules. A failed live request preserves the draft and offers retry.

## Development checks

| Command | Purpose |
| --- | --- |
| `npm test` | Run unit, component, integration and launcher tests |
| `npm run typecheck` | Check TypeScript |
| `npm run lint` | Run ESLint |
| `npm run build` | Build the production website |
| `npm run test:e2e` | Run Playwright browser tests |

Playwright requires its browser installation. Run `npm run browser:install` before the browser suite. The browser is installed under the ignored `node_modules` directory.

## Status

Version 1 targets the private Photosynthesis learning loop. See [the work board](docs/tasks.md) for completed and deferred milestones.

## Project map

| Document | Purpose |
| --- | --- |
| [Project plan v2](Project_Plan_v2.md) | Product direction, scope and delivery checkpoints |
| [Project plan v1](Project_Plan_v1.md) | Original plan retained for reference |
| [Specification](docs/spec.md) | Current product behavior and acceptance scenarios |
| [Architecture](docs/architecture.md) | Implemented boundaries, contracts and routes |
| [Frontend plan](docs/frontend-plan.md) | Screens, state, accessibility and build order |
| [Design system](docs/design-system.md) | Color, typography, layout, diagrams and interaction states |
| [Backend plan](docs/backend-plan.md) | Services, data flow and assessment behavior |
| [Feature catalog](docs/feature-catalog.md) | Prioritized capabilities and acceptance examples |
| [Topic content](docs/topic-content.md) | Photosynthesis concepts, relationships and teaching examples |
| [Verification plan](docs/verification-plan.md) | Release scenarios and test layers |
| [Demo script](docs/demo-script.md) | Rehearsal and labelled fallback |
| [Work board](docs/tasks.md) | Ordered tasks and verification |
| [Agent guide](docs/agent-guide.md) | Roles, ownership and handoff rules |
| [Documentation index](docs/README.md) | Sources of truth |

## Architecture

The website uses Next.js, React, TypeScript and Zod. The local session store uses Node.js SQLite at `.local/teachback.sqlite` by default. Set `TEACHBACK_DB_PATH` to override the file path. Browser speech is optional and text remains available. Shared deployment and reviewed rankings remain tracked in the work board.

Page routes live in `src/app`, reusable views in `src/components`, domain logic in `src/features`, and persistence and shared contracts in `src/lib`. Topic data lives in `src/data`. Tests are grouped under `tests` and launchers under `scripts`.

## Working with agents

Read [AGENTS.md](AGENTS.md) and [CODEX.md](CODEX.md). Repository-local role definitions and skills are described in the [agent guide](docs/agent-guide.md). Follow the test-first workflow for feature changes.
