# Get It? product specification

## Purpose

Students learn by teaching their persistent bot with their own explanations and drawings. The original vision remains in [Project_Plan_v1.md](../Project_Plan_v1.md).

## Landing and curriculum

- Greet new browser profiles with a welcome screen that offers an editable bot name suggestion. Create the bot only after the learner confirms the name.
- Let learners name their one persistent bot in the global header and choose a topic, subject, study level and teaching time for each lesson.
- Offer a searchable topic picker filtered by subject and level, with custom topics still available.
- Show matching topics directly beneath the text being entered. Keep the bot name in the global header.
- Filter suggestions by the selected subject and level. Science searches the three sciences and Other searches across subjects. Keep suggestions in the page layout so they never cover Start lesson.
- Support keyboard and pointer selection. Dismiss suggestions on selection, submission, Escape or leaving the form. Ignore late results after dismissal and preserve custom input.
- Match recognised topics against the KS3, GCSE and A-level curriculum catalogue. Show the selected scope before teaching.
- Allow unlisted topics to be scoped by the model. Broad topics are narrowed to a coherent lesson.
- Generate a fresh 50-mark knowledge check with Gemini for the chosen topic and level. Show the scope because a single check samples only part of a topic.
- Offer quick recall as the default. Start teaching without generating an exam, then let the learner write a recall response and compare it with recorded ideas. Quick recall does not award leaderboard points.
- Generate a new check for each new lesson. Keep that check for the lesson's before and after results and for retries within the same lesson.
- Retry temporary Gemini HTTP 500, 502, 503 and 504 responses up to three attempts with short delays. Show a clear temporary-unavailability message if retries fail. Keep rate-limit and other errors distinct.
- Show only real completed knowledge-check results on the leaderboard. Sum each topic's best 50-mark result into one entry per browser profile. Repeating a check without improving the best score does not add points.

## Teaching and history

- Each browser profile has one persistent bot. Its topic notebooks grow from the learner's input and are restored when that topic is revisited.
- Store ideas with their source messages and revision history. Maintain weighted connections between related ideas across topics.
- Show the full stored graph as an interactive 3D brain with a text alternative.
- Offer a collapsible subject, level and topic browser. Selecting a topic with taught ideas opens a dedicated revision page. For topics without ideas, show “No teaching ideas yet.”
- Update revision notes locally when taught ideas change. Preserve unaffected points and remove stale references. Opening notes makes no model request. An optional endpoint can generate a polished summary and diagram from the taught ideas.
- Provide a back control on the revision page and make the top logo return to the home page. Preserve the existing colour palette, keyboard access and responsive layout.
- Use the selected topic notebook in subsequent knowledge checks. Retrieve related graph context to inform teaching conversations.
- Start the countdown when teaching begins. At zero, stop accepting teaching input and offer the knowledge check.
- Enforce the deadline on the server, including after refreshes.
- Closing a lesson ends its active session and leaves a read-only visual history of messages, drawings, notebook changes and results.
- Starting a lesson closes any previous active lesson for the same browser profile while preserving its bot and memory.
- Let learners rename their bot without changing its identity or topic memory. Show the current name on its leaderboard entry.
- Offer a full memory reset for the bot. Clear all topic notebooks and graph links, retire active lessons and remove the bot's leaderboard entry. Preserve its identity, name and read-only lesson history.
- Reinforce graph links when ideas share repeated teaching evidence. Store the evidence and use the resulting link weights when retrieving related context.

## Experience requirements

- Preserve keyboard access, readable labels, responsive layouts and reduced-motion preferences.
- Animate interactive controls, transitions, brain activity and AI waiting states while respecting reduced-motion preferences.
- Clearly label public leaderboard information before a learner starts.
- The browser stores the learner profile identifier locally. Cross-device sign-in is outside the current scope.
