# Competitive priorities and validation

The evidence in [competitive research](market-competition.md) and
[demand analysis](market-demand.md) identifies hypotheses worth testing. It does
not establish product-market fit, a price or a learning advantage. The current
priority is product functionality and usability, as tracked in the
[functionality to-do](product-functionality-todo.md).

| Learner need | Alternative to test against | Current implementation | Evidence needed |
| --- | --- | --- | --- |
| Explain a difficult topic and find gaps quickly | TeachBack and ChatGPT Study Mode | Quick teaching, saved evidence, self-recall and optional bot checks | Observe time to first useful explanation, completion and independent accuracy. Ask which workflow learners would choose again. |
| Keep useful revision notes as understanding changes | RemNote and Gemini Notebook | Incremental background notes from teaching, source history and annotations | Measure corrections found by subject reviewers, note reuse after one week and time spent editing. |
| Practise and revisit weak areas | Quizlet, Knowt and Anki | Optional source-based and taught-note questions, self-rated review scheduling and an exam-date plan | Compare delayed, independently written questions after equal study time. Repeated cached questions can inflate practice scores. |
| Find relevant exam resources quickly | Save My Exams and Physics & Maths Tutor | Topic-specific links with level, access and related-subtopic labels | Ask learners to find a matching worksheet. Check destination accuracy and whether subscription barriers stop them. |
| See progress without confusing different scores | StudySmarter and RemNote | Separate learner practice, self-rated reviews and bot assessment results | Test whether learners can correctly explain each score and choose a next action. |

## Next development gates

1. Review the new Home and navigation with the owner. Verify that learners can
   distinguish teaching the bot from practising independently.
2. Complete the teaching and note-update walkthrough on desktop, mobile and
   keyboard. Check that a new lesson generates a fresh bot test and that
   annotations add to the existing notes.
3. Review the missed-question-to-practice path and improve it where needed.
   Extend worked checks and resource coverage one reviewed topic at a time.
4. Use the [functionality to-do](product-functionality-todo.md) for acceptance
   checks and sequence decisions. Avoid adding dashboard controls without a
   clear learner need.

## Later validation

The owner has deferred cross-device accounts, actual teacher approvals and
production-scale load tests until the app is ready. Pricing and payments also
remain deferred. The following is a proposed validation sequence to revisit
then, not a launch commitment.

1. Recruit adults preparing for a specific topic. Record current tools and reasons for declining the trial.
2. Compare the same task with a free general-purpose assistant and the learner's usual tool. Counterbalance order where practical and record time, completion and observed confusion.
3. Check delayed recall with independently written questions. Keep practice scores, self-ratings and bot scores separate from this outcome.
4. If the owner elects to test a paid pilot, state its price and terms clearly. Record offers, purchases, refunds and repeat use. The [operator dashboard](pilot-dashboard.md) reports available evidence and identifies missing samples.
5. Expand only after reviewing quality, repeat use, actual costs and purchases. Test parent and school purchasing separately before targeting younger learners or institutions.
