# UX patterns and review reference

## Contents
1. Heuristic review (Nielsen's 10, applied)
2. Flow design
3. Navigation and information architecture
4. Feedback, errors, and recovery
5. UX writing
6. Trust, ethics, and dark-pattern avoidance
7. AI feature UX
8. Internationalization and localization
9. Lightweight research and validation
10. Review report format

## 1. Heuristic review

Score each 0–3 (0 = broken, 3 = excellent) and cite the screen element.

| Heuristic | Concrete check |
|---|---|
| Visibility of system status | Every action gives feedback within 100 ms; long tasks show progress |
| Match with real world | Labels use the user's words, not database names |
| User control and freedom | Undo, cancel, back, and exit exist; no dead ends |
| Consistency and standards | Same action, same name, same place; platform conventions respected |
| Error prevention | Constraints, defaults, confirmations for destructive actions |
| Recognition over recall | Options visible; recent items; autofill |
| Flexibility and efficiency | Shortcuts, bulk actions, saved filters for power users |
| Aesthetic and minimalist | Each element earns its place; one focal point per view |
| Error recovery | Errors in plain language with a fix |
| Help and documentation | Contextual help where tasks are complex, consistent location (WCAG 3.2.6) |

## 2. Flow design

- Write the flow as numbered steps with the user's goal and exit points before drawing screens.
- Count steps and fields; remove any the business cannot justify.
- Map the unhappy paths: wrong input, network loss, session expiry mid-flow, payment failure, permission denial.
- Session expiry: warn before timeout, save drafts, return the user to where they were after re-auth.

## 3. Navigation and information architecture

- Top level ≤7 items, grouped by user task, not org chart.
- Current location always visible (active nav state, breadcrumbs for depth >2, page title).
- URLs are readable, shareable, and restore state (filters, tabs, pagination).
- Search for >50 items or deep hierarchies.

## 4. Feedback, errors, and recovery

- Optimistic UI for low-risk actions with rollback on failure; pessimistic for payments and destructive actions.
- Toasts for transient confirmation (auto-dismiss ≥5 s, pausable, not for errors that need action). Inline messages for errors tied to content.
- Use `aria-live="polite"` for status updates, `role="alert"` only for urgent errors.
- Error message formula: what happened + why (if useful) + what to do. "Card declined by your bank. Try another card or contact your bank."

## 5. UX writing

- Front-load the important word. Short sentences. Active voice.
- Buttons: verb + object ("Create invoice"). Links say where they go.
- Consistent terminology: pick one word ("workspace" or "project") and use it everywhere.
- Numbers as numerals; dates unambiguous ("12 Dec 2026"); relative time with absolute on hover.
- Empty states and errors are product copy, review them like headlines.

## 6. Trust, ethics, and dark-pattern avoidance

Design honest flows. These patterns harm users and increasingly violate law (EU DSA Art. 25, FTC rules on negative-option/"click to cancel", consumer-protection and data-protection laws such as GDPR and Kenya's Data Protection Act 2019):

| Pattern | Honest alternative |
|---|---|
| Confirmshaming ("No, I hate saving money") | Neutral decline ("No thanks") |
| Roach motel (easy sign-up, hard cancel) | Cancel in the same channel and number of steps as sign-up |
| Pre-checked consent / add-ons | Unchecked by default, explicit opt-in |
| Hidden costs at the last step | Full price early |
| Fake urgency / scarcity | Real deadlines and stock only |
| Cookie walls with buried reject | "Reject all" as prominent as "Accept all" |
| Nagging permission prompts | Ask once in context; respect denial |

Privacy UX: explain why each piece of data is collected at the point of collection, provide data export and delete, show active sessions and connected apps.

## 7. AI feature UX

- Set expectations: what the AI can and cannot do, and what data it sees.
- Stream output; provide Stop; show intermediate tool steps collapsed.
- Show sources/citations for factual claims; allow verification.
- Human confirmation before irreversible or external actions (sending, paying, deleting, publishing).
- Easy correction: edit prompt, regenerate, thumbs feedback with optional reason.
- Label AI-generated content; never present it as human-written.
- Graceful failure: timeouts, refusals, and rate limits have clear copy and a retry.

## 8. Internationalization and localization

- Externalize all strings; no concatenated sentences; ICU MessageFormat for plurals and gender.
- Allow 30–40% text expansion (German, Finnish); avoid fixed-width buttons.
- Logical CSS properties (`margin-inline-start`) and `dir="auto"` for RTL (Arabic, Hebrew); mirror directional icons only.
- Locale-aware dates, numbers, currency (`Intl` APIs on web, `java.text`/ICU on Android). For Kenyan users: KES formatting, M-Pesa as a first-class payment option, Swahili and English.
- Names: single "Full name" field unless the domain requires parts; accept any Unicode.
- Phone numbers: E.164 storage, country picker defaulting to the user's locale.

## 9. Lightweight research and validation

- 5-user usability test per major flow catches most severe issues; give tasks, not instructions; measure task success, time, errors.
- First-click and 5-second tests for landing pages.
- Instrument key funnels (view → start → complete) and watch drop-off, rage clicks, and error rates after launch.
- A/B test only with sufficient traffic and a pre-declared metric.

## 10. Review report format

```
## UX review: {screen/flow}
Summary: {one paragraph, overall verdict}
| # | Severity (Blocker/Major/Minor) | Location | Issue | Heuristic/WCAG | Fix |
Top 3 fixes by impact: 1… 2… 3…
```
