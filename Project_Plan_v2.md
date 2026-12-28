# TeachBack — Project plan v2

> Planning overview. Use the [documentation index](docs/README.md) for the current feature catalog, website design system, architecture and ordered work board.

This plan refines [v1](Project_Plan_v1.md). It preserves the learner-as-teacher experience and the Photosynthesis pilot. The first deliverable is one complete, accessible learning loop. The milestones below separate the dependable demo path from capabilities that need live services or a wider pilot.

## 1. Product goal

Help learners discover where their explanations break down by teaching a curious AI beginner. The partner asks one focused question at a time. A visual record shows which ideas and relationships the learner has demonstrated, with links to the learner’s words. A restricted Bot Knowledge Check then shows what the partner can explain from that record.

**Primary audience assumption**  Secondary-school learners studying introductory biology independently or in class. Validate reading level and lesson duration with teachers before a classroom pilot. Design a 10–15 minute first session, with an anytime exit and resume path.

**Success for a learner**  They can explain a causal link, revise a gap, apply the idea to a new scenario, and identify a useful next step. The app reports evidence from this session without claiming mastery or permanent AI training.

## 2. Scope and priorities

| Priority | Deliverable | Exit condition |
| --- | --- | --- |
| P0 | Photosynthesis, text teaching, evidence views, transfer, private report and practice check | A learner completes and resumes the full loop with deterministic fixtures. |
| P0 | Live adaptive conversation, validation and recovery | Valid learner explanations produce grounded updates and one question; failures preserve the draft and prior state. |
| P0 | Responsive, keyboard-accessible experience and optional voice/hybrid | Every step works in text; supported speech environments provide editable transcripts and a text fallback. |
| P1 | Opt-in seasonal leaderboard and ranked checks | Comparable, reviewed results can be published and withdrawn without exposing private conversation content. |
| P1 | Replay, additional visual polish and pilot evaluation | Seeded replay is clearly labelled; pilot measures can be collected with consent. |
| Later | More subjects, classroom dashboards, social sharing, cross-topic garden | Add only after the first loop meets its exit criteria. |

P1 remains part of the v1 delivery target. Keep it behind an unavailable state until its criteria pass. A private session never depends on ranking or an account. Teacher dashboards and classroom boards require a separate consent and governance decision.

## 3. Learner experience

### Entry and setup

1. The home page explains the activity in three steps and offers **Start teaching** and **Resume session** when a local session exists. Show the topic, estimated time, privacy summary and what the visual record means.
2. The topic screen presents Photosynthesis as available. Do not imply other topics can be started. Offer text by default, with voice and hybrid as optional modes. Explain microphone use before requesting permission.
3. Start a private guest session without registration. Ask for an alias only when publishing a ranked result. Provide a visible end-session action and explain where progress is stored.

### Teaching workspace

- On desktop, place the conversation beside a learning panel. On mobile, use clearly labelled **Conversation**, **Learning record** and **Progress** tabs. Keep the draft when switching tabs or modes.
- Keep the input, send action, hint and text/voice controls reachable. Show the current phase and a short explanation of the next milestone. Avoid a misleading percentage of mastery.
- The partner acknowledges the learner briefly and asks one question. A hint is optional and progressively more helpful. A learner can request clarification, skip a question or say they are unsure.
- Show a pending state after sending. Disable duplicate sends while preserving the submitted text. On failure, offer retry and edit. Only confirmed updates change the record.
- When a concept changes, announce a concise update and offer **See evidence**. Never move keyboard focus automatically. Let learners dismiss announcements and reduce motion.
- Let learners select **Teach next** from the map. The next question prioritizes this choice when it fits the current learning goal and explains if a prerequisite comes first.

### Learning record

Use one shared state for all views. The Brain highlights concepts and explained links. The Tree shows prerequisites, branches and transfer growth. The Map lists labelled relationships and their states. Provide a text/list alternative to every graph.

Each item displays **Unexplored**, **Developing**, **Demonstrated** or **Revisit**, plus an icon or text label. Selecting it opens an evidence panel with the learner’s exact excerpt, the relationship it supports and a suggested next question. An unexplored item has no invented evidence. Revised claims retain history and show the current interpretation. The timeline filters to meaningful events and can replay confirmed updates without changing the session.

### Transfer, check and reflection

1. After core concepts and links are demonstrated, offer a new scenario and a short synthesis. If gaps remain, offer focused practice and let the learner finish with an incomplete private report.
2. Run a private practice check using a snapshot of the demonstrated knowledge. Explain that the check evaluates the partner’s available teaching record. Show supported paths and unsupported areas without punitive animations.
3. Show strengths, gaps, transfer evidence and one recommended next step. **Reteach this idea** returns to the workspace with the selected gap. Preserve the prior report and create a new check after revision.
4. Offer a ranked check only when eligible. Preview the alias, topic, level, season and score before explicit publication. Keep private results available without publishing. Provide withdrawal and alias-change controls.

### Recovery and accessibility

- Save confirmed turns and state after each successful turn. Restore on refresh within the documented retention period; show the last saved time. Keep unsent drafts locally where appropriate and make their status clear.
- If speech permission is denied or recognition is unavailable, retain the session and offer typing. Never submit interim speech automatically. Let learners review and edit the final transcript before sending.
- If the live model is unavailable, preserve progress and offer retry or a clearly labelled deterministic demo. Demo activity never becomes a ranked result.
- Support keyboard navigation, visible focus, labelled controls, screen-reader status messages, text resizing, high contrast and reduced motion. Provide captions for speech and no audio-only instructions. Test layouts at narrow widths and 200% zoom.
- Make pause, resume, deletion and public withdrawal discoverable. Explain the effect of deletion before confirmation and report completion or failure clearly.

## 4. Learning model and pedagogy

The versioned Photosynthesis pack contains concept IDs, directed relationship IDs, prerequisites, evidence criteria, acceptable paraphrases, misconception probes, hint ladders, question templates, transfer prompts and an assessment blueprint. Record educational review and pack version. Begin with light energy, water, carbon dioxide, sugars, oxygen, chloroplasts and the relationship to cellular respiration. Distinguish matter from energy and distinguish photosynthesis from respiration.

Use these evidence rules:

- Mentioning a term alone can make it developing. Demonstrating a relationship requires an accurate explanation of that relationship.
- Record the source turn and exact excerpt for each accepted claim. Keep uncertainty and contradictions visible as revisit opportunities. A later correction supersedes the earlier interpretation while preserving history.
- If the learner asks for an answer, offer a small hint or a worked fragment, then invite an explanation. Record what the learner independently explains after help.
- Choose the next question in order of consequential contradiction, missing prerequisite, missing essential relationship, example, transfer and synthesis. Respect learner-selected goals when feasible.
- Completion requires the pack’s essential links, a resolved clarification opportunity, a transfer response and a synthesis. A learner need not make a misconception to complete the clarification step.

The tutor uses short age-appropriate replies with exactly one main question during teaching. A report or check result may be declarative. Validate structured results against known IDs, evidence references and allowed state transitions before saving. When a response cannot be validated, use a curated question and leave learning state unchanged.

## 5. Check and ranking design

Freeze the validated teaching record when a check begins. Use a constrained responder that can assemble answers only from that record, with explicit “not enough taught yet” outcomes for missing links. Evaluate against a separate versioned rubric. Prefer deterministic response construction and scoring for the pilot so a result can be reproduced without relying on a model’s background knowledge. If a model is introduced later, require equivalence tests before ranked use.

Cover core concepts, causal links, comparisons, misconception handling and transfer with equivalent forms. Use the same blueprint and scoring version within each board. Proposed pilot weighting is 25% concept coverage, 35% causal links, 20% misconception handling and 20% transfer. Validate weights and item equivalence with educators before enabling ranked publication. Report each dimension and its evidence; avoid a subjective “clarity” score until a reliable rubric exists.

Rank only completed eligible live sessions using reviewed forms. Set an explicit ranked-attempt policy before launch, initially one ranked attempt per topic and level per day with the season best displayed. Practice is unlimited. Ties share rank. Boards are grouped by topic, level, season and scoring version; never compare incompatible versions. Display aliases and results only, with no transcript or real name. Opt-in is off by default. Include a scoring explanation, a private correction request path and immediate withdrawal from public display. Pause ranking if review or fairness checks are incomplete.

## 6. Technical approach

Use Next.js and TypeScript for the web app, accessible UI primitives and Tailwind CSS for presentation, and Zod for shared contracts. Start with React state for the workspace and a single event reducer for learning views. Add graph libraries only if the text and SVG views cannot meet the interaction requirements. Use browser speech recognition and synthesis where supported, with text as the universal fallback.

Use a server-side model adapter for live dialogue and a deterministic adapter for fixtures. Keep topic logic, evidence evaluation, question selection and presentation separate. Persist sessions and events through a repository interface. Use local persistence for the initial guest demo and Supabase Postgres for shared results and optional accounts when ranked publication is introduced. Document the transition and retention behavior before enabling shared storage. Deploy the web app to Vercel for the demo if available.

### Data and interfaces

| Record | Required information |
| --- | --- |
| Session | ID, topic and pack version, phase, mode, timestamps and revision |
| Turn | ID, speaker, confirmed text, sequence and speech metadata only when needed |
| Evidence | Concept or edge ID, state, source turn and excerpt, review reason and superseded reference |
| Visual event | Stable ID, session revision, event type and evidence references |
| Check | Snapshot reference, form and rubric versions, per-item outcomes, score and practice/ranked status |
| Publication | Result reference, alias, topic, level, season, scoring version and withdrawal status |

Plan routes for creating and resuming sessions, submitting turns, generating reports, deleting sessions, starting checks, retrieving private results and publishing or withdrawing results. Return explicit pending, validation and retryable failure states. Use a client turn ID to make retries return the same confirmed result. Reject stale revisions with a clear refresh path. Define request and response types before building screens against them.

Keep raw audio out of storage by default. Explain what text is sent to a live provider before enabling it. Define guest expiration, deletion behavior, provider retention and public withdrawal behavior before a pilot. Collect analytics only with a stated purpose and appropriate consent. Do not use private conversations for training by default.

## 7. Delivery sequence

1. **Foundation** — Record shared contracts, topic schema, fixtures, commands and decisions. Build the topic picker and workspace shell. Check that a fresh checkout starts and tests run.
2. **Complete text loop** — Build the deterministic conversation, evidence states, accessible learning views, resume and private report. Demonstrate a correction from source turn to visual update.
3. **Live pedagogy** — Add the provider adapter, structured validation, question selection and fallback. Test contradictory, partial, off-topic and revised explanations. Verify that a failed turn leaves the saved record intact.
4. **Voice and transfer** — Add editable speech, captions and mode switching. Finish transfer, synthesis, the restricted practice check and targeted reteaching. Test denied permissions and unsupported browsers.
5. **Ranked publication** — Review the rubric and equivalent forms, implement explicit publication and withdrawal, and verify score reproducibility and board grouping. Keep rankings unavailable until these checks pass.
6. **Pilot and submission** — Run the full accessibility and mobile checklist, rehearse live and seeded demos, document limitations and run a consent-based feasibility pilot. Publish only supported claims.

The ordered execution board lives in [docs/tasks.md](docs/tasks.md). The current product requirements live in [docs/spec.md](docs/spec.md). Implementation has not started in the supplied framework.

## 8. Verification and evaluation

Use Vitest for evidence transitions, question priorities and scoring. Use component tests for input, evidence panels and mode switching. Use Playwright for the complete text loop, refresh/resume, failure recovery, mobile navigation and opt-in/withdrawal. Manually test keyboard-only use, a screen reader, reduced motion, zoom and microphone denial. Test deterministic fixtures on every build and live integration separately when configured.

For a small feasibility pilot, collect an initial explanation, a session and a distinct transfer prompt. Use an educator-reviewed rubric to compare causal links, revisions and transfer quality. Ask learners about clarity, visual usefulness and ranking pressure. Record completion and voluntary reteaching without assuming causal learning gains. Report sample size and limitations.

## 9. Demo and release criteria

Prepare three labelled fixtures for strong understanding, partial understanding and misconception revision. The two-minute demo follows a learner who initially attributes plant food to soil, revises the explanation using carbon dioxide, inspects the evidence, attempts a transfer prompt and reviews a private check. Show optional publication only if ranked mode is ready. Keep a deterministic replay available when live services are unavailable.

Release the private loop when a learner can complete it in text, resume it, inspect every demonstrated relationship, receive a reproducible check and delete the session. Release voice when permission and fallback tests pass. Release ranking only after educator review, reproducibility, explicit consent and withdrawal tests pass. Record skipped checks and known limitations in the work board.
