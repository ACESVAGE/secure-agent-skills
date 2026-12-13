---
name: designing-ui-ux
description: Designs and builds production UI/UX for web and mobile apps using design tokens, screen templates, component state matrices, motion, dark mode, responsive/adaptive layouts, and WCAG 2.2 AA accessibility. Use when creating or redesigning a page, screen, component, design system, or theme; when asked for UI, UX, wireframes, layouts, landing pages, dashboards, forms, onboarding, Tailwind/CSS, Jetpack Compose, Material 3, or SwiftUI styling; or when reviewing a design for usability or accessibility.
license: MIT
metadata:
  author: brooklyn-bruce
  version: "1.0.0"
  standards: "WCAG 2.2 AA, Material 3 Expressive, Apple HIG, Core Web Vitals"
---

# Designing UI/UX

Turn a product need into a screen that is clear, distinctive, accessible, and shippable. Structure comes before style; tokens come before components; every state is designed, not just the happy path.

## Workflow

Copy this checklist into your response and tick items as you go.

```
UI/UX progress
- [ ] 1. Brief written (user, job, primary action, platform, constraints)
- [ ] 2. Aesthetic direction chosen and stated in one line
- [ ] 3. Template picked from references/screen-templates.md and adapted
- [ ] 4. Tokens applied (assets/design-tokens.css or platform equivalent)
- [ ] 5. State matrix complete for every interactive component
- [ ] 6. Accessibility checklist passed (references/accessibility.md)
- [ ] 7. Rendered and verified at every breakpoint, light + dark
```

1. **Brief.** Fill `assets/design-brief.md`. Name the single primary action of each screen. When a brand exists (logo, site, Figma), extract its colors, type, and radius into tokens before designing.
2. **Aesthetic direction.** Commit to one direction and write it down, e.g. "editorial: serif display, high contrast, generous whitespace" or "utilitarian dashboard: dense, monochrome, one accent". Choose a display font with character, a neutral text font, one accent hue, and one signature detail (a shape, a texture, a motion). A coherent, intentional look beats a default one; avoid the generic template look (centered hero + purple gradient + three icon cards).
3. **Structure.** Inventory the content, rank it, then lay it out with a template from `references/screen-templates.md`. Sketch an ASCII or low-fi wireframe first when the layout is non-trivial.
4. **Tokens.** Components reference semantic tokens only (`--color-surface`, `--space-4`), never raw hex or px. See `references/design-system.md`.
5. **States.** For each component fill the state matrix below. Done when no cell is blank.
6. **Accessibility.** Run the full checklist in `references/accessibility.md`.
7. **Verify.** Render it. Check widths 360, 768, 1024, 1440, 1920; light and dark; 200% zoom; keyboard only; reduced motion; a long-string and RTL pass. For web, run Lighthouse/axe; for Android, Accessibility Scanner and TalkBack.

## State matrix

| State | Must show |
|---|---|
| Default / hover / pressed | Distinct, with 150–200 ms transition |
| Focus-visible | 2px+ outline, ≥3:1 contrast, never hidden by sticky UI |
| Disabled | Reduced emphasis plus a reason (tooltip or helper text) |
| Loading | Skeleton for layout-known content, spinner only for <1 s unknowns; keep layout stable |
| Empty | Explain why it is empty plus one primary next action |
| Error | What happened, how to fix it, a retry; preserve user input |
| Success | Confirm the outcome; offer undo for destructive or bulk actions |
| Offline / permission denied | Degrade gracefully, say what still works |
| Edge content | 1 item, 10,000 items, 80-char names, missing image, RTL text |

## Non-negotiables

- One primary button per view; secondary actions are visually quieter.
- Spacing on a 4/8 px scale; type on a modular scale (1.2–1.25 ratio); body text 16 px web / 14–16 sp Android, line-height 1.4–1.6, line length 45–75 characters.
- Contrast: 4.5:1 for body text, 3:1 for large text, icons, borders of inputs, and focus rings.
- Touch targets: ≥24×24 CSS px is the WCAG 2.2 AA floor; design to 44×44 pt (iOS) and 48×48 dp (Android).
- Color never carries meaning alone; pair it with an icon, label, or pattern.
- Motion explains change (enter, exit, reorder). 100–300 ms, ease-out for enter, ease-in for exit. Honor `prefers-reduced-motion` / system animation scale.
- Forms: visible labels, correct `type`/`autocomplete`/`inputmode`, validate on blur, error text beside the field, paste and password managers allowed, passkeys offered.
- Copy: buttons are verbs ("Save changes", not "OK"); sentence case; errors blame the system, not the user.
- Performance is UX: LCP ≤2.5 s, INP ≤200 ms, CLS ≤0.1 at the 75th percentile. Reserve space for images and ads; lazy-load below the fold.
- Security is UX: show who the user is signed in as, confirm destructive actions with the object name, never echo secrets back, and design the sign-in flow from `references/screen-templates.md#auth`.

## Platform notes

- **Web:** semantic HTML first (`button`, `nav`, `main`, `label`), ARIA only to fill gaps. Tokens as CSS custom properties; Tailwind v4 theme in `assets/tailwind-theme.css`. Container queries for components, media queries for page layout.
- **Android:** Jetpack Compose + Material 3 (Expressive where it fits). Theme in `assets/Theme.kt`. Edge-to-edge with proper insets, predictive back, dynamic color with a brand fallback, adaptive layouts (compact / medium / expanded window size classes), 48 dp targets, `contentDescription` on meaningful icons.
- **iOS (when relevant):** follow Apple HIG: SF Pro / Dynamic Type, 44 pt targets, native navigation patterns, SF Symbols.

## References

- `references/design-system.md` — read when creating or extending tokens, color, type, spacing, elevation, motion, dark mode, data-viz palettes, or theming for Tailwind/Compose.
- `references/screen-templates.md` — read when laying out any screen: landing, auth, onboarding, dashboard, table/list, detail, form/wizard, settings, pricing, checkout, search, chat/AI, empty/error/offline, mobile app shell.
- `references/ux-patterns.md` — read when designing flows, navigation, feedback, copy, onboarding, AI features, i18n, or reviewing usability (heuristics, dark-pattern avoidance).
- `references/accessibility.md` — read for every deliverable; it is the pass/fail gate.

## Assets

- `assets/design-tokens.css` — light/dark semantic token set to copy into a web project.
- `assets/tailwind-theme.css` — the same tokens as a Tailwind v4 `@theme`.
- `assets/Theme.kt` — Compose Material 3 theme with brand fallback and dynamic color.
- `assets/design-brief.md` — the brief to fill in step 1.

## Output format

When delivering a design, return in this order: the one-line aesthetic direction, the wireframe or component tree, the code, the filled state matrix (only rows that differ from defaults), and the accessibility checklist results with any open issues.
