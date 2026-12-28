# Got It! product specification

## Purpose

Students learn by teaching a new bot with their own explanations and drawings. The original vision remains in [Project_Plan_v1.md](../Project_Plan_v1.md).

## Landing and curriculum

- Let learners choose a bot name, topic, subject, study level and teaching time.
- Match recognised topics against the KS3, GCSE and A-level curriculum catalogue. Show the selected scope before teaching.
- Allow unlisted topics to be scoped by the model. Broad topics are narrowed to a coherent lesson.
- Show only real completed knowledge-check scores on the leaderboard. Each browser profile has one leaderboard entry.

## Teaching and history

- Each new bot begins with an empty notebook and learns from the learner's input.
- Show the growing notebook as an interactive 3D brain, with a text alternative.
- Start the countdown when teaching begins. At zero, stop accepting teaching input and offer the knowledge check.
- Enforce the deadline on the server, including after refreshes.
- Closing a bot ends its active session and leaves a read-only visual history of messages, drawings, notebook changes and results.
- Creating a new bot closes the previous active bot for the same browser profile.

## Experience requirements

- Preserve keyboard access, readable labels, responsive layouts and reduced-motion preferences.
- Clearly label public leaderboard information before a learner starts.
- The browser stores the learner profile identifier locally. Cross-device sign-in is outside the current scope.
