# Project operating guide

This file is the agent entry point and applies to the whole repository. Read it before changing files.

## Start here

1. Read `README.md` for the project map and setup instructions.
2. Read `docs/README.md` for documentation ownership and where project context lives.
3. If working in Codex, read `CODEX.md` for Codex-specific workflow notes.
4. Read `docs/spec.md` before changing product behavior or implementation.
5. Read `docs/tasks.md` and continue the first unchecked task in order. If the board is empty, clarify the next task in the docs before implementation.
6. Read relevant architecture notes in `docs/architecture.md` and decisions in `docs/decisions/` when they exist.

## Change workflow

- For feature work, write or update a focused test in `tests/` first, run it to confirm it fails for the expected reason, then implement the smallest change and run the relevant tests again.
- Do not add implementation code before its test unless the task is explicitly documentation, setup, or another non-feature change. Explain any necessary exception in the task notes.
- Keep modules focused. Aim for fewer than 150 lines per source file; split files when that improves clarity, not just to satisfy a count.
- Keep `docs/spec.md` as current intended behavior and `docs/tasks.md` as the ordered execution board. Update both when scope or completion changes.
- Do not mark a task complete until its acceptance criteria are met and required checks pass. Record skipped checks and why.
- Prefer small, reviewable changes. Do not overwrite user changes or unrelated project decisions.

## Conventions

- Use the project’s established language, commands, formatting, and test tools; document them in `README.md`.
- Put durable product requirements in `docs/spec.md`, system structure in `docs/architecture.md`, and significant tradeoffs in `docs/decisions/`.
- Keep credentials, local machine state, and generated output out of source control.
- When creating a new project from this framework, replace bracketed template text and remove irrelevant stack-specific folders and examples.

## TeachBack planning and roles

Read `docs/frontend-plan.md`, `docs/design-system.md`, `docs/backend-plan.md` and `docs/agent-guide.md` for implementation ownership. Use `docs/feature-catalog.md` to map tasks to acceptance criteria. Repository skills are in `.agents/skills/` and Codex role definitions are in `.codex/agents/`. Use the relevant skill for the active task. The main agent owns integration and shared contracts. Delegate only when requested by the user or applicable instructions.

The website uses Next.js and TypeScript. Follow the ordered board in `docs/tasks.md`. Record actual verification results and keep planned capabilities clearly labelled. Commit each major verified change on `main`.
