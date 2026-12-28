# Ordered work board

The [feature catalog](feature-catalog.md) provides stable feature IDs and observable acceptance examples. Tasks below map those IDs to build order. Backend implementation is available for the local v1 pilot. Unchecked tasks still need their full acceptance gates. Dependencies are cumulative within each section unless listed explicitly. Complete P0 before enabling P1 features.

For feature tasks, write a focused failing test first, verify the expected failure, implement the smallest passing change and refactor. Record commands, results, manual checks and skipped checks with reasons. Setup and documentation tasks may use setup smoke checks instead. Keep acceptance evidence with each completed task.

## 1. Foundation

- [x] **F1 — Scaffold and smoke-test the application** · Orchestrator

  Create Next.js and TypeScript setup, linting, Vitest, React Testing Library and Playwright. Record runtime, install, development, test, lint and build commands in README. Accept when a fresh install, startup and build succeed. No feature implementation is required for this setup task.

  Verification — Dependencies installed during scaffolding. `npm run typecheck` and `npm run build` passed. A production server on an unused loopback port returned home 200 and healthy service metadata. Session creation, turn submission, report, private check retrieval and deletion passed against a temporary SQLite database. The deleted session returned 404. The server was stopped and temporary files removed.
- [ ] **F2 — Define shared contracts** · Orchestrator · Depends on F1

  Define session, turn, evidence, visual event, report, check and publication schemas. Cover valid, invalid and versioned fixtures in schema tests. Agree on phase transitions and response states with frontend and backend before dependent work.
- [ ] **F3 — Author and validate Photosynthesis pack** · Pedagogy · Depends on F2

  Add concepts, directed links, prerequisites, evidence criteria, misconceptions, hint ladders, transfer prompts and review notes. Cover OP-04. Accept when IDs and references resolve and representative correct, partial and contradictory explanations have expected outcomes.

## 2. Private text loop

- [ ] **T1 — Build entry and workspace shell** · Frontend · Depends on F2

  Cover EN-01–03, CO-02, AC-01, AC-04 and OP-02. Build home, topic selection, mode choice and responsive workspace against fixtures. Component tests cover empty input, pending controls, keyboard navigation and draft preservation across tabs.
- [ ] **T2 — Implement session lifecycle** · Backend · Depends on F2

  Cover EN-04–09, CO-03, CO-11 and part of OP-02. Add local persistence, list, create, restore, pause, end and deletion. Integration tests cover repeated turns, stale revisions, failed saves, missing sessions and deletion. The UI shows confirmation only after persistence succeeds.
- [ ] **T3 — Evaluate evidence and select questions** · Pedagogy and Backend · Depends on F3 and T2

  Cover CO-01, CO-04–09, CO-13 and VI-11. Implement deterministic evidence rules, one-question selection, hint tracking and phase eligibility. Unit tests cover partial claims, contradictions, corrections, off-topic input and learners who need no correction.
- [ ] **T4 — Connect learning views and history** · Frontend · Depends on T1 and T3

  Cover VI-01–08, VI-10 and CO-12. Render Brain, Tree, Map, timeline and evidence drawer from shared confirmed events. Component tests cover exact excerpts, revised evidence, list alternatives, focus return and duplicate events.
- [ ] **T5 — Verify the fixture workspace** · Quality · Depends on T4

  Cover OP-03. Prepare strong, partial and revised explanations. Browser tests cover teaching, refresh, correction, retry and source navigation. Verify that retry does not duplicate a turn and fixtures remain labelled as demo.

## 3. Live dialogue and speech

- [ ] **L1 — Add live dialogue and recovery** · Backend · Depends on T5

  Cover CO-10, EN-08 and OP-05. Add a provider adapter and structured response validation. Test unavailable providers, invalid responses and unchanged confirmed state. Offer retry or a separate labelled demo.
- [ ] **L2 — Add speech and preferences** · Speech and Frontend · Depends on T1 and T2

  Cover SP-01–06, OP-01 and AC-03. Add push-to-talk, editable transcripts, playback, captions, mode switching and settings reset. Test denied permission, interrupted capture, unsupported speech and draft retention.
- [ ] **L3 — Verify accessibility** · Quality · Depends on L1 and L2

  Cover AC-01–05. Run keyboard, screen-reader, contrast, reduced-motion, zoom, mobile and speech-fallback checks. Record the tested environments and unresolved issues. Fix blockers before release.

## 4. Reflection and private checks

- [ ] **R1 — Add transfer and synthesis** · Pedagogy and Backend · Depends on T3

  Cover RF-01–02 and the completion part of CO-13. Add transfer prompts, synthesis, skip behavior and targeted reteaching. Test completion with and without a misconception and incomplete exits.
- [ ] **R2 — Build restricted checks** · Assessment · Depends on R1

  Cover RF-05 and RF-07. Freeze a validated record, construct responses from taught links and score with a versioned rubric. Test missing links, fixed fixtures and reproducible results. Practice and demo results remain unranked.
- [ ] **R3 — Build reports and Observatory** · Frontend and Assessment · Depends on R2 and T4

  Cover RF-03–04, RF-06 and RF-08. Show strengths, revisits, transfer, supported paths and one next action. Test source navigation, incomplete reports, failure recovery and a new report after reteaching.

## 5. Reviewed ranked publication

- [ ] **P1 — Review assessment design** · Assessment · Depends on R2

  Cover RF-09 and LB-01–02. Obtain educator review of rubric, equivalent forms, level and attempt policy. Record versions and review outcomes. Ranking stays unavailable until review passes.
- [ ] **P2 — Add shared persistence and continuity** · Backend · Depends on P1

  Cover EN-10 and LB-07. Implement shared result storage and reviewed consent and identity flows. Test persistence, session deletion and withdrawal. Keep guest learning usable without registration.
- [ ] **P3 — Publish optional results** · Assessment and Frontend · Depends on P2

  Cover LB-03–05 and LB-08. Add preview, explicit opt-in, filters, season best, alias changes and withdrawal. Test ties, incompatible versions, ineligible results and public field selection.
- [ ] **P4 — Explain results and support corrections** · Assessment and Frontend · Depends on P3

  Cover LB-06. Explain weights and attempt rules and provide a private correction-request flow. Test submission feedback and no public exposure of the request.
- [ ] **P5 — Add event replay** · Frontend · Depends on T4

  Cover VI-09. Add play, pause, stepping and exit over confirmed events. Test that replay never changes the current record and honors reduced motion.

## 6. Delivery

- [ ] **D1 — Run release checks** · Quality · Depends on L3, R3 and any enabled P1 tasks

  Cover OP-08. Run unit, component, integration, browser, lint and build checks. Map every enabled catalog feature to automated or documented manual acceptance evidence. Record skipped checks and reasons.
- [ ] **D2 — Prepare demo and pilot** · Quality and Orchestrator · Depends on D1

  Cover OP-06–07. Rehearse the soil misconception and correction, source evidence, transfer and private check. Label deterministic fallback. Document consent, pilot measures, limitations and a two-minute demo script.

## Release gates

### Backend verification record

The following checks passed in the local workspace.

- `npm test -- --run tests/unit/evidence.test.ts tests/unit/policy.test.ts tests/unit/assessment.test.ts tests/unit/live-dialogue.test.ts tests/integration/session.test.ts tests/integration/live-session.test.ts tests/integration/learning-loop.test.ts` — 7 files, 14 tests passed.
- `npm run typecheck` — passed.
- `npm run build` — passed with Next.js 16.5.3 and webpack. Production HTTP smoke passed for home, health, session lifecycle, report and private check.
- The focused backend ESLint run and `git diff --check` passed.

The full-loop integration test exercises the seven core links, transfer, synthesis, private report and check, targeted reteaching and SQLite close/reopen persistence. Other tests cover retry and stale revisions, hints, concept targeting, evidence excerpts, misconceptions and mocked provider success and failure.

### Backend acceptance still to verify

- **F2/F3** — Shared request schemas and curated Photosynthesis rules are present. Complete versioned response schemas, pack validation and educator review remain open.
- **T2/T3** — Local create, list, resume, submit and delete are implemented. Run the complete route and persistence failure matrix, including deletion and failed saves, before closing the tasks. Pattern matching covers selected paraphrases only.
- **L1** — The optional OpenAI adapter passes mocked tests. A real provider call was not made because it requires a configured model and API key. Verify a live session and provider failure handling in a configured environment.
- **R1–R3** — The deterministic loop and provisional private score pass integration tests. Review transfer and synthesis criteria with educators and complete browser report, source-navigation and accessibility checks.
- **P1–P4** — Ranked forms, educator approval, shared persistence, public publication and withdrawal are deferred. Keep ranking unavailable until those gates pass.
- **L3/D1/D2** — Complete manual accessibility, real speech, full browser, production build and demo rehearsal checks. Record their environments, results and any skipped checks before release.

- Private release requires the P0 loop, resume, deletion, text fallback and reproducible private checks to pass.
- Ranked release additionally requires P1 review, shared persistence, explicit publication and withdrawal checks. Disable ranking when review or comparable forms are missing.
- Later ideas in the catalog require a scope decision and a new dependency-aware task before implementation.
