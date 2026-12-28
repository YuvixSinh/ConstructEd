# Frontend implementation plan

## Navigation and screens

| Route | Primary experience | Acceptance |
| --- | --- | --- |
| `/` | Explain teach, watch and check. Start or resume a guest session. | Resume shows topic and last saved time. |
| `/topics` | Show the available Photosynthesis pack and mode choices. | Unavailable topics cannot be started. |
| `/learn/[sessionId]` | Conversation, input and learning record. | A draft survives mode changes and failed sends. |
| `/session/[sessionId]/summary` | Strengths, revisits, transfer and next step. | Evidence opens its source turn and reteaching resumes the session. |
| `/assessment/[assessmentId]` | Observatory with supported paths and outcome breakdown. | Each outcome explains which taught links were available. |
| `/leaderboard` | Topic, level and season filters, publication preview and withdrawal. | Private and demo results are never listed. |
| `/settings/accessibility` | Motion, text size, contrast and speech preferences. | Preferences persist locally and can be reset. |

## Workspace layout

On wide screens, keep the conversation and record side by side. The record has Brain, Tree and Map tabs plus a timeline. On narrow screens, use Conversation, Learning record and Progress tabs. Keep the composer reachable and retain its draft across tabs. Use a text list for every visual graph.

The composer includes send, hint and mode controls. Voice mode shows interim text, then an editable final transcript with an explicit send action. Provide playback pause, mute and replay. Explain permission requests before opening the microphone. On denial or unsupported speech, offer typing immediately.

The evidence panel shows the current state, exact learner excerpt, source turn, revision history and a suggested next question. Unexplored items show a goal without evidence. A learner can select Teach next. Close the panel with Escape and restore focus to the triggering control.

## State and interactions

Separate draft text and pending submission from confirmed session state. A workspace reducer consumes validated visual events from the server. It updates all views together and ignores duplicate event IDs. Keep the active tab and selected evidence in UI state. Use a client turn ID for retries and preserve the draft until confirmation.

Show explicit empty, loading, saved, offline, error and stale-session states. Retry does not duplicate a turn. On a stale revision, offer refresh while retaining the draft. If live dialogue is unavailable, offer retry or a clearly labelled demo session. Never silently switch the learner’s existing session into a demo.

## Accessibility and design checks

- Use semantic landmarks, labelled controls, visible focus and keyboard-operable tabs.
- Announce concise status updates without moving focus or reading the entire graph.
- Pair color with labels or icons. Support reduced motion, contrast and 200% zoom.
- Keep captions and text alternatives available for every spoken or graphical interaction.
- Check a narrow mobile viewport, keyboard-only navigation, screen-reader labels and microphone denial.

## Build order

1. Build the shell and topic picker against typed fixtures.
2. Add the composer, evidence panel, shared visual reducer and list alternatives.
3. Connect session creation, turn submission, restore and failure recovery.
4. Add transfer, report, reteaching and check screens.
5. Add speech controls and preference persistence.
6. Add publication and withdrawal only when the ranked backend is ready.

Component tests cover draft retention, evidence focus, mode switching and status messages. Browser tests cover the full loop, refresh, mobile tabs and withdrawal. Record manual accessibility checks in the work board.
