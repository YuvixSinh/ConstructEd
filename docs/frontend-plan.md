# Website frontend plan

## Implemented v1

TeachBack is one responsive Next.js website. The current release is a local Photosynthesis learning loop with a guided demo and optional live dialogue. The browser owns input drafts, display preferences and references to sessions. The server owns confirmed turns, evidence, reports and practice checks. See [architecture](architecture.md) for contracts and [specification](spec.md) for behavior.

## Routes

| Route | Implemented behavior |
| --- | --- |
| `/` | Hero explains Teach, Watch and Check. Start teaching opens topic setup. Resume session links to the most recently referenced session in this browser when one exists. |
| `/topics` | One Photosynthesis topic card, Text/Voice/Hybrid selection and a session environment selector. The website checks live availability before starting. Guided demo is available without a provider. |
| `/sessions` | Lists browser-local session references with phase and last saved time after loading each server session. Resume opens the workspace. Delete asks for confirmation. An unavailable reference can be removed locally. |
| `/learn/[sessionId]` | Teaching workspace with conversation, composer, Brain, Tree, Map and timeline. Pause returns to My sessions. End session opens the private report. |
| `/session/[sessionId]/summary` | Generates a report for the current revision, with strengths, revisit excerpts, transfer status and a suggested next goal. Links return to source turns or reopen teaching. Run practice check creates a saved result. |
| `/assessment/[assessmentId]` | Shows the private Bot Knowledge Check score, dimension bars and supported or not-yet-taught paths. Links return to the report and workspace. |
| `/settings/accessibility` | Local color theme, motion, larger text, contrast and read-aloud preferences. Reset restores defaults. |

There is no public leaderboard, publication flow, account screen or second topic in v1. The website does not advertise these as available.

## Entry and setup

- The header links to Home, My sessions and Settings. At narrow widths, a Menu button expands the navigation links. The skip link leads to the main content.
- Start teaching opens the topic page without creating a session. Text is selected initially. Voice and Hybrid retain a text input and explain that microphone permission is requested when recording starts.
- The environment selector defaults to Live AI when the server reports it available, otherwise Guided demo. Live mode explains that submitted explanation text is sent to OpenAI. If availability cannot be checked, the page permits the guided demo and explains the unavailable status.
- Start session creates a session once and navigates after success. A failure is displayed on the setup page. A live failure never silently changes the environment to demo.

## Teaching workspace

- The workspace identifies the session environment as Guided demo or Live AI. The conversation displays speaker labels and confirmed turns. A separate composer contains the draft, Text/Voice/Hybrid controls, Hint, Skip question and Send explanation.
- Enter adds a line break. Ctrl+Enter or Command+Enter sends a nonempty draft. The field accepts up to 2,000 characters. Pending submission makes the field read-only. A failed request keeps the draft and offers retry; stale revisions offer a refresh.
- Drafts are saved in browser storage as they change. A confirmed explanation clears the draft. If browser storage is unavailable, the current page still works but local resume and draft recovery are not guaranteed.
- Hint and Skip question request a new partner prompt without adding an explanation. Switching input modes does not clear the draft. Choosing Teach next in evidence details selects a goal for the next explanation.
- A session can end before completion. The report describes the evidence available at that revision. Continue through Back to workspace or use Reteach this idea to open the workspace with a selected goal.

## Learning record

- Brain shows an original SVG outline with concept nodes and relationship lines. A list of labelled concept buttons provides the interactive alternative to the decorative diagram.
- Tree shows an original tree illustration and groups concept buttons by topic category. The illustration is decorative in v1.
- Map lists labelled directed relationships with their evidence states. The Timeline lists confirmed visual events by revision.
- Selecting a concept or relationship opens an evidence overlay. Demonstrated, Developing and Revisit states show the current excerpt and a source-turn link. Unexplored items explain that no evidence exists. Close evidence and Escape close the overlay.
- All views use the same server-confirmed evidence. Selecting a timeline item opens the current evidence for that element. The timeline does not yet replay historical snapshots.
- The record view is reflected in the workspace `view` query parameter. Changing views replaces the current URL. Evidence overlays are local UI state and do not have shareable URLs.

## Browser speech

- Voice and Hybrid offer Start recording and Stop recording when the browser exposes speech recognition. The browser requests microphone permission after the learner starts recording.
- Interim recognition is displayed separately. Final recognized text is appended to the editable explanation field. Nothing is submitted until the learner chooses Send.
- Unsupported recognition or denied permission displays a text fallback. Browser speech support varies by browser, operating system and permission settings. Recognition may use the browser vendor’s service. The website does not store raw audio.
- Partner messages have a Read aloud action where browser speech synthesis is available. The read-aloud preference can also speak new replies automatically. Speech never replaces visible text. Dedicated pause, voice selection and speed controls are future work.

## Reports and private checks

- Reports show the latest requested revision, evidence excerpts, transfer status and one suggested next goal. A source link opens the associated turn in the workspace.
- A practice check uses the frozen revision and stores its result separately. The result view shows numerical dimensions and a list of supported and unsupported paths. It does not ask the live model to answer.
- If a report or check cannot load, the page shows an error and retry. If the report became stale before a check starts, refresh the report and try again.

## Responsive behavior

| Viewport | Layout |
| --- | --- |
| Below 640 px | Compact header with Menu, stacked hero and cards, and workspace section buttons for Conversation, Learning record and Progress. |
| 640–1023 px | Full header, single-column workspace with the same section buttons, and wider cards. |
| 1024 px and above | Conversation and learning record appear side by side. The workspace uses an approximately 55/45 split. |

Changing viewport width preserves the draft and selected record view. The page shell is capped at 1440 px. Test at 320, 768 and 1280 px, and with browser zoom. Long text should remain readable without horizontal page scrolling.

## Browser and accessibility limitations

- Guest session references and drafts depend on browser storage. Clearing site data removes those references. Server sessions are stored in local SQLite for the local release. A different browser does not automatically list them.
- The site provides visible focus indicators, labelled controls, text states and keyboard-operable buttons. The record diagrams have equivalent button lists. Speech is optional.
- Color scheme and reduced-motion browser preferences are supported. Explicit settings are saved locally. Higher contrast strengthens border tokens and larger text increases the root font size.
- The evidence overlay supports Escape, cycles keyboard focus between its controls and returns focus to its initiating button when closed. Browser-history-driven evidence dialogs remain future work. Manual assistive-technology review is still required for a wider release.
- Source-turn anchors scroll after the workspace loads. Browser Back and Forward work for normal page navigation. Cross-device continuity and shared deployment are deferred.

## Component ownership

| Area | Main files |
| --- | --- |
| Header and preferences | `SiteHeader.tsx`, `Preferences.tsx` |
| Session setup and list | `TopicPicker.tsx`, `SessionsList.tsx`, `ConfirmDialog.tsx` |
| Conversation and speech | `Workspace.tsx`, `Composer.tsx`, `useSpeech.ts` |
| Evidence views | `RecordPanel.tsx`, `RecordDiagrams.tsx`, `TopicLabels.ts` |
| Reflection and check | `ReportView.tsx`, `AssessmentView.tsx` |
| Browser integration | `client.ts`, `useRemote.ts` |
| Presentation | `src/app/globals.css`, `Icon.tsx`, `BotanicalArt.tsx` |

Component files live under `src/components/` unless the path says otherwise. The [design system](design-system.md) owns visual tokens and layout rules.

## Deferred design

Ranked publication, leaderboard filters, alias editing, correction requests, shared account history, full historical replay, interactive diagram pan/zoom, richer speech playback controls and additional topics remain planned. Follow the [work board](tasks.md) before enabling them. The [feature catalog](feature-catalog.md) provides acceptance examples.

## Verification

Use `npm test` for component tests and `npm run test:e2e` for browser flows. Current component coverage includes draft submission, evidence selection, preferences persistence/reset and unsupported speech. Browser checks should cover setup, teaching, source navigation, resume, report and private check. Record manual keyboard, zoom and screen-reader results in the work board.
