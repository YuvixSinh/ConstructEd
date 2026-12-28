# Ordered work board

Implementation is pending. Each feature task starts with a focused failing test, followed by the smallest passing change and a refactor. Record commands and results when completing a task. Dependencies follow the order below unless explicitly noted.

## 1. Foundation

- [ ] **F1 — Scaffold the app** · Orchestrator

  Create Next.js and TypeScript setup, linting, Vitest, component testing and Playwright. Record runtime and commands in README. Accept when a fresh install, build and smoke checks pass.
- [ ] **F2 — Define shared contracts** · Orchestrator

  Add schemas for sessions, evidence, events, reports and checks. Accept when schema tests cover valid and invalid fixtures and version fields.
- [ ] **F3 — Author the topic pack** · Pedagogy

  Add Photosynthesis concepts, links, probes, hints, transfer prompts and review notes. Accept when pack validation passes and every reference resolves.

## 2. Private text loop

- [ ] **T1 — Build the shell** · Frontend

  Create home, topic picker and responsive workspace against fixtures. Accept when keyboard navigation and mobile tabs preserve the draft.
- [ ] **T2 — Implement sessions** · Backend

  Add local guest persistence, create, restore, turn submission and deletion. Test repeated turns, stale revisions and failed saves.
- [ ] **T3 — Evaluate evidence** · Pedagogy and Backend

  Implement deterministic claim criteria and question priority. Test partial claims, contradictions, corrections and one-question replies.
- [ ] **T4 — Connect learning views** · Frontend

  Render Brain, Tree, Map, timeline and evidence panel from shared events. Test exact excerpts, revisions, list alternatives and focus return.
- [ ] **T5 — Verify the fixture workspace** · Quality

  Exercise text teaching, refresh and correction in browser tests. Confirm no duplicate turns after retry.

## 3. Live conversation and speech

- [ ] **L1 — Add live dialogue** · Backend

  Implement the provider adapter and structured validation. Test invalid responses, provider unavailability and unchanged confirmed state.
- [ ] **L2 — Add speech and preferences** · Speech

  Implement push-to-talk, editable transcripts, captions, playback and mode switching. Test denied permission, unsupported speech and text fallback.
- [ ] **L3 — Verify accessibility** · Quality

  Run keyboard, screen-reader, reduced-motion, contrast, zoom and mobile checks. Record manual results and unresolved issues.

## 4. Reflection and private checks

- [ ] **R1 — Transfer and synthesis** · Pedagogy

  Add completion criteria and targeted reteaching. Test a learner who needs a hint and one who needs no misconception correction.
- [ ] **R2 — Restricted check** · Assessment

  Freeze the record and construct responses from taught links. Test missing links and reproducible scoring with versioned fixtures.
- [ ] **R3 — Report and Observatory** · Frontend

  Show strengths, revisits, transfer and supported paths, including an incomplete report when ending early. Test source links and a new report after reteaching.

## 5. Ranked publication

- [ ] **P1 — Review assessment design** · Assessment

  Obtain educator review of rubric, equivalent forms, level and attempt policy. Record approval and versions before ranking.
- [ ] **P2 — Add shared persistence** · Backend

  Implement shared result storage and reviewed consent and identity flow. Test persistence, deletion and withdrawal behavior.
- [ ] **P3 — Publish optional results** · Assessment and Frontend

  Add preview, opt-in, filters, personal best and withdrawal. Test grouping, ties, ineligible results and public field selection.

## 6. Delivery

- [ ] **D1 — Run full checks** · Quality

  Run unit, component, integration, browser, lint and build checks. Record commands, results and any skipped checks.
- [ ] **D2 — Prepare demo and pilot** · Quality and Orchestrator

  Rehearse strong, partial and revised misconception fixtures. Document live fallback, consent, pilot measures and limitations.
