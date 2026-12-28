# Website frontend implementation plan

TeachBack is a responsive website built with Next.js. All learner flows run in a browser at shareable page URLs. The mobile layout is the same website at a narrower viewport. Use semantic HTML and browser navigation throughout.

## Navigation and screens

| Route | Primary experience | Acceptance |
| --- | --- | --- |
| `/` | Explain teach, watch and check. Start or resume a guest session. | Resume shows topic and last saved time. |
| `/topics` | Show the available Photosynthesis pack and mode choices. | Unavailable topics cannot be started. |
| `/sessions` | List resumable guest sessions in this browser. | Resume, pause and delete have clear outcomes. |
| `/learn/[sessionId]` | Conversation, input and learning record. | A draft survives mode changes and failed sends. |
| `/session/[sessionId]/summary` | Strengths, revisits, transfer and next step. | Evidence opens its source turn and reteaching resumes the session. |
| `/assessment/[assessmentId]` | Observatory with supported paths and outcome breakdown. | Each outcome explains which taught links were available. |
| `/leaderboard` | Topic, level and season filters, publication preview and withdrawal. | Private and demo results are never listed. |
| `/settings/accessibility` | Motion, text size, contrast and speech preferences. | Preferences persist locally and can be reset. |

## Browser navigation and URL behavior

- Use normal links for page navigation and buttons for actions. The wordmark links to `/`. The header links to My sessions and Settings. Show Leaderboard only when the publication feature is available.
- The browser Back and Forward buttons restore the prior page, its selected view and relevant scroll position. Links open in a new tab using standard browser controls. Direct URLs and refreshes load the same page from its route parameters.
- Link source evidence to `/learn/[sessionId]#turn-[turnId]`. After the conversation loads, scroll to the named turn and highlight it briefly. If the turn is unavailable, explain the missing reference and keep the workspace usable.
- Use `view=brain|tree|map|timeline` for the workspace record view. The default is Brain. Replace the current URL when switching views to avoid filling browser history with tab changes. Preserve other valid parameters.
- Use `topic`, `level`, `season` and `version` query parameters for leaderboard filters. Apply valid defaults when parameters are missing or unknown. Record deliberate filter changes in browser history so Back restores the previous selection.
- The evidence drawer may be opened with `evidence=[id]` on the workspace URL. Opening it from a control adds a marked history entry. Back closes it. Close returns to that marked entry's predecessor only when it belongs to the same workspace, or removes the parameter with a replacement when the page was loaded directly.
- Session creation, sending, deletion and publication happen after explicit actions. Page loads, link previews and browser prefetch must not perform those actions.
- Keep learner explanations and drafts out of URLs. Use opaque identifiers in links. A missing or expired session shows a recovery page with links to My sessions and Start teaching.
- Before leaving a page with an unsaved draft, preserve it locally when possible. If local storage fails, warn before leaving. If a submission is pending, keep the draft until the confirmed response is available.
- Use page titles and a single main heading per route. On client navigation, move focus to the main heading or content region. Do not move focus when an in-place visual update arrives.

## Workspace layout

At viewport widths of 1024 px and above, keep the conversation and record side by side. The record has Brain, Tree and Map tabs plus a timeline. Below 1024 px, use Conversation, Learning record and Progress tabs. Keep the composer reachable and retain its draft across tabs. Use a text list for every visual graph.

The composer includes send, hint and mode controls. Voice mode shows interim text, then an editable final transcript with an explicit send action. Provide playback pause, mute and replay. Explain permission requests before opening the microphone. On denial or unsupported speech, offer typing immediately.

The evidence panel shows the current state, exact learner excerpt, source turn, revision history and a suggested next question. Unexplored items show a goal without evidence. A learner can select Teach next. Close the panel with Escape and restore focus to the triggering control.

## State and interactions

Separate draft text and pending submission from confirmed session state. A workspace reducer consumes validated visual events from the server. It updates all views together and ignores duplicate event IDs. Keep the active tab and selected evidence in UI state. Use a client turn ID for retries and preserve the draft until confirmation.

Show explicit empty, loading, saved, offline, error and stale-session states. Retry does not duplicate a turn. On a stale revision, offer refresh while retaining the draft. If live dialogue is unavailable, offer retry or a clearly labelled demo session. Never silently switch the learner’s existing session into a demo.

## Accessibility and design checks

- Use semantic landmarks, labelled controls, visible focus and keyboard-operable tabs.
- Announce concise status updates without moving focus or reading the entire graph.
- Pair color with labels or icons. Support reduced motion, contrast and 200% zoom.
- Keep captions and text alternatives available for every spoken or graphical interaction.
- Check a narrow mobile viewport, keyboard-only navigation, screen-reader labels and microphone denial.

## Build order

1. Build the shell and topic picker against typed fixtures.
2. Add the composer, evidence panel, shared visual reducer and list alternatives.
3. Connect session creation, turn submission, restore and failure recovery.
4. Add transfer, report, reteaching and check screens.
5. Add speech controls and preference persistence.
6. Add publication and withdrawal only when the ranked backend is ready.

Component tests cover draft retention, evidence focus, mode switching and status messages. Browser tests cover the full loop, refresh, mobile tabs and withdrawal. Record manual accessibility checks in the work board.

## Screen specifications

### Home

- Show the wordmark, a short explanation of the activity and one primary Start teaching action. Place a simple original leaf-and-node illustration alongside the introduction on wide screens.
- Present the three steps Teach, Watch and Check with short descriptions. The illustration is decorative and has no controls.
- When a resumable guest session exists, put Resume session beside the primary action with the topic and last confirmed save time. If the reference has expired, explain this and offer a new session.
- Include a compact explanation of private guest storage, optional speech and the session-only Brain. Offer settings from the header.
- When session discovery is pending, reserve the resume area. On failure, keep Start teaching available and offer a retry.

### Topic and mode selection

- Show one available Photosynthesis card with subject, approximate session length and a short learning goal. Additional topics appear only as labelled future content when there is a reason to show them.
- Selecting the card reveals Text, Voice and Hybrid as labelled choices. Text is the default. Describe each choice in one sentence and show the microphone permission explanation before requesting access.
- Start creates the session once and opens the workspace after confirmation. If creation fails, preserve the choice and offer retry. Unsupported speech disables only the unavailable option with an explanation and a text alternative.
- Return to Home without creating a session if the learner goes back.

### My sessions

- Use a session list for the browser's resumable guest references, with topic, phase and last confirmed save time. Show an empty state linking to topic selection.
- Resume opens the latest confirmed revision. If a session is missing, show a clear message and offer to remove the stale reference.
- Each item offers Delete through a confirmation dialog explaining that associated public entries are withdrawn. Cancel returns focus to the initiating control. Keep the item visible until deletion is confirmed and offer retry on failure.
- Pause returns to My sessions after the last confirmed turn is saved. If a send is pending, offer to wait or return to the workspace. Preserve an unsent draft locally with a clear saved-draft label. Resume restores it for review before sending.
- The first release needs no account or cross-device history. Explain that a different browser may not list these guest sessions.

### Teaching workspace

- Header order is topic and phase, saved status, then End session. The conversation begins with a beginner prompt. Display speaker, message text and turn order. Keep message text selectable.
- The composer has an accessible label, multiline input, Send, Hint and mode controls. Enter inserts a line break. Ctrl+Enter or Command+Enter submits the draft. Show the shortcut beside Send.
- Hint reveals the next permitted hint in the conversation context. Skip question asks the server for another question without marking the skipped concept demonstrated. The learner may write that they are unsure.
- Sending captures the submitted draft and client turn ID. Show a pending indicator and retain the text. On confirmed response, append the turn, clear only the submitted draft and apply the matching visual events. On failure, keep the text and offer Retry or Edit.
- If the learner has scrolled up, show New reply below instead of forcing the viewport to the bottom. On initial load, position at the latest turn. Respect reduced motion.
- Pause returns to My sessions with confirmed progress saved. End session opens a choice to continue or view the private report. Incomplete sessions are allowed and the report names the remaining opportunities.
- At transfer, show one scenario card above the composer. At synthesis, show a short prompt for a connected explanation. Label these phases and retain the earlier conversation.

### Evidence and visual record

- The record opens on Brain by default. Brain, Tree and Map share selected concept and revision. A change in any view updates the others only after a confirmed event.
- A node or edge is a keyboard-operable control with a name containing the concept or relationship and its state. Use a parallel list as the default when the diagram becomes too dense or the learner selects List view.
- Selecting a control opens an evidence drawer with state, plain-language interpretation, verbatim excerpt and source turn. When there is no evidence, show the learning goal and no quote.
- Show superseded evidence under History with the turn order and current interpretation. Teach next adds the selected item to the queue and announces the selection. If a prerequisite comes first, explain that in the next prompt.
- Timeline groups events by confirmed turn. Selecting an event previews its revision with an explicit Return to current action. Replay supports play, pause, step and reset. Disable autoplay under reduced motion.
- The preview has a clear historical label. Keep the live composer state separate from the preview and restore current visuals when leaving replay.

### Private report

- Start with What you taught clearly, Ideas to revisit and Transfer. Each statement links to its supporting turn or explains that evidence is not yet available.
- Show one recommended teaching prompt and a Reteach this idea action. Open the existing session at the selected goal. Save the previous report against its revision.
- If incomplete, show the phase reached and offer Continue teaching. Make the practice check available with a clear explanation of missing evidence.
- Use a private label on the report and result. Provide a route back to the workspace and an explicit Delete session action.

### Knowledge Check and Observatory

- Start with an explanation that the check uses a frozen record of what the learner taught. Show the revision and practice or ranked mode in the details.
- Present each question with the bot response, supporting concept paths and the rubric outcome. An unsupported response states which link was missing. Expose the same information in text.
- Show labelled dimension scores and the overall result with the rubric version. Explain that the result describes this record. Offer View report and Reteach this idea.
- For a long check, show progress and permit leaving after the result is saved. If processing fails, retain the frozen revision and offer a retry. Do not show a partial score as final.

### Leaderboard and publication

- Show topic, level, season and scoring version as the board context. Filters update the list and preserve their selection in the page URL. An empty board explains how an eligible result can be published.
- The list shows shared ranks for ties, alias and score. The viewer can see a personal best when one exists. Never render private excerpts.
- Publication starts from an eligible result. Preview all public fields and let the learner edit the alias. Require an explicit Publish action and show confirmation after the service responds.
- Keep practice and demo results private. If eligibility changes, explain why publishing is unavailable. Withdraw removes the listing after confirmation and leaves the private result subject to retention.
- Include How scoring works and a correction request path. Hide public controls when the release gate is closed.

### Settings

- Provide text size, theme, reduced motion, high contrast and speech playback preferences. Start from device preferences where supported and allow an explicit override.
- Changes preview immediately. Persist preferences locally and provide Reset preferences. Speech remains off until requested.
- Explain session storage and link to session management. Make privacy actions available without requiring an account.

## UI state and event handling

| State | Visible behavior | Next action |
| --- | --- | --- |
| Initial loading | Stable screen skeleton and loading label | Render confirmed state or show retry |
| Ready | Latest confirmed record and editable draft | Send, hint, inspect or navigate |
| Sending | Pending label; prevent a second send | Confirm, retry or edit after failure |
| Stale revision | Notice that the session changed elsewhere | Refresh confirmed state while retaining draft |
| Offline or provider unavailable | Preserve record and draft; show a useful message | Retry or return to session list |
| Speech requesting | Explain permission request and show cancel | Record after permission or switch to text |
| Speech recording | Recording label and Stop action | Stop and review transcript |
| Transcript review | Editable final text with Send and Discard | Confirm text or return to typing |
| Report ready | Revision-specific summary and next step | Continue, reteach or check |
| Publication pending | Preview remains visible with progress | Confirm publication or preserve input for retry |
| Deleted or expired | Explain that the session is unavailable | Return to sessions or start again |

Keep selected tabs, drawer state, replay cursor and draft in UI state. Keep the latest confirmed revision and evidence in the shared workspace state. Ignore duplicate visual events. Apply an event only to the matching revision. On a revision gap, refresh the session before applying more updates.

Browser-local preferences include theme, motion, text size and speech settings. Keep a browser-local list of guest session references and unsent drafts. Clear a draft after confirmation or explicit deletion. Explain that clearing browser data can remove the local list. If another tab changes the same session, show the stale-revision notice and let the learner refresh without losing the draft.

## Speech interaction details

Use push-to-talk as the default. Explain browser support and ask for permission only after a user action. A visible Stop control works with keyboard and touch. Do not submit interim recognition. On stop, show the final editable transcript and explicit Send. If recognition ends early, keep available text for review. If permission is denied or speech is unsupported, focus the text composer on request and keep the session intact.

For spoken replies, offer Play, Pause, Replay and Mute. Display the identical text as a caption. Switching modes stops active capture and playback after preserving any available draft. Playback never blocks typing.

## Component boundaries

| Component | Inputs | Actions |
| --- | --- | --- |
| Session header | Topic, phase, save state | End session, open settings |
| Conversation list | Confirmed turns, pending turn | Navigate to source, show new reply |
| Composer | Draft, mode, pending status | Edit, send, hint, skip, switch mode |
| Learning panel | Confirmed evidence and selected view | Select item, change view, open timeline |
| Evidence drawer | Item state, source excerpt, history | Close, jump to turn, teach next |
| Timeline | Ordered events and preview cursor | Preview, step, return to current |
| Report | Frozen revision and outcomes | Inspect source, continue, reteach |
| Observatory | Frozen check and item outcomes | Inspect path, open report |
| Publication preview | Eligible result and alias draft | Edit alias, publish, cancel |

Components receive typed view data and emit user actions. Route-level containers own data loading and mutations. Visual components never infer evidence from the dialogue text. Use fixtures for loading, empty, error, partial and complete states.

## Responsive and accessibility acceptance

- Below 1024 px, use the workspace tabs and preserve the composer draft when switching. At 1024 px and above, show conversation and record side by side.
- A narrow evidence drawer becomes a labelled bottom sheet or full-screen dialog with a visible Close action. On wide screens it can be an anchored panel.
- Test 320, 768 and 1280 px plus 200% zoom. The composer and primary actions remain visible without horizontal page scrolling.
- Keyboard users can reach every diagram item through the list alternative. Tabs expose selected state and arrow-key navigation. Dialogs manage focus and restore it to the opener.
- Announce a short save or evidence update through a polite status region. Do not announce the complete graph or move focus after each update.
- Check contrast and labels in light, dark and high-contrast modes. With reduced motion, use static state changes. Captions and text remain available with sound disabled.

## Browser acceptance

| Scenario | Expected result |
| --- | --- |
| Open a workspace URL directly, then refresh | The same confirmed revision loads and any local draft is offered for review. |
| Open a source-turn link from a report | The workspace loads and the matching turn is visible. |
| Open evidence, press Back, then Forward | The drawer closes and reopens with focus handled predictably. |
| Change leaderboard filters, then press Back | The URL and displayed filters return to the earlier selection. |
| Resize the window across 1024 px while typing | The layout changes and the draft remains intact. |
| Use two tabs for one session | A stale revision prompts refresh while preserving the local draft. |
| Open a missing session URL | The page explains the problem and offers My sessions and Start teaching. |
| Disable speech support or deny browser microphone permission | The text composer remains available. |
| Navigate with keyboard only and 200% zoom | Header, tabs, controls and dialogs remain reachable. |

## Test scenarios

| Level | Scenario | Expected result |
| --- | --- | --- |
| Component | Send fails, then retry succeeds | Draft remains until confirmation and one turn appears |
| Component | Switch mode or workspace tab while drafting | Draft and confirmed record remain unchanged |
| Component | Open and close evidence with keyboard | Focus returns to the originating item |
| Component | Select unexplored item | Goal appears without a fabricated quote |
| Component | Replay a corrected claim | Historical state is labelled and current state returns on exit |
| Component | Deny microphone permission | Text remains available with an explanation |
| Browser | Teach a misconception and revise it | Source links, all views and timeline agree |
| Browser | Refresh during a session | Confirmed state resumes and saved time is shown |
| Browser | Finish early and reteach | Incomplete report remains available and a new revision opens |
| Browser | Publish, then withdraw an eligible result | Preview matches public fields and withdrawal removes the listing |
| Manual | Keyboard, screen reader, zoom and reduced motion | Every action and state remains understandable and operable |
