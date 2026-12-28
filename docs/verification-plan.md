# Verification plan

## V1 automated checks

Run commands from the repository root with Node.js 22.13 or newer.

| Layer | Command | Coverage |
| --- | --- | --- |
| Unit | `npm test` | Evidence rules, question priority, private scoring and mocked live dialogue |
| Component | `npm test` | Composer, learning record and accessibility preferences using React Testing Library |
| Integration | `npm test` | Session retry, stale revisions, deletion, failed saves, mocked live recovery and the complete deterministic learning loop |
| Launcher | `npm test` | Local launcher behavior |
| TypeScript | `npm run typecheck` | Type checking without emitting files |
| Lint | `npm run lint` | ESLint checks |
| Production build | `npm run build` | Next.js production compilation, type checking and route generation |
| Browser | `npm run browser:install` then `npm run test:e2e` | Playwright scenarios for teaching and checks, resume, narrow screens and keyboard preferences |

The full-loop integration test covers the seven core links, transfer, synthesis, report, private check, targeted reteaching and SQLite close/reopen persistence. Live tests use a mocked provider. No paid provider call is made by the automated suite.

## Recorded checks

- `npm test` passed 27 tests in 11 files in the Windows workspace.
- `npm run test:e2e` passed all 4 Playwright tests.
- `npm run typecheck` passed.
- `npm run build` passed with Next.js 16.5.3 and webpack after the frontend changes.
- Production HTTP smoke passed on an unused loopback port with a temporary SQLite file under `.local/`. Home returned 200, health identified TeachBack, creation returned revision 0, and a submitted turn returned revision 1 with E01 demonstrated. The report returned three strengths. The private check was retrieved at revision 1 with score 7.4. Deletion succeeded and a subsequent session request returned 404. The server and temporary files were removed.

Record the final browser and lint results in [the work board](tasks.md). Repeat the relevant checks after changes. Browser installation and real speech availability depend on the environment.

## V1 release scenarios

| ID | Scenario | Expected result |
| --- | --- | --- |
| V01 | Start as guest and refresh | The confirmed session resumes. Draft retention follows browser storage availability. |
| V02 | Submit a partial explanation | Supported evidence changes and a question targets a missing link. |
| V03 | Revise the soil misconception | Current evidence changes and the earlier turn remains in the conversation. |
| V04 | Repeat a submission after a timeout | One confirmed turn appears. |
| V05 | Submit a stale revision | Refresh is offered while the draft remains available. |
| V06 | Deny microphone access | Typing remains available and progress is preserved. |
| V07 | Use keyboard and screen reader | Controls, evidence and graph alternatives are reachable and labelled. |
| V08 | Finish early | An incomplete private report gives a next step. |
| V09 | Repeat a private check | The same evidence produces matching scores and supported items. |
| V10 | Delete a session | The session and its saved checks are removed. |
| V11 | Lose live dialogue availability | The draft and confirmed record remain. Retry or a separate labelled demo is available. |
| V12 | Use 320 px width or 200% zoom | Content remains readable without horizontal page scrolling. |

## Manual and live checks

- Verify keyboard-only navigation, screen-reader announcements, graph alternatives, focus return, zoom, contrast and reduced motion in light and dark themes. Record the browser, assistive technology and result.
- Test actual microphone permission denial, interrupted capture, transcript editing and playback on supported browsers. Check text fallback on unsupported browsers.
- With a configured OpenAI model and key, verify a live teaching session and recovery from an unavailable provider. This incurs provider usage and is not covered by mocked tests.
- Rehearse the [demo script](demo-script.md) with the labelled deterministic path. Record unresolved issues and skipped checks with reasons in the work board.

## Proposed experience targets

Measure these on a documented device and connection before adopting them as release gates.

- A deterministic turn should update the workspace within 500 ms after submission.
- Show pending status immediately for live turns.
- Keep the workspace usable before optional animation or speech loads.
- Reach the first teaching prompt in three primary actions or fewer.

## Deferred checks

Public ranking, publication, withdrawal, reviewed equivalent forms and shared persistence are planned. Add their integration and browser checks when those features are implemented. Verify that demo and practice results cannot be published, that board versions remain comparable, and that withdrawal removes the listing.

## Pilot evaluation

With appropriate consent, collect an initial explanation, a session and a distinct transfer response. Educators score causal links, misconception revision and transfer using a reviewed rubric. Ask learners about clarity, visual usefulness and ranking pressure when relevant. Report sample size, missing data and limitations. The pilot measures feasibility and cannot by itself establish learning gains.
