# TeachBack feature catalog

This is the build checklist for the Photosynthesis release. The [specification](spec.md) owns product behavior, [frontend plan](frontend-plan.md) owns interaction details, [design system](design-system.md) owns presentation, and [work board](tasks.md) owns delivery order. The catalog assigns stable IDs to observable capabilities. A feature is complete only when its acceptance example and applicable failure cases pass.

**P0** is the private learning loop and accessible demo. **P1** is the reviewed ranked release and additional polish. **Later** ideas are explicitly excluded from the initial release. All time limits and thresholds are proposed defaults until reviewed with educators and learners.

## Entry and session management

| ID | Priority | Feature and acceptance example |
| --- | --- | --- |
| EN-01 | P0 | Home explains Teach, Observe and Check in three steps. Start teaching opens the topic picker; Resume opens the last confirmed session. |
| EN-02 | P0 | Topic picker shows Photosynthesis as available with estimated duration and prerequisites. Future topics are visibly unavailable and cannot start. |
| EN-03 | P0 | Mode chooser defaults to text and explains voice and hybrid. Starting any mode creates one private guest session without registration. |
| EN-04 | P0 | My sessions lists local guest sessions with topic, phase and last saved time. An empty list offers Start teaching. |
| EN-05 | P0 | Pause returns home after confirmed progress is saved. Refresh restores the latest confirmed revision and identifies any unsent draft. |
| EN-06 | P0 | End session offers a private report even when incomplete. Cancel returns to the workspace without losing the draft. |
| EN-07 | P0 | Delete session explains the effect on history and public entries, requires confirmation and shows success or retry. Deleted sessions no longer appear in the list. |
| EN-08 | P0 | Explain storage, retention and live processing before a live session. A learner can choose the labelled deterministic demo when live processing is unavailable. |
| EN-09 | P0 | Expired or missing sessions show a useful recovery page with a route back to the session list and a new-session action. |
| EN-10 | P1 | Optional account continuity is available only after identity and consent flows are reviewed. Guest learning remains usable without an account. |

## Conversation and teaching policy

| ID | Priority | Feature and acceptance example |
| --- | --- | --- |
| CO-01 | P0 | The beginner opens with one broad question. Every teaching reply acknowledges the learner briefly and asks one focused question. |
| CO-02 | P0 | Composer accepts a nonempty explanation, preserves line breaks and supports an explicit Send action. Empty input shows an inline message. |
| CO-03 | P0 | Sending shows pending state and keeps the draft until confirmation. Repeated activation or retry records one turn. |
| CO-04 | P0 | A partial explanation triggers a question about one missing causal link. A term mention alone never demonstrates the link. |
| CO-05 | P0 | A contradiction creates a gentle revisit prompt that quotes or references the learner’s claim. A correction preserves history and updates current state. |
| CO-06 | P0 | Hint, clarify, skip and I’m unsure are available. Skipping does not mark an idea demonstrated; progressively stronger hints invite a fresh explanation. |
| CO-07 | P0 | If the learner asks for an answer, a brief hint or worked fragment is followed by one invitation to explain. Assisted evidence is labelled. |
| CO-08 | P0 | Off-topic input receives a short redirect to the active goal. No new topic nodes appear from unrelated statements. |
| CO-09 | P0 | A learner can select Teach next on a concept. The next question follows it when prerequisites allow, or explains the prerequisite first. |
| CO-10 | P0 | Live dialogue failure keeps the last confirmed state and offers retry. Demo mode is a separately labelled session and cannot become ranked. |
| CO-11 | P0 | Long or invalid input receives a clear correction message while preserving text. A stale revision offers refresh with the draft retained. |
| CO-12 | P0 | The conversation history labels learner and partner messages, supports keyboard navigation and lets a source link scroll to the referenced turn. |
| CO-13 | P0 | A resolved clarification opportunity, essential links, transfer response and synthesis unlock the completed state. Learners who start with accurate explanations can finish without making a mistake. |

## Evidence and visual learning record

| ID | Priority | Feature and acceptance example |
| --- | --- | --- |
| VI-01 | P0 | Brain shows concepts and directional relationships with text labels. Selecting either opens its status and evidence. |
| VI-02 | P0 | Tree maps roots to prerequisites, branches to mechanisms, leaves to demonstrated claims and flowers to transfer. A revisit uses a signpost. |
| VI-03 | P0 | Map shows labelled directed edges and a grouped list alternative. Selecting a relationship identifies both endpoints and its evidence. |
| VI-04 | P0 | Unexplored, Developing, Demonstrated and Revisit have distinct text and shape treatments. Every view derives from the same confirmed revision. |
| VI-05 | P0 | Evidence drawer quotes the exact source excerpt and links to the turn. Unexplored ideas show a learning goal with no invented quote. |
| VI-06 | P0 | A corrected claim shows current and previous evidence with revision order. Earlier reports remain tied to their original revision. |
| VI-07 | P0 | Timeline groups meaningful events by turn and supports source navigation. Duplicate event IDs do not duplicate entries. |
| VI-08 | P0 | Text alternatives expose all graph states and relationships. Keyboard users can select an item and return to the triggering control. |
| VI-09 | P1 | Replay provides play, pause, previous, next and exit over confirmed events. Exiting returns to the current state without modifying it. |
| VI-10 | P0 | New evidence produces a concise dismissible update and See evidence action. Reduced motion uses a static highlight. |
| VI-11 | P0 | The Brain explanation states that it is a session record. The UI never reports permanent training or a mastery percentage. |

## Speech and accessibility

| ID | Priority | Feature and acceptance example |
| --- | --- | --- |
| SP-01 | P0 | Voice uses push-to-talk with explicit recording state. Permission is requested only after the learner selects the microphone. |
| SP-02 | P0 | Interim speech appears as provisional text. Final transcript is editable and requires Send before a turn is created. |
| SP-03 | P0 | Denied permission, no microphone, interrupted capture and unsupported browser all retain the session and offer typing. |
| SP-04 | P0 | Hybrid mode provides editable speech and readable replies. Switching modes stops capture and preserves the draft. |
| SP-05 | P0 | Optional read-aloud provides play, pause, mute and replay. Captions remain visible and playback never blocks input. |
| SP-06 | P0 | Speech preferences offer voice and speed where supported. If a chosen voice is unavailable, show the default and keep text usable. |
| AC-01 | P0 | All controls work by keyboard with visible focus and meaningful accessible names. Dialog close restores focus. |
| AC-02 | P0 | Status changes are announced concisely to screen readers. Graph updates do not move focus or repeatedly read the full graph. |
| AC-03 | P0 | Text resizing, high contrast, light and dark themes and reduced motion persist locally and can be reset. |
| AC-04 | P0 | At 320 px width and 200% zoom, core flows remain usable without horizontal page scrolling. Workspace tabs preserve drafts. |
| AC-05 | P0 | Color is paired with labels or icons, speech with captions and diagrams with lists. No activity requires sound or a microphone. |

## Reflection and Bot Knowledge Check

| ID | Priority | Feature and acceptance example |
| --- | --- | --- |
| RF-01 | P0 | Transfer presents a new scenario using the taught concepts. Record the explanation and evaluate its links against the pack. |
| RF-02 | P0 | Synthesis asks for a short connected explanation after transfer. A skipped response remains incomplete with a private report available. |
| RF-03 | P0 | Report shows strengths, revisits, transfer, and one next action with links to source turns. An early report labels missing evidence. |
| RF-04 | P0 | Reteach this idea returns to the selected gap. A new revision and report preserve the earlier snapshot. |
| RF-05 | P0 | Private check freezes the current validated record and constructs answers only from its claims and links. Missing links yield insufficient evidence. |
| RF-06 | P0 | Observatory shows each question, supported paths and outcome. The score breakdown references the rubric version and frozen revision. |
| RF-07 | P0 | Repeating a check on the same snapshot, form and rubric yields the same result. Practice checks can be repeated and never enter rankings. |
| RF-08 | P0 | Check or report processing failure retains the session and offers retry. A completed prior result remains available. |
| RF-09 | P1 | Educator-reviewed equivalent forms and scoring versions support ranked checks. Unreviewed forms and demo sessions remain ineligible. |

## Ranking and sharing

| ID | Priority | Feature and acceptance example |
| --- | --- | --- |
| LB-01 | P1 | Eligibility requires a completed live session and reviewed form. Show the reason when a ranked check is unavailable. |
| LB-02 | P1 | Ranked attempt policy initially allows one attempt per topic and level per day. Practice remains available after the limit. |
| LB-03 | P1 | Publication preview shows alias, topic, level, season and score. Nothing is public until the learner explicitly confirms. |
| LB-04 | P1 | Board filters by topic, level, season and scoring version. Ties share rank and each learner’s season best is shown. |
| LB-05 | P1 | Alias changes and withdrawal update the public listing. Private reports and transcript excerpts never appear on the board. |
| LB-06 | P1 | How scoring works explains dimensions, weights and attempt rules. A private correction request has a visible submission outcome. |
| LB-07 | P1 | Session deletion also withdraws associated public entries. Failed withdrawal displays retry and never reports success prematurely. |
| LB-08 | P1 | A season change starts a new board while private history remains subject to retention. Incompatible scoring versions are never mixed. |

## Operations, settings and demo

| ID | Priority | Feature and acceptance example |
| --- | --- | --- |
| OP-01 | P0 | Settings expose accessibility, speech and theme preferences plus Reset. Changes apply without losing the current session. |
| OP-02 | P0 | Loading, empty, offline, stale and retry states each provide a useful next action. Saved appears only after confirmation. |
| OP-03 | P0 | Deterministic fixtures cover strong, partial and revised explanations. Each replay is labelled demo and produces repeatable events and checks. |
| OP-04 | P0 | Topic-pack validation checks unique IDs, edge endpoints, evidence criteria and prompt references. An invalid pack cannot start a session. |
| OP-05 | P0 | Provider availability is visible before live use. A missing provider leaves the deterministic demo usable. |
| OP-06 | P1 | Pilot materials collect optional feedback on clarity, visual usefulness and competition pressure with a stated purpose and consent. |
| OP-07 | P1 | Demo script covers the soil misconception, revision, source evidence, transfer and private check in about two minutes. |
| OP-08 | P1 | Release checklist records automated checks, manual accessibility results, known limitations and skipped checks with reasons. |

## Deferred ideas

| ID | Priority | Feature | Entry condition |
| --- | --- | --- | --- |
| LT-01 | Later | Additional topic packs | Educator-reviewed graph, probes, transfer prompts and equivalent assessment forms per topic. |
| LT-02 | Later | Private misconception gallery | Learners can choose to revisit prior corrections and understand retention. |
| LT-03 | Later | Cross-topic Memory Garden | Multiple reviewed packs and explicit links between their concepts exist. |
| LT-04 | Later | Classroom insights | Separate consent, educator review and a defined aggregate reporting policy are in place. |
| LT-05 | Later | Classroom or friends boards | Membership and consent design is reviewed for the intended audience. |
| LT-06 | Later | Cosmetic collections and avatars | Learning flow is validated and cosmetic rewards do not pressure learners. |

## Coverage rules

Each P0 and P1 feature must map to a work-board task and at least one automated or documented manual acceptance check. Test happy paths and the relevant empty, pending, failed, repeated and resumed states. Test speech and accessibility on supported environments and record the browser and assistive technology used. Deferred ideas require a new scope decision before implementation.
