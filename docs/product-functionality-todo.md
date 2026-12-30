# Product functionality to-do

The immediate focus is the learner experience. Notes are built from what the
learner teaches the bot and updated incrementally in the background. Do not
prewrite notes for every catalogue topic. Build and review functionality in
small steps before undertaking commercial or launch work.

## Current task

- [x] Refresh an open topic notes page when the same learner teaches in another tab. Read the saved incremental notes without an AI call, preserve evidence drafts, and show a retry if refresh fails. The two-tab browser check covers a saved turn and a draft that is cleared before refresh.
- [x] Separate Home, Teach, Learn, Notes, Progress and Settings. Keep teaching and the bot's fresh test distinct from independent learner practice.
- [x] Give Home a teaching feature, independent-learning entry and saved-topic shortcuts with an empty state. Check the layout on desktop and mobile.
- [x] Keep topic notes focused on taught ideas, direct resource links and incremental annotations. Make resource provider and activity type visible.
- [x] Place linear-equation working in the relevant topic's practice choices. Keep progress views for learner work, bot results and upcoming work.

## Next, after owner review

1. [ ] Review the revised Home and navigation with the owner. Check that a new learner can find teaching, independent study and saved notes without explanation. Fix confusing placement before adding more controls.
2. [ ] Walk through teaching, drawing confirmation, a fresh bot test and its result on keyboard and mobile. Verify notes update without losing an unfinished annotation and that retries do not duplicate a turn.
3. [ ] Connect missed independent-check questions to focused practice where the current review flow leaves a gap. Keep unaided first answers and assisted retries separate. Reveal explanations only after the first answer is saved.
4. [ ] Extend typed, line-by-line working checks to a small set of reliably markable problems. Highlight the first questionable step, offer staged hints and allow edits. Keep unsupported notation uncertain.
5. [ ] Improve exact-topic and selected-level resource links where matching material exists. Label related-level or partial-topic links clearly and verify the destination.
6. [ ] Review a small set of subject-specific diagnostic and transfer activities with the owner before extending them. Keep the existing fraction and force activities available and avoid adding tools to unrelated topics.

For each step, run the relevant Python and JavaScript tests and the isolated
desktop and mobile browser walkthrough. Record gaps for owner review. A passing
automated check does not establish learning effectiveness.

## Improvement guide features

These points follow the supplied product improvement guide. Existing work should be checked before expanding it.

| Idea | Current direction |
| --- | --- |
| Rootlet | Independent learner checks and missed-question review are available. Check the remaining path from a missed question to focused practice before extending it. |
| TeachBack | Keep the saved teaching evidence, earlier and revised beliefs, and repair links. Verify that a repair points to the revised idea. |
| ShowWork | Typed GCSE linear-equation steps and staged hints exist. Expand carefully to further locally checkable problems. |
| Ask Why | Keep exact supporting excerpts, uncertainty and learner corrections. Check that brief answers can remain unclassified. |
| Taproot | Keep optional confidence and reasoning prompts. Add more targeted follow-ups only where the selection can be explained. |
| Retrace | The fraction diagnostic tests competing error rules and can abstain. Expand the rule library one reviewed topic at a time. |
| Hearback | Keep drawing confirmation and editing before ambiguous interpretations enter notes. Review repeated prompts and cancellation behaviour. |
| Stumper | A force challenge exists. Consider additional reviewed scenarios after the core teaching flow is polished. |
| LabelRush | Defer decision-budget exercises until the core workflow is strong and there is a clear topic to trial. Keep reasoning separate from outcome scores. |
| ZinSimi | Keep text-labelled help and reduced-motion controls. Consider optional expressions with text equivalents after core usability work. |

## Deferred until the app is ready

- [ ] Add optional cross-device profiles and recovery after agreeing how guest data migrates. Current profiles are browser-local.
- [ ] Obtain actual subject-specialist approval for specific content versions. Current brain links show associations and should not be presented as reviewed prerequisites.
- [ ] Test production-scale load against the intended deployment and measure real provider latency and cost.
- [ ] Evaluate further subject coverage and question types using owner and learner feedback. Keep generated bot tests fresh and retain first-attempt evidence.

## Deferred until functionality is agreed

Pricing, paid tiers, payments, commercial terms, hosting decisions and public
launch planning remain deferred. Revisit them when the owner asks.
