# Repository agent guide

## Roles and ownership

The main agent coordinates work and owns root configuration, shared contracts, integration and the work board. Delegate only when the user or applicable instructions request delegation. Agent definitions describe available roles for a future authorized delegation.

| Role | Primary ownership | Deliverable |
| --- | --- | --- |
| Orchestrator | Root setup, shared contracts, documentation | Dependency order, integration and acceptance evidence |
| Frontend | `src/app/`, `src/components/`, workspace UI state | Responsive accessible screens and evidence views |
| Backend | Session services, route handlers, persistence and dialogue adapter | Revisioned sessions and validated turn results |
| Pedagogy | Topic packs, question policy and evidence criteria | Reviewed Photosynthesis model and teaching fixtures |
| Speech | Speech adapters and controls | Editable transcripts, captions and graceful fallback |
| Assessment | Check, scoring and publication features | Reproducible restricted checks and reviewed ranking rules |
| Quality | `tests/`, demo fixtures and evaluation notes | Acceptance checks, accessibility results and demo rehearsal |

Agree on shared schemas before dependent work. Each role owns its focused tests. If a change crosses ownership boundaries, coordinate with the owner and record the contract change. Keep UI and service work reviewable in small changes.

## Repository skills

| Skill | Use when |
| --- | --- |
| `teachback-ui` | Building workspace screens, visual records or accessible interactions |
| `teachback-session` | Implementing session lifecycle, persistence or dialogue |
| `teachback-pedagogy` | Editing topic packs, evidence criteria or question policy |
| `teachback-speech` | Adding speech capture, transcripts or playback |
| `teachback-assessment` | Building restricted checks, reports or publication |
| `teachback-quality` | Verifying a milestone or preparing a demo |

Skill instructions live under `.agents/skills/`. Codex role definitions live under `.codex/agents/`. Read the relevant skill and the active task before work. If the host does not load these automatically, read the files directly.

## Handoff

1. Read the project entry guide, specification, architecture and active task.
2. State the task, files owned and dependencies. Coordinate any shared contract change with the orchestrator.
3. For a feature, add a focused test first and confirm the expected failure. Implement the smallest passing change.
4. Run relevant checks and record exact results, skipped checks and limitations.
5. Return changed paths, contract changes and remaining work. The orchestrator integrates and updates the board after acceptance passes.

## Planning boundaries

These files define roles and workflows. Use the work board for current implementation status. Commit each major verified change on `main`. Do not mark future milestones complete based on fixtures or plans alone.
