# Verification plan

## Test layers

| Layer | Coverage | Evidence |
| --- | --- | --- |
| Unit | Topic references, evidence transitions, question priorities, scoring and phases | Vitest cases with fixed inputs and outputs |
| Component | Composer, evidence drawer, tabs, speech fallback, report and preview | React Testing Library assertions for actions and accessible labels |
| Integration | Revisions, repeated turns, persistence adapters, reports and checks | Matching outcomes across local and shared test repositories |
| Browser | Start, teach, revise, refresh, finish, reteach, publish and withdraw | Playwright runs with deterministic fixtures |
| Manual | Keyboard, screen reader, zoom, contrast, reduced motion and microphone denial | Dated checklist with device, browser, result and issues |

## Release scenarios

| ID | Scenario | Expected result |
| --- | --- | --- |
| V01 | Start as guest and refresh | The confirmed session resumes and the draft is retained where available. |
| V02 | Submit a partial explanation | Only supported concepts change. The next question targets a missing link. |
| V03 | Revise the soil misconception | The current link updates and the earlier excerpt remains in history. |
| V04 | Repeat a submission after a timeout | One confirmed turn appears. The client receives the existing result. |
| V05 | Open a stale revision | The learner can refresh without losing the draft. |
| V06 | Deny microphone access | Typing remains available and progress is preserved. |
| V07 | Use keyboard and screen reader | Controls, evidence and graph alternatives are reachable and labelled. |
| V08 | Finish early | An incomplete private report gives a concrete next step. |
| V09 | Repeat a check on one snapshot and form | Item outcomes and scores match. Missing links remain unsupported. |
| V10 | Preview and publish an eligible result | Only approved public fields appear on the matching board. |
| V11 | Withdraw a result or delete its session | The public listing disappears and the user sees confirmation. |
| V12 | Attempt to rank a demo or practice result | The action is unavailable and no listing is created. |
| V13 | Lose live dialogue availability | The draft and confirmed record remain. Retry and labelled demo options are clear. |
| V14 | Use 320 px width or 200% zoom | Content remains readable without horizontal page scrolling. |

## Proposed experience targets

Measure these on a documented test device and connection before adopting them as release gates.

- A deterministic turn should update the workspace within 500 ms after submission.
- Show pending status immediately for live turns. After 10 seconds, offer a way to stop waiting.
- Keep the workspace usable before optional animation or speech loads.
- Reach the first teaching prompt in three primary actions or fewer.

## Fixtures

Maintain strong, partial and misconception-revision sessions with fixed topic versions, turns, evidence events, reports and check outcomes. Include empty input, ambiguous language, off-topic text, hints, skipped questions and a failed turn. Label demo fixtures and keep them ineligible for ranking.

## Pilot evaluation

With appropriate consent, collect an initial explanation, a session and a distinct transfer response. Educators score causal links, misconception revision and transfer using a reviewed rubric. Ask learners about clarity, visual usefulness and ranking pressure. Report sample size, missing data and limitations. The pilot measures feasibility and cannot by itself establish learning gains.

## Recording results

For each milestone, record commands, results, environment and skipped checks in the work board. Application tests do not exist yet. Run automated and manual checks after scaffolding.
