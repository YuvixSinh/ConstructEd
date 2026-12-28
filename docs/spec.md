# TeachBack product specification

## Purpose

TeachBack lets learners explain Photosynthesis to a curious AI beginner. Learners inspect evidence from their own words, practice transfer and review a private knowledge check. The record describes this session and does not represent permanent model training or mastery.

The audience is secondary-school learners studying introductory biology. Reading level and session duration remain pilot assumptions. The [feature catalog](feature-catalog.md) and [work board](tasks.md) describe the wider roadmap.

## Implemented v1 behavior

### Sessions and conversation

- Start a guest session in text, voice or hybrid mode. The guided demo uses deterministic topic rules. Live mode is offered when the server has an OpenAI model and API key configured.
- Resume confirmed sessions from My sessions. Pause by leaving the workspace. Delete a session through the session list after confirmation.
- Submit an explanation, request a hint or skip the current question. Each confirmed turn increments the revision. Repeating a submission ID returns the current confirmed session.
- Retain the draft when a request fails. Refresh on a stale revision. Live provider failures leave the confirmed record unchanged and do not silently switch to demo mode.
- Speech is an optional browser capability. Review the transcript before submitting it. When recognition is unavailable, continue with text. Read-aloud and accessibility preferences are optional.

### Learning record

- Brain, Tree, Map and timeline display the same confirmed evidence. Labels distinguish developing, demonstrated and revisit states. Unexplored items have no invented evidence.
- The Photosynthesis evaluator uses curated pattern rules for concepts, links and common misconceptions. It links accepted claims to exact source excerpts. Ambiguous wording may require clarification. This pilot evaluator does not understand every paraphrase.
- The question policy selects a focused prompt from the topic pack. A live provider can rephrase that prompt. Evidence evaluation remains deterministic in both modes.
- After core links, the learner receives a transfer prompt and synthesis prompt. An incomplete report is available at any point. Targeted reteaching adds a new revision.

### Reports and checks

- A report is generated from the current revision and shows strengths, revisits, transfer status and a next goal. The report is computed on request.
- A private practice check records the current revision and scores demonstrated concepts, links, selected misconception criteria and transfer. Its result is saved separately from later teaching. The rubric is provisional and intended for formative feedback.
- Practice checks use the saved evidence record. They do not query the live model for answers. The result shows supported and unsupported items and dimension scores.

### Storage and privacy

The local server stores sessions and checks in SQLite. The default file is `.local/teachback.sqlite`, with an optional `TEACHBACK_DB_PATH` override. Browser preferences and drafts remain local to the browser. Live dialogue sends the learner's submitted text and suggested question to the configured provider. Raw microphone audio is not stored by the application.

This release is intended for local use and demonstration. Shared deployment, account identity, retention scheduling and classroom consent require further work before a public or school pilot.

## Accessibility

Core flows work without a microphone or audio. Provide keyboard navigation, visible focus, labelled controls, status text and graph alternatives. Support reduced motion and text resizing. See the [design system](design-system.md) and [frontend plan](frontend-plan.md) for interaction details.

## Acceptance scenarios

| Given | When | Then |
| --- | --- | --- |
| A new guest | Starts Photosynthesis | A private session opens with one beginner question and an empty record. |
| A learner explains that light supplies energy | The turn is confirmed | The relationship links to the learner excerpt. |
| A learner says plants obtain food from soil | The next turn is selected | A gentle question probes the claim and the state shows a revisit opportunity. |
| A learner revises that claim | The revision is recognized | Current evidence changes and the earlier turn remains in the conversation. |
| A request fails | The learner retries | The draft remains and one confirmed turn is recorded. |
| Microphone permission is denied | Voice is selected | Text remains usable and progress is preserved. |
| A session lacks essential links | The learner ends early | A private incomplete report suggests a next step. |
| A check lacks a taught link | The learner runs practice | The corresponding item is unsupported. |
| A session is revised after a check | The learner opens the earlier check | It retains its original revision and score. |

## Deferred capabilities

Public leaderboards, ranked assessments, aliases, shared storage, account management, reviewed equivalent forms, educator dashboards and additional topics remain planned. No public ranking or publication endpoints are enabled in v1. Review the topic graph and rubric with educators and define consent and retention policies before a wider pilot.
