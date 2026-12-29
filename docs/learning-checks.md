# Independent learning checks

## Coverage

The notes page offers a baseline, an after-study check and a seven-day
follow-up. Progress shows started checks and when a follow-up opens. The
questions assess the learner directly and never use the bot's taught notebook.
Answer explanations appear after the follow-up is submitted.
The completed check lists missed responses for review, starting with the
delayed form. A recorded confidence level is shown alongside the relevant
response. The first three are shown directly and the remainder can be expanded.
Each link opens the original question and explanation. These are review
suggestions for the submitted questions and do not establish mastery.

The ready-to-use catalogue contains 65 topic and level combinations. It
includes maths, biology, chemistry, physics, computing, English, history,
geography, business, economics, psychology, sociology, religious studies,
French, Spanish and German
at KS3, GCSE and A-level. The Science selector can use the relevant
biology, chemistry or physics topic. The Other selector can use an unambiguous
catalogue match. The original banks contain 630 questions in total.

Each of the 65 authored check scopes also has original local reference notes
and a worked example. These appear immediately on the topic notes page without
an AI request. Other recognised topics can use the optional shared study guide.
The [offline review packet](outcome-review.md) helps subject specialists review
questions and worked practice before a pilot.

Other recognised curriculum topics can be prepared from their catalogue scope.
This includes business, economics, psychology, sociology and religious studies
at all three levels. The foundation entries for business, economics, psychology
and sociology are preparatory topics. They do not represent separate compulsory
KS3 qualifications.
The first request uses two AI calls. A second pass answers without seeing the
proposed keys or explanations. A bank is stored only when all answers agree
and neither pass flags ambiguity. The result is shared by topic and curriculum
version, so later learners do not require new calls. Concurrent requests share
a short lease. A failed or interrupted preparation can be retried. Custom
topics without a catalogue match are not supported by this flow.

## Interpretation

The three forms have different questions and a common skill blueprint. Form
order is assigned per profile and topic and saved with the study. Original
maths forms contain six questions and other forms contain three. The original
banks and AI-prepared banks have not been reviewed by an independent teacher
or statistically equated. Two model passes can agree on an incorrect answer.
The linked curriculum pages establish scope, not endorsement or validation.

The learner chooses a planned study method. The app does not verify how they
studied or assign them to a comparison group. Scores describe these questions
and cannot establish causality, exam grades or subject mastery. The small
number of questions makes individual scores noisy. Use independently reviewed
questions and a controlled study before making efficacy claims.

## Storage and operation

Profile records hold the bank version, form order, stage, study method,
timestamps, selected options and scores. Submissions have idempotent IDs.
The server controls the seven-day wait. Profile export and deletion include
the learner records. Shared generated banks contain curriculum content only,
and remain available when a learner deletes their profile.

Keep published bank versions immutable. Introduce a new version when changing
questions or generation instructions, and retain readers for existing versions
while studies still refer to them. A curriculum scope change produces a new
generated bank identifier.

The progress view initially shows the 20 most recently started checks. Older
checks load on demand through `GET /api/profiles/{profile_id}/outcome-checks`.
The endpoint accepts `limit` from 1 to 100 and returns a `next_cursor` when
another page is available. Pass that cursor on the next request. Pages are
ordered by start time and topic ID, and scores and generated metadata are
loaded in batches.

## Pilot allowance

Set `PILOT_TRIAL_ENABLED=true` to offer three free sessions of up to 15
minutes. The Render blueprints enable it for pilot deployments. Local
development leaves it off unless configured. An allowance is consumed when
the lesson begins, and retrying that same start does not consume another.
Notes, review and checks remain accessible after the allowance is used.
Pricing and paid tier entitlements remain undecided. The existing optional
hosted checkout does not grant a paid entitlement.

The allowance is associated with a browser profile. Clearing browser storage
can create a new profile, so this is suitable for a small pilot and does not
establish durable cross-device accounts or reliable paid entitlements.

## Pilot reporting

Run `python -m tools.outcome_report` against the configured learner store.
The report groups checks by topic, bank version and self-selected study method.
It shows stage counts, mean scores, paired score changes and follow-ups due.
It also reports how many browser profiles started one, two or three sessions.
Small groups and small complementary counts are suppressed. Use
`--minimum-group 10` to raise the threshold and `--as-of` for a UTC cutoff.
The report reads SQLite or the configured PostgreSQL store without changing it.
Missing follow-ups can bias the results. Compare completion and due counts
before interpreting score changes. The report contains no profile identifiers.
