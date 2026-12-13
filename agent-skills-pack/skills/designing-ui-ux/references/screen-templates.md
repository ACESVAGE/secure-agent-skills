# Screen templates

Each template lists: purpose, layout (wireframe), required elements, states, and common mistakes. Adapt; do not paste blindly.

## Contents
- Landing page
- Auth (sign in, sign up, MFA, recovery) {#auth}
- Onboarding
- Dashboard
- List / data table
- Detail view
- Form and multi-step wizard
- Settings
- Pricing
- Checkout / payment
- Search and filters
- Chat / AI assistant
- Notifications / inbox
- Empty, error, 404, offline, maintenance
- Mobile app shell (Android/iOS)
- Modal, dialog, bottom sheet

---

## Landing page

Purpose: communicate value in 5 seconds, drive one conversion.

```
┌──────────────────────────────────────────────┐
│ Logo        Nav nav nav           [Sign in] [CTA]│
├──────────────────────────────────────────────┤
│ H1: outcome the user gets (≤10 words)         │
│ Sub: who it's for + how (≤25 words)           │
│ [Primary CTA]  Secondary link                 │
│ Product visual (real UI, not stock art)       │
├──────────────────────────────────────────────┤
│ Social proof: logos / metric / quote          │
├──────────────────────────────────────────────┤
│ 3–4 benefit sections (alternate text/visual)  │
├──────────────────────────────────────────────┤
│ How it works (3 steps) │ FAQ │ Final CTA       │
├──────────────────────────────────────────────┤
│ Footer: product, company, legal, privacy, contact │
└──────────────────────────────────────────────┘
```
Required: one CTA verb repeated, visible pricing or "free" signal, privacy/terms links, contact. Mistakes: carousel heroes, vague headlines ("Revolutionize your workflow"), autoplay video with sound, CTA below the fold on mobile.

## Auth (sign in, sign up, MFA, recovery) {#auth}

```
┌───────────── centered card, max 400px ─────────────┐
│ Logo + "Sign in to {Product}"                       │
│ [ Continue with passkey ]   (primary when supported)│
│ [ Continue with Google ] [ Apple ]                  │
│ ──────── or ────────                                │
│ Email  [______________]  autocomplete="username"    │
│ Password [__________] [show]  autocomplete="current-password"│
│ Forgot password?                                    │
│ [ Sign in ]                                         │
│ New here? Create account                            │
└─────────────────────────────────────────────────────┘
```
Rules:
- Offer passkeys first where supported; keep password + password-manager support (WCAG 3.3.8: no cognitive test without an alternative; allow paste).
- Sign-up: email → verify → set password/passkey. Show password rules up front, check against breached-password list server-side, show a strength meter, require ≥8 characters (≥15 if password is the only factor), no composition rules, no forced periodic rotation (NIST SP 800-63B).
- Generic error: "Email or password is incorrect." Same response time and message for unknown accounts (prevents enumeration). Recovery flow says "If an account exists, we sent a link."
- MFA screen: `autocomplete="one-time-code"`, `inputmode="numeric"`, single field (not six boxes) or accessible segmented field, "Use another method" link, remember-device option.
- Show rate-limit feedback ("Too many attempts. Try again in 5 minutes.") instead of silent failure.
- After sign-in, redirect only to same-origin allowlisted paths.

## Onboarding

- Ask for the minimum to deliver first value; defer everything else (progressive profiling).
- 3–5 steps max, progress indicator, skip where safe, back always works, state persisted.
- End on a real action in the product ("Create your first project"), not a tour.
- Request OS permissions in context, after explaining the benefit (pre-permission screen).

## Dashboard

```
┌ Sidebar ┬──────────────────────────────────────┐
│ Logo    │ Page title          [Date range][Primary]│
│ Nav     ├──────────────────────────────────────┤
│ ...     │ KPI │ KPI │ KPI │ KPI   (value, delta, sparkline)│
│         ├──────────────────────────┬───────────┤
│         │ Primary chart (2/3)      │ Activity / │
│         │                          │ alerts (1/3)│
│ Account │ Table: recent items with actions       │
└─────────┴──────────────────────────────────────┘
```
Rules: 4–6 KPIs max; each KPI has a comparison period and unit; the most important number is top-left; every chart answers a named question; loading uses skeletons sized to final content; empty dashboard shows setup steps.

## List / data table

- Columns: identifier first, status second, actions last; right-align numbers; tabular figures.
- Sticky header, sortable columns with `aria-sort`, row hover, bulk select with count and bulk actions bar.
- Pagination or virtualized scroll for >100 rows; show total count.
- Filters as chips above the table with "Clear all"; persist filters in the URL.
- Mobile: collapse to cards with the 2–3 most important fields.
- Empty vs no-results are different states: "No invoices yet [Create invoice]" vs "No results for 'acme' [Clear filters]".

## Detail view

Header (title, status badge, primary action, overflow menu) → key facts summary → tabs or sections → activity/audit log. Destructive actions live in the overflow menu or a danger zone, never next to the primary action.

## Form and multi-step wizard

- Single column; labels above inputs; group with fieldsets and headings.
- Mark optional fields, not required ones (when most are required).
- Inline validation on blur; on submit, focus the first error and show an error summary linking to fields.
- Input sizing hints length (ZIP short, address long).
- Wizard: step indicator ("Step 2 of 4: Billing"), save drafts, review step before submit, never lose data on back (WCAG 3.3.7 Redundant Entry).
- Primary button bottom-right on desktop, full-width bottom on mobile; disable double submit and show progress.

## Settings

Left nav of categories (Profile, Account, Security, Notifications, Billing, Team, Integrations, Danger zone). Each section: title, description, controls, explicit Save or auto-save with "Saved" confirmation. Security section: password/passkeys, MFA, active sessions with "Sign out other sessions", connected apps, login history. Danger zone: delete account requires typing the account name, explains consequences and data export.

## Pricing

3 tiers (4 max), recommended tier highlighted, monthly/annual toggle with savings shown, feature comparison table below, FAQ on billing and cancellation, taxes/currency clarity (show local currency, e.g. KES via M-Pesa, where relevant). No pre-checked add-ons.

## Checkout / payment

- Guest checkout allowed; order summary always visible; total including tax and shipping before the pay button.
- Use hosted payment fields (Stripe Elements, Paystack, Flutterwave, M-Pesa STK push) so card data never touches your servers (shrinks PCI DSS scope).
- Pay button states amount ("Pay KES 2,500"); idempotency key per attempt; clear pending state for asynchronous payments (STK push: "Check your phone to approve").
- Failure: say what failed and keep the cart.

## Search and filters

Search field with visible label or placeholder + icon, `type="search"`, recent searches, typo tolerance, keyboard navigation in suggestions (combobox pattern), highlight matched text, result count, filters with counts, zero-results page with suggestions.

## Chat / AI assistant

```
┌ Conversation list ┬────────────────────────────┐
│ + New chat        │ Messages (user right, AI left)│
│ Today             │ AI message: streamed text,   │
│  ...              │  sources/citations, actions  │
│                   │  [Copy] [Retry] [Helpful][Not helpful]       │
│                   ├────────────────────────────┤
│                   │ [Attach] Input…  [Stop/Send] │
└───────────────────┴────────────────────────────┘
```
Rules: stream tokens; Stop button while generating; show tool/agent steps collapsed; cite sources; label AI-generated content; confirm before AI takes external actions (send, pay, delete); show the data the AI can access; easy regenerate and edit-last-prompt; preserve drafts. Render model output as text or sanitized Markdown, never raw HTML.

## Notifications / inbox

Group by day, unread indicator plus bold, mark all read, per-type preferences link, actionable items have inline actions, deep link to the source object.

## Empty, error, 404, offline, maintenance

| Screen | Content |
|---|---|
| Empty (first use) | Illustration optional, one sentence why empty, one primary action, link to docs |
| Error (5xx) | "Something went wrong on our side." Retry, status page link, support link, request ID for support; no stack traces |
| 404 | Plain explanation, search, link home, report broken link |
| Offline | Banner, cached content still usable, queued actions shown, auto-retry |
| Maintenance | Expected return time, status page |

## Mobile app shell (Android/iOS)

```
┌ Top app bar: title, actions ┐
│                             │
│ Content (edge-to-edge,      │
│ respects insets)            │
│                      [FAB]  │
├─────────────────────────────┤
│ Bottom nav: 3–5 destinations│
└─────────────────────────────┘
```
Rules: 3–5 top-level destinations with icon + label; FAB only for the single most common create action; predictive back works everywhere; system bars contrast with content; handle keyboard insets on forms; pull-to-refresh where lists update; respect font scale up to 200% without clipping; foldable/tablet uses list-detail canonical layout.

## Modal, dialog, bottom sheet

- Use modals for short, focused, blocking decisions; use a page for anything long.
- Title states the decision; buttons name the outcome ("Delete project", "Cancel").
- Focus moves into the dialog, is trapped, Escape closes, focus returns to the trigger. Use native `<dialog>` on web.
- Destructive confirm: name the object, describe impact, put the destructive button in error color, prefer undo over confirm for reversible actions.
- Bottom sheets on mobile for contextual actions; draggable handle plus a close button (WCAG 2.5.7 dragging alternative).
