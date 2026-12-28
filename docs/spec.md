# TeachBack product specification

## Purpose

Secondary-school learners teach a curious AI beginner about Photosynthesis. One focused question per turn helps reveal missing links. Learner evidence drives a visual record and a restricted Bot Knowledge Check. The app describes understanding demonstrated in this session without claiming permanent AI training or mastery.

The audience and 10–15 minute session length are pilot assumptions. See [the revised plan](../Project_Plan_v2.md).

The [feature catalog](feature-catalog.md) assigns stable IDs, priorities and acceptance examples. The [work board](tasks.md) maps enabled features to implementation tasks. The first release must complete P0. P1 is available only after its release gates pass. Later ideas need a new scope decision.

TeachBack is a responsive website accessed through desktop, tablet and mobile browsers. Core flows use web navigation and require no installation. Speech is an optional browser capability, and typing remains available everywhere.

## Required behavior

1. Start or resume a private guest session without an account. Offer text by default and optional voice or hybrid modes. Explain storage and live processing before use.
2. Teach in a workspace with a conversation and Brain, Tree and Map views of one shared evidence record. Each demonstrated claim or relationship links to an exact learner excerpt. Show unexplored ideas without fabricated evidence.
3. Ask one grounded question per teaching turn. Prioritize contradictions, prerequisites and missing links. Offer hints on request or after repeated difficulty. Allow skipping and uncertainty.
4. Preserve drafts on errors and mode changes. Confirm speech transcripts before sending. Display pending, saved and retry states. Resume confirmed progress after refresh.
5. Offer transfer and synthesis after core evidence is present. Allow an incomplete private report at any time. Show strengths, revisits, transfer and one next step. Reteaching creates a new revision and preserves prior reports.
6. Run a private check from a frozen validated record. The responder uses only taught claims and relationships. Grade with a separate versioned rubric. Show supported and unsupported outcomes with evidence.
7. Once reviewed, allow eligible live sessions to take a ranked check. Publish only after an explicit preview and opt-in. Group by topic, level, season and scoring version. Allow withdrawal and alias changes. Demo and practice results cannot rank.
8. Provide session deletion and explain its effect on public entries. Raw audio is not stored by default. Define retention and provider processing before the pilot.

## Detailed behavior

### Sessions and conversation

- Home offers Start teaching and Resume when a saved session exists. My sessions lists the topic, phase and last confirmed save time. Missing or expired sessions offer a route back to the list.
- The workspace supports pause, end with an incomplete report, and confirmed deletion. Pausing does not submit a draft. Session deletion also withdraws associated public results.
- A turn has a visible pending, confirmed or failed state. Preserve unsent text on failure, retry or refresh. A retry creates at most one confirmed turn. A stale revision prompts refresh while retaining the draft.
- Offer Hint, Clarify, Skip and I’m unsure. Hints progress from a small cue to a worked fragment. Record assisted explanations separately. Redirect off-topic input gently without changing the record.
- A learner may choose Teach next on a concept. Explain when a prerequisite must be addressed first.

### Learning record

- A term mention can be Developing. Demonstrating a relationship requires an accurate explanation linked to an exact learner excerpt. Contradictions create Revisit opportunities. Later corrections preserve earlier evidence while changing the current interpretation.
- Brain, Tree, Map and timeline share the same confirmed revision. Show Unexplored, Developing, Demonstrated and Revisit with labels and visual markers. Unexplored items show a goal without a fabricated excerpt.
- Evidence details link to the original turn and show revision history. Timeline replay, when enabled, is read-only and returns to the current revision on exit.
- Completion requires the pack’s essential links, a resolved clarification opportunity, a transfer response and synthesis. Accurate learners need not make a mistake to complete the loop. Learners may end early.

### Checks and reports

- A check freezes the validated record and uses a versioned rubric. Its responder uses only taught claims and links. Missing evidence produces an insufficient-evidence outcome.
- Reports show strengths, revisits, transfer and a recommended next action with source links. A selected revisit opens targeted reteaching. The new report is attached to the new revision and preserves the previous report.
- A repeated check on the same snapshot, form and rubric produces the same outcome. The Observatory shows supported paths and outcomes in text as well as graphics.
- Ranked checks require reviewed equivalent forms and a completed eligible live session. Initially propose one ranked attempt per topic and level per day. Keep practice unlimited. A board shows season best and shared ties within a topic, level, season and scoring version.
- Publication requires preview and explicit confirmation of alias, topic, level, season and score. Offer alias changes, withdrawal and a private correction request. Show the scoring and attempt rules.

### Preferences and recovery

- Text works in every flow. Voice is push-to-talk and shows a provisional transcript. The learner edits and confirms the final transcript before sending. Denied permission, unsupported speech or interrupted capture offers typing.
- Read-aloud is optional and supports pause, mute and replay. Preferences include text size, contrast, theme, reduced motion and supported speech settings. Reset restores defaults without deleting sessions.
- Provide loading, empty, pending, failure and retry states for each action. A failed live provider never replaces the learner’s session with demo data. Demo sessions are labelled and cannot rank.
- The deterministic demo covers strong, partial and corrected explanations. A pilot may collect optional feedback with a stated purpose and consent.

## Accessibility

All flows work without a microphone, sound or public sharing. Provide captions, keyboard navigation, visible focus, labelled controls, screen-reader status updates, graph list alternatives, text resizing, sufficient contrast and reduced motion. Use icons or labels alongside color. On mobile use labelled tabs and preserve drafts. Check 320 px layouts and 200% zoom. Visual tokens, component states and motion are specified in the [design system](design-system.md).

## Acceptance scenarios

| Given | When | Then |
| --- | --- | --- |
| A new guest | Starts Photosynthesis | A private session opens with one beginner question and an empty record. |
| A learner explains that light supplies energy | The turn is confirmed | The relationship links to the exact excerpt in every view. |
| A learner says plants obtain food from soil | The next turn is selected | A gentle question probes the claim and the state shows a revisit opportunity. |
| A learner revises that claim | The revision is validated | Current state changes and earlier evidence remains inspectable. |
| A request fails | The learner retries | The draft remains and one confirmed turn is recorded. |
| Microphone permission is denied | Voice is selected | Text remains usable and existing progress is preserved. |
| A session lacks essential links | The learner ends early | A private incomplete report explains the next step. |
| A check lacks a taught link | The responder answers | It reports insufficient teaching evidence and the rubric records the outcome. |
| A result is eligible | The learner previews and opts in | Only the listed alias and result fields appear on the matching board. |
| A public result exists | The learner withdraws it | It disappears from the board while private history follows the retention policy. |
| A learner has an unsent draft | They pause or change mode | The draft remains available and no turn is sent. |
| A learner makes a correct first explanation | They complete clarification, transfer and synthesis | Completion does not require a misconception. |
| A microphone becomes unavailable | Capture ends | The learner can edit available text or type without losing the session. |
| A session is revised after a check | The learner opens the earlier report | It still describes the original frozen revision. |
| A live provider is unavailable | The learner retries or chooses demo | Confirmed state remains intact and demo is separately labelled. |
| A learner changes accessibility settings | They resume the workspace | Preferences persist locally without altering evidence. |
| A ranked attempt is unavailable | The learner opens check options | The reason is shown and private practice remains available. |

## Deferred

Additional topics, classroom dashboards, social sharing, avatars and a cross-topic garden follow the complete Photosynthesis pilot. Public ranking remains unavailable until the rubric, equivalent forms and publication flow are reviewed.

## Open decisions

- Educators review the topic graph, reading level, rubric weights and equivalent forms before ranked use.
- The product owner sets guest retention, provider processing disclosures and classroom consent requirements before a pilot.
- Confirm live model availability and deployment settings during foundation work.
