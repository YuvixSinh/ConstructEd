# Work plan

## Current delivery

- [x] Restore the existing web application and interactive brain.
- [x] Add Gemini configuration and level-aware exam generation.
- [x] Add curriculum lookup and bounded topic scopes.
- [x] Add a selectable, server-enforced teaching timer.
- [x] Store actual lesson snapshots and show visual history.
- [x] Replace sample rankings with completed-session leaderboard entries.
- [x] Verify the live-only flow with mocked provider responses and restart the local app.
- [x] Keep one stable bot identity per local profile and restore matching topic memory across lessons.
- [x] Store taught ideas and weighted associative links, retrieve related context and render the animated graph.
- [x] Import older lesson snapshots with remapped evidence references.
- [x] Verify topic isolation, graph retrieval, migration, identity and result-backed leaderboard behaviour with isolated databases and mocked model calls.
- [x] Generate a fresh knowledge check per new lesson and retain it for that lesson's before and after results.
- [x] Retry temporary Gemini service failures with bounded delays and verify recovery and exhaustion using mocked responses.
- [x] Filter topic suggestions by subject and level. Keep the picker in the page layout and verify keyboard, pointer, dismissal and stale-response behavior.
- [x] Add dedicated topic revision pages with back and home navigation, empty states, and cached Gemini summaries with optional diagrams. Verify with mocked provider tests and a live summary smoke.
- [x] Add a first-run bot naming screen and clickable local start and stop files. Verify onboarding, launcher controls and the test suite.

## Follow-up

- [ ] Expand and review the curriculum catalogue with subject specialists.
- [ ] Add cross-device learner accounts if required.
- [ ] Add opt-in publication and topic/level leaderboard filters.
