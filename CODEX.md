# Codex project notes

Codex loads the repository’s `AGENTS.md` as its persistent project instructions. Follow those shared rules first; this file adds the Codex-specific reminder to keep the project’s plan visible throughout a task.

Before substantive work, inspect the current task in `docs/tasks.md` and its requirements in `docs/spec.md`. For a larger change, keep the task broken into reviewable steps in `docs/tasks.md`, including acceptance criteria and verification commands. Update the board and relevant project docs as work progresses.

Read `docs/agent-guide.md` for ownership and handoffs. Role definitions are in `.codex/agents/` and reusable project skills are in `.agents/skills/`. Use the relevant role and skill instructions for the active task. The main agent owns shared contracts and integration.

Keep project files inside this repository. Use external services when the user explicitly requests them.
