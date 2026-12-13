# Accessibility gate (WCAG 2.2 AA)

Every deliverable passes this list. Mark each item Pass / Fail / N/A and fix all Fails before calling the work done.

## Contents
1. Perceivable
2. Operable
3. Understandable
4. Robust
5. New in WCAG 2.2 (easy to miss)
6. Component patterns
7. Android (Compose) specifics
8. Testing procedure

## 1. Perceivable

- [ ] Every meaningful image has `alt`; decorative images `alt=""`; icon buttons have an accessible name (1.1.1).
- [ ] Video has captions; audio has transcripts (1.2.x).
- [ ] Structure is in markup: one `h1`, ordered headings, lists, tables with `th`/`scope`, landmarks (`header`, `nav`, `main`, `footer`) (1.3.1).
- [ ] Reading order in DOM matches visual order (1.3.2).
- [ ] Instructions don't rely on shape, color, or position alone (1.3.3, 1.4.1).
- [ ] Inputs collecting user data have correct `autocomplete` (1.3.5).
- [ ] Text contrast ≥4.5:1; large text (≥24 px, or ≥18.66 px bold) ≥3:1 (1.4.3).
- [ ] UI component boundaries, icons, focus indicators, chart elements ≥3:1 (1.4.11).
- [ ] Text resizes to 200% without loss; reflows at 320 CSS px width without horizontal scroll (1.4.4, 1.4.10).
- [ ] Text spacing overrides (line-height 1.5, paragraph 2×, letter 0.12em, word 0.16em) don't break layout (1.4.12).
- [ ] Hover/focus content (tooltips) is dismissible with Esc, hoverable, and persistent (1.4.13).

## 2. Operable

- [ ] Everything works with keyboard only; no keyboard traps (2.1.1, 2.1.2).
- [ ] Single-character shortcuts can be turned off or remapped (2.1.4).
- [ ] Time limits can be extended; auto-moving content can be paused (2.2.1, 2.2.2).
- [ ] Nothing flashes more than 3 times per second (2.3.1).
- [ ] "Skip to main content" link; descriptive `title` per page (2.4.1, 2.4.2).
- [ ] Focus order is logical; focus is always visible (2.4.3, 2.4.7).
- [ ] Link text makes sense in context (2.4.4); multiple ways to find pages (2.4.5); headings and labels are descriptive (2.4.6).
- [ ] Multi-point or path gestures have single-pointer alternatives (2.5.1); actions fire on up-event (2.5.2).
- [ ] Visible label text is contained in the accessible name (2.5.3).
- [ ] Motion-actuated features have UI alternatives (2.5.4).

## 3. Understandable

- [ ] `lang` attribute set on `html` and on passages in other languages (3.1.1, 3.1.2).
- [ ] Focus or input never triggers an unexpected context change (3.2.1, 3.2.2).
- [ ] Navigation and identification are consistent across pages (3.2.3, 3.2.4).
- [ ] Errors are identified in text, with suggestions; important submissions are reversible, checked, or confirmed (3.3.1, 3.3.3, 3.3.4).
- [ ] Every input has a visible label or instructions (3.3.2).

## 4. Robust

- [ ] Custom controls expose name, role, value, and state (4.1.2).
- [ ] Status messages are announced without moving focus (`role="status"` / `aria-live`) (4.1.3).

## 5. New in WCAG 2.2 (easy to miss)

- [ ] 2.4.11 Focus Not Obscured (AA): sticky headers, cookie banners, and chat widgets never fully cover the focused element. Fix with `scroll-padding-top` equal to the sticky header height.
- [ ] 2.5.7 Dragging Movements (AA): every drag (sliders, reorder, kanban, bottom sheets, maps) has a click/tap alternative.
- [ ] 2.5.8 Target Size Minimum (AA): targets ≥24×24 CSS px, or spaced so a 24 px circle around each doesn't overlap another.
- [ ] 3.2.6 Consistent Help (A): help link/chat/contact appears in the same relative place on every page.
- [ ] 3.3.7 Redundant Entry (A): information already given in the same process is auto-filled or selectable ("Billing same as shipping").
- [ ] 3.3.8 Accessible Authentication Minimum (AA): no memory/transcription/puzzle test without an alternative. Allow paste and password managers, support passkeys or magic links; avoid CAPTCHAs that require recognition without an alternative.
- Note: 4.1.1 Parsing is obsolete in 2.2.

## 6. Component patterns

Prefer native elements. When building custom widgets, follow the WAI-ARIA Authoring Practices Guide pattern exactly:

| Widget | Key requirements |
|---|---|
| Button | `<button>`; Enter and Space activate; `aria-pressed` for toggles |
| Dialog | `<dialog>` + `showModal()`; labelled by title; focus trap; Esc closes; focus returns |
| Menu / dropdown | Button with `aria-expanded`, `aria-controls`; arrow keys move; Esc closes |
| Tabs | `role="tablist"/"tab"/"tabpanel"`, `aria-selected`, arrow keys between tabs |
| Combobox / autocomplete | `role="combobox"`, `aria-expanded`, `aria-activedescendant`, listbox options |
| Accordion | Heading wrapping a button with `aria-expanded` |
| Toast | `role="status"`; never the only place an error appears |
| Form error | `aria-invalid="true"`, `aria-describedby` → error text id |
| Data table | `<table>`, `<caption>`, `th scope`, `aria-sort` on sortable headers |
| Carousel | Pause control, prev/next buttons, slide position announced |

The first rule of ARIA: if a native element does it, use the native element. Wrong ARIA is worse than none.

## 7. Android (Compose) specifics

- `contentDescription` for meaningful icons/images; `null` for decorative.
- `Modifier.semantics { role = Role.Button; stateDescription = … }` for custom controls; `mergeDescendants = true` for list rows.
- `Modifier.minimumInteractiveComponentSize()` (48 dp) on custom clickable elements.
- `heading()` semantics on section titles so TalkBack can navigate by headings.
- Test with font scale 200%, display size largest, TalkBack, Switch Access, and dark theme; use Accessibility Scanner and Compose UI tests with `onNodeWithContentDescription`.
- `LiveRegionMode.Polite` for status updates.

## 8. Testing procedure

1. Automated: axe DevTools / `@axe-core/playwright` in CI, Lighthouse accessibility ≥95 (automation catches roughly a third of issues; the rest need steps 2–4).
2. Keyboard: Tab through the whole flow; verify order, visibility, no traps, Esc behavior.
3. Screen reader: NVDA + Firefox or VoiceOver + Safari on web; TalkBack on Android; complete the main task without looking.
4. Zoom/reflow: 200% and 400% zoom, 320 px width, text-spacing bookmarklet.
5. Color: grayscale and color-vision-deficiency simulation.
6. Record results in the deliverable as a Pass/Fail table with fixes for every Fail.
