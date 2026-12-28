# TeachBack website design system

## Implemented visual direction

The website uses a calm science-notebook style. Warm light surfaces, evergreen actions, restrained diagram art and clear type keep the conversation primary. The home hero uses a deep green gradient, pale leaf illustration and a serif headline. Other screens use system sans-serif text, compact uppercase section labels and rounded panels.

The implementation lives in `src/app/globals.css` and the SVG components in `src/components`. The CSS tokens below describe the current values. Use semantic variables in new styles so both themes remain consistent.

## Color tokens

| CSS token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--canvas` | #F5F7F2 | #111E22 | Page background |
| `--surface` | #FFFFFF | #1C3035 | Panels and header |
| `--muted-surface` | #E9EFE8 | #263C40 | Quiet fills and inactive controls |
| `--ink` | #172B36 | #F1F5EF | Primary text |
| `--muted` | #455963 | #B8C9C8 | Supporting text |
| `--brand` | #176B52 | #8EE0B9 | Actions and highlighted diagrams |
| `--on-brand` | #FFFFFF | #102B22 | Text on brand fills |
| `--growth` | #D5F2E3 | #244B3E | Demonstrated state and selected surfaces |
| `--revisit` | #803D5D | #F3ABC9 | Revisit markers and error text |
| `--developing` | #87551F | #F2C585 | Developing markers |
| `--link` | #245B83 | #9DCEF5 | Links and focus outlines |
| `--border` | #C3D0C9 | #486165 | Panel separators |
| `--strong-border` | #82968C | #749094 | Control outlines |

The default theme follows the browser color scheme. A saved Light or Dark choice overrides it. Higher contrast strengthens the border tokens. Forced-colors styles keep button borders and state markers visible. Text labels accompany evidence colors.

Check actual foreground/background combinations when adding controls. Target 4.5:1 for normal text and 3:1 for large text and meaningful non-text indicators. These targets guide review; they do not establish a full accessibility certification.

## Typography and spacing

- Interface text uses the system sans-serif stack with a 1.55 body line height. The hero uses Georgia or a system serif fallback.
- Headings scale with the viewport. The main heading uses a responsive size, with a larger serif hero headline. Section headings and labels establish the reading order.
- Panels use 1 rem rounded corners, light borders and generous internal spacing. Compact controls have smaller corners. Status chips are fully rounded.
- The page shell is at most 1440 px wide. Most narrow content pages are at most 56 rem wide. Use the existing spacing patterns for cards, controls and status messages.
- Larger text increases the root font size. Browser zoom remains available. Review clipping and wrapping at high zoom when adding content.

## Responsive composition

| Viewport | Current behavior |
| --- | --- |
| Below 640 px | Compact menu header, stacked home hero and cards, single-column reports and mode cards. Workspace uses section buttons. |
| 640–1023 px | Full header and wider cards. Workspace still uses Conversation, Learning record and Progress section buttons. |
| 1024 px and above | Conversation and record appear side by side in an approximately 55/45 grid. |

The conversation has a scrollable message list and a separate composer. Changing workspace sections preserves the draft. The evidence overlay is a centred dialog on wide screens and aligns toward the bottom on narrow screens. Test at 320, 768 and 1280 px as well as browser zoom.

## Component appearance

| Component | Current treatment |
| --- | --- |
| Website header | Sticky wordmark and navigation with a skip link. The compact Menu button reveals links on narrow screens. |
| Primary action | Brand fill, clear action text and an optional arrow. Disabled actions communicate their pending or unavailable state. |
| Secondary action | Surface fill and stronger outline. Quiet actions use brand text. |
| Topic card | Leaf icon, biology label, description and estimated duration. Mode cards indicate the selected choice. |
| Conversation | Labelled AI and learner bubbles use different alignments and muted or growth fills. Partner messages include Read aloud. |
| Composer | Labelled text area, mode buttons, hint and skip actions, send button and shortcut hint. Speech status appears beside the input. |
| Record controls | Brain, Tree, Map and Timeline buttons show the current selection. Each concept or relationship button includes its state in text. |
| Evidence overlay | Heading, state label, exact excerpt when available, source-turn link and Teach next action. Unexplored items explain the absence of evidence. |
| Report | Suggested next step, strength and revisit sections, transfer status and a private check action. |
| Check | Large score, labelled dimension bars and a list of supported or not-yet-taught paths. |
| Settings | Labelled controls for theme, motion, larger text, higher contrast and read-aloud. Reset restores defaults. |
| Confirmation | A browser dialog confirms deletion and reports errors before removing the session. |

## Illustrations and evidence

The home botanical artwork is original SVG. It is decorative and does not carry essential instructions. The Brain outline and Tree illustration are also decorative. Brain nodes and edges reflect the current evidence state. The interactive concept buttons below the diagram provide the accessible route to details.

The Tree groups concepts by category. The Map lists directed relationships as readable buttons. The Timeline lists confirmed events by revision. A timeline item opens the current evidence for the element, so the list is not a historical replay. Never infer a demonstrated state from the illustration alone.

## Motion, sound and accessibility

- Use visible keyboard focus, labelled controls and text states. The CSS respects reduced-motion preferences and the explicit reduced-motion setting.
- Speech capture starts only after a user action. Interim recognition is separate from the editable final text. The text remains visible when speech synthesis is used.
- Browser speech support and permissions vary. The website offers typing when recognition is unavailable or denied. Recognition may use the browser vendor’s service.
- The Read aloud button invokes browser speech synthesis when available. The saved preference can speak new replies automatically. Dedicated pause, voice and speed controls are not implemented.
- The evidence overlay supports Escape, cycles Tab focus through its controls and returns focus to its opener. URL-addressable evidence dialogs remain future work.
- Screen-reader and keyboard review, contrast checks and zoom checks remain important on real browsers. Component tests cover preference persistence and reset, unsupported speech, composer behavior and evidence selection.

## Deferred design

Ranked publication, leaderboard tables and filters, alias editing, classroom views, additional topics, historical replay and interactive graph pan/zoom are planned capabilities. Their visual designs remain subject to the release gates in [the work board](tasks.md). Do not show controls for unavailable features in v1.

## Review checklist

- Compare the home, workspace, evidence overlay, report and check at the three viewport widths.
- Check focus visibility and reading order in both themes and with larger text.
- Check long excerpts, status text, contrast and forced-colors rendering.
- Test microphone denial and missing browser speech support. Confirm that typing remains usable.
- Check browser Back/Forward and source-turn links after navigating from a report.
- Record manual accessibility findings in [the work board](tasks.md).
