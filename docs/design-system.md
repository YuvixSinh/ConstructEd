# TeachBack website design system

Design for one responsive website across desktop, tablet and mobile browsers. Components reflow with the viewport and text zoom. All navigation, controls and states work with standard browser keyboard, pointer and touch interactions.

## Art direction

TeachBack should feel like a calm digital field notebook for science. Use warm paper surfaces, deep evergreen accents, fine diagram lines and generous whitespace. Keep the teaching conversation visually primary. Botanical forms communicate progress through evidence, with restrained movement and no cartoon punishment.

Avoid a dashboard wall of equal-weight cards. Use one primary action per screen, consistent alignment and clear reading order. Illustrations are original simple SVG diagrams. Decorative artwork is hidden from assistive technology.

## Color tokens

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `canvas` | `#F5F7F2` | `#111E22` | Page background |
| `surface` | `#FFFFFF` | `#1C3035` | Cards and panels |
| `surface-muted` | `#E9EFE8` | `#263C40` | Quiet fills and inactive tabs |
| `ink` | `#172B36` | `#F1F5EF` | Primary text |
| `ink-muted` | `#455963` | `#B8C9C8` | Supporting text |
| `brand` | `#176B52` | `#8EE0B9` | Primary actions and active links |
| `on-brand` | `#FFFFFF` | `#102B22` | Text on brand fills |
| `growth` | `#D5F2E3` | `#244B3E` | Demonstrated background |
| `revisit` | `#803D5D` | `#F3ABC9` | Revisit text and marker |
| `developing` | `#87551F` | `#F2C585` | Developing text and marker |
| `link` | `#245B83` | `#9DCEF5` | Source links and focus accent |
| `border` | `#C3D0C9` | `#486165` | Decorative separators |

Use semantic tokens in components. Do not use a border token alone to identify a control. Check text and control contrast in both themes before release. Pair every status with a label or icon. Use a two-pixel focus ring with an offset and verify it on every surface.

Target at least 4.5:1 for normal text and 3:1 for large text and meaningful non-text indicators. Verify the actual foreground and background pair in each state. The specified ink, muted ink, brand and status colors on the main surface exceed 4.5:1 in both themes. Recheck tinted fills, focus rings, disabled controls and artwork labels when implemented.

## Typography and spacing

Use the system sans-serif stack for interface text and a system serif for large editorial headings only. Keep body text at 16 px with 1.5 line height. Use 14 px for secondary labels, 20 px for section headings, 28 px for page titles and 40 px for the landing hero on wide screens. Scale down the hero on narrow screens. Keep graph labels at least 14 px and offer a readable list view.

Use a 4 px spacing scale with common values of 8, 12, 16, 24, 32 and 48 px. Cards use 16 px corners, controls 10 px and chips fully rounded corners. Use a subtle shadow only for overlays. Keep prose to roughly 65 characters per line. Buttons and touch targets should be at least 44 by 44 px where practical.

## Layout

| Width | Layout |
| --- | --- |
| Below 640 px | Single column, compact header, labelled workspace tabs and a composer that stays clear of browser overlays |
| 640–1023 px | Single main column with labelled workspace tabs and expanded spacing |
| 1024 px and above | Conversation and record side by side with a static divider |

Limit the page shell to 1440 px. On the workspace use approximately 55% for conversation and 45% for the record. Allow independent panel scrolling on desktop while keeping page navigation and the composer reachable. Avoid horizontal scrolling at 320 px and 200% zoom. On tablets prefer stacked panels when labels become cramped.

Use CSS media queries and flexible grid or flex layouts. Express text sizes in rem units so browser font settings and zoom work. Use the viewport width to choose the layout, including after resizing or zooming. The workspace preserves its draft and selected record view across reflow.

## Website navigation

- Use a semantic header with a wordmark link to Home, My sessions and Settings. Show the active page with an underline and `aria-current`.
- On narrow screens, collapse secondary navigation into a labelled Menu button. The menu exposes expanded state, closes on Escape and returns focus to the button. Links remain ordinary navigable links.
- Show breadcrumbs or a clear Back to workspace link on reports and checks. Browser Back and Forward remain functional.
- Use visible focus styles for keyboard navigation and distinct hover, active and disabled states. Do not require hover to reveal important information.
- Keep browser scrolling predictable. A source-turn link scrolls the conversation to the identified turn. In-place updates never reset the page scroll or steal focus.
- Use a single page heading and a main landmark on each route. Dialogs label their heading and restore focus to the opening control.

## Components

| Component | Appearance and states |
| --- | --- |
| Website header | Wordmark, Home, My sessions and Settings links. Current page uses a label and underline. Leaderboard is available only after its release gate. |
| Primary button | Brand fill, clear action verb, visible focus, pending label. Prevent repeated activation while pending. |
| Secondary button | Surface fill and visible outline. Use for hints, mode changes and evidence navigation. |
| Conversation bubble | Distinct speaker label and alignment. AI replies use a quiet tinted surface. Learner text stays selectable. |
| Composer | Labelled text area, character guidance, send action and adjacent mode controls. Show draft and error status below the field. |
| Status chip | Icon plus Unexplored, Developing, Demonstrated or Revisit. Never convey state through color alone. |
| Evidence drawer | Heading, status, exact quoted excerpt, source-turn link, revision history and Teach next action. |
| Progress strip | Phase labels and completed steps with text equivalents. Avoid mastery percentages. |
| Toast | Short nonblocking status with optional See evidence action. Do not steal focus or disappear while focused. |
| Dialog | Clear title, consequence and action labels. Restore focus to the opener when closed. |
| Empty state | Small diagram, one sentence explaining the state and one useful next action. |

## Visual language

### Brain

Use a stylized outline with readable concept nodes and labelled directional links. Start with muted outlines. Demonstrated nodes use a solid marker and a check label. Demonstrated relationships receive a line with an arrow and a relationship label. Developing links use dashes. Revisit uses a question-mark marker. Tapping a node or link opens evidence. Provide a list equivalent and a reset-view button if pan or zoom is added.

### Tree

Use roots for prerequisites, a trunk for the topic, branches for mechanisms, leaves for demonstrated claims and flowers for transfer or synthesis. Buds indicate unexplored ideas. A signpost marks a revisit. Keep previously earned history in the timeline when current evidence changes. Use labels and a legend to explain the mapping.

### Map and timeline

The map uses labelled nodes and directed edges with a list alternative grouped by relationship. The timeline groups events by turn and displays time, event and source link. Replay advances through confirmed revisions and offers pause, previous, next and exit. Replay never alters the current record.

### Observatory

Use compact question cards with supported paths and a clear result label. Show the frozen revision and rubric version in details. Display unsupported paths as opportunities to teach next. The score breakdown uses labelled bars and exact values, with no celebratory animation tied to rank.

## Motion and sound

Use 120–180 ms transitions for hover and focus feedback and up to 220 ms for a newly demonstrated node. Animate only confirmed changes. Reduced motion replaces movement with a static highlight. Sound is off until requested. Speech playback has pause, replay and mute controls, and never blocks typing.

## Copy guidelines

Use short sentences, concrete verbs and supportive language. Say “Ready to revisit” and show the relevant words. Use “Saved” only after confirmation. Label demo data explicitly. Explain that the Brain records this session and does not train a permanent AI model.

## Design acceptance

Review light and dark screens at 320, 768 and 1280 px. Check keyboard order, focus visibility, contrast, text resizing and reduced motion. Review empty, pending, success and failure states for every interactive component. Capture reference screenshots for the workspace, evidence drawer, report and publication preview once built.

## Implementation guidance

Define the tokens as CSS custom properties on the application root. Components use semantic names for fills, text, borders and focus. Apply the theme at the root and use the device preference until the learner chooses an override. High contrast mode strengthens outlines and labels while retaining the theme choice.

Use browser media preferences for color scheme and reduced motion when no learner override exists. Support forced-colors mode with visible system-color borders and focus indicators. Persist explicit preferences in browser storage and provide a reset to browser defaults.

Use a consistent line icon family with a 20 px visual size inside a 44 px control. Give icon-only buttons an accessible name and visible tooltip. Use a check for Demonstrated, dashed outline for Developing, question mark for Revisit and hollow circle for Unexplored. Place the legend near the diagram controls.

Use a 1.5 px diagram stroke at normal scale. Separate overlapping labels through layout or show the list view. Keep original SVG art decorative unless the element is an interactive control. Diagram controls have accessible names and equivalent list actions.

## Component variants

| Element | Variants | Rules |
| --- | --- | --- |
| Button | Primary, secondary, quiet, destructive | One primary action per region. Destructive actions use a clear label and confirmation. |
| Input | Default, focused, invalid, disabled, pending | Keep the label visible. Put errors beside the field and preserve entered text. |
| Tab | Active, inactive, focused | Use an underline and text weight for the active tab. Focus remains independently visible. |
| Evidence chip | Unexplored, Developing, Demonstrated, Revisit | Include both a marker and text. Keep chip labels short. |
| Notice | Saved, informational, retryable error | State what happened and offer one relevant next action. |
| Overlay | Evidence drawer, confirmation dialog, mobile sheet | Label the heading, support Escape where appropriate and return focus to the opener. |
| Diagram | Empty, developing, demonstrated, revisit, historical | Use the same geometry across revisions where practical. Label historical previews. |

## Layout composition

- Home uses a generous hero with a single primary action, a small activity diagram and a three-step explanation beneath it.
- Topic selection uses one prominent topic card and a mode selector. Keep the time and privacy note close to Start.
- The workspace header stays compact. Conversation occupies the larger column. The record panel has a clear tab strip, legend and evidence affordance.
- The report leads with one strength and one next step. Place detailed evidence and dimension bars below the summary.
- The Observatory uses question cards and a compact path legend. Show score details in a labelled breakdown.
- The leaderboard uses a readable table with a small filter bar. On narrow screens, show each entry as a labelled row with rank, alias and score.

## Motion details

Animate an evidence marker only after the confirmed revision arrives. Use a brief highlight and settle into the final state. Never animate a graph continuously. Replay has explicit play, pause and step controls. Reduced motion displays the same state changes without movement.

Do not play sound automatically. The learner can request a reply to be read aloud and stop playback immediately. Visual indicators show when speech capture or playback is active.

## Review checklist

- Confirm all text and interactive indicators meet the chosen contrast targets in both themes.
- Verify focus order, focus visibility and touch target spacing at all breakpoints.
- Inspect long learner excerpts, long aliases and large text for clipping.
- Compare screenshots of empty, partial, revisit and complete workspace states.
- Verify the reduced-motion and high-contrast variants convey every state in text.
- Resize an open workspace across breakpoints and use browser zoom. Confirm the composer, navigation and evidence controls remain reachable.
- Check keyboard, mouse and touch interactions, browser Back and Forward, direct links and refresh at each layout width.
