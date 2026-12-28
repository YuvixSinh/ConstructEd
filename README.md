# TeachBack

TeachBack is a responsive learning website. Learners explain Photosynthesis to a curious AI beginner, inspect evidence of their explanations, and complete a restricted Bot Knowledge Check.

## Planning status

This repository currently contains the product and implementation plans. The application and its automated test suite have not been scaffolded. Start with the first unchecked item in [the work board](docs/tasks.md).

## Project map

| Document | Purpose |
| --- | --- |
| [Project plan v2](Project_Plan_v2.md) | Product direction, scope and delivery checkpoints |
| [Project plan v1](Project_Plan_v1.md) | Original plan retained for reference |
| [Specification](docs/spec.md) | Current product behavior and acceptance scenarios |
| [Architecture](docs/architecture.md) | Planned boundaries, contracts and routes |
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

## Development

The planned stack is Next.js, TypeScript, Tailwind CSS, Zod, Vitest, React Testing Library and Playwright. Supabase and Vercel are planned for the shared deployment. Start with local guest persistence and deterministic fixtures.

Foundation work must record the actual runtime version, install, development, test, lint and build commands here. No application commands are available yet.

## Working with agents

Read [AGENTS.md](AGENTS.md) and [CODEX.md](CODEX.md). Repository-local role definitions and skills are described in the [agent guide](docs/agent-guide.md). Follow the test-first workflow for feature changes.
