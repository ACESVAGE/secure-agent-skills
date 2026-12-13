# Design system reference

## Contents
1. Token architecture
2. Color
3. Typography
4. Spacing, layout, grid, breakpoints
5. Shape, elevation, borders
6. Motion
7. Iconography and imagery
8. Dark mode
9. Data visualization
10. Theming per platform

## 1. Token architecture

Three tiers. Components only ever read tier 3.

| Tier | Example | Purpose |
|---|---|---|
| Primitive | `--blue-600: #2563eb` | Raw palette; never used by components |
| Semantic | `--color-accent: var(--blue-600)` | Meaning; switches per theme |
| Component | `--button-bg: var(--color-accent)` | Optional; only for heavily themed components |

Naming: `--{category}-{role}-{variant}-{state}`, e.g. `--color-text-muted`, `--color-accent-hover`. Keep the semantic set small (≈30 color roles); a token nobody uses is noise.

## 2. Color

Minimum semantic role set:

| Role | Use |
|---|---|
| `bg` | Page background |
| `surface`, `surface-2`, `surface-offset` | Cards, raised areas, wells |
| `text`, `text-muted`, `text-faint`, `text-inverse` | Text hierarchy |
| `border`, `divider` | Component edges, separators |
| `accent`, `accent-hover`, `accent-active`, `on-accent` | Primary action |
| `success`, `warning`, `error`, `info` (+ `-bg` tint each) | Status |
| `focus` | Focus ring |
| `overlay` | Scrims behind modals |

Rules:
- One accent hue. Add a second only for a real semantic need.
- Build palettes in OKLCH so lightness steps are perceptually even; generate 50–950 steps.
- Neutrals carry a slight tint of the accent hue (chroma 0.005–0.02) for warmth or coolness.
- Text on accent (`on-accent`) must hit 4.5:1; check both themes.
- Status colors always pair with an icon and text.
- Verify each text/background pair with a contrast checker; record the ratio in the token file comment.

## 3. Typography

- Two families maximum: a display face with character (headings) and a highly legible text face (body/UI). One family with variable weights is fine.
- Fluid scale with `clamp()` on web:

| Token | Size (min → max) | Use |
|---|---|---|
| `--text-xs` | 12 → 14 px | Captions, legal |
| `--text-sm` | 14 → 16 px | UI labels, secondary |
| `--text-base` | 16 → 18 px | Body |
| `--text-lg` | 18 → 24 px | Lead paragraph, card titles |
| `--text-xl` | 24 → 36 px | Section headings |
| `--text-2xl` | 32 → 56 px | Page titles |
| `--text-hero` | 40 → 96 px | Landing hero only |

- Line-height: 1.1–1.2 for display, 1.5 for body. Letter-spacing slightly negative on large display, neutral on body, slightly positive on all-caps labels.
- Use `font-variant-numeric: tabular-nums` for tables, prices, timers.
- `text-wrap: balance` on headings, `text-wrap: pretty` on paragraphs.
- Load fonts with `font-display: swap`, subset, preload only the above-the-fold weight.
- Android: map to Material type roles (display/headline/title/body/label × L/M/S) and use `sp` so system font scaling works.

## 4. Spacing, layout, grid, breakpoints

Spacing scale (4 px base): 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 128.

- Related items 4–8, groups 16–24, sections 48–128. Spacing between groups is always larger than inside them (proximity).
- Content width: prose 65ch; app content 1200–1440 px max; full-bleed only for media.
- Grid: 4 columns mobile, 8 tablet, 12 desktop; gutters 16/24/32.

| Breakpoint | Width | Android window class |
|---|---|---|
| Compact | <600 px | Compact |
| Medium | 600–839 px | Medium |
| Expanded | 840–1199 px | Expanded |
| Large | 1200–1599 px | Large |
| XL | ≥1600 px | Extra-large |

Navigation by width: bottom bar (compact) → navigation rail (medium) → persistent drawer/sidebar (expanded+).

## 5. Shape, elevation, borders

- Radius scale: 4 (inputs, chips), 8 (buttons, small cards), 12–16 (cards, sheets), 28 (dialogs, large containers), full (pills, avatars). Nested radius = outer radius − padding.
- Elevation through tone first (lighter surface in dark mode, subtle shadow in light). Three shadow levels are enough: sm (cards), md (popovers), lg (modals).
- Borders 1 px using `border` token; use them or shadows to separate, rarely both.

## 6. Motion

| Token | Duration | Use |
|---|---|---|
| `--dur-fast` | 100–150 ms | Hover, press, toggles |
| `--dur-base` | 200–250 ms | Menus, tooltips, small enters |
| `--dur-slow` | 300–400 ms | Sheets, page transitions |

- Easing: `cubic-bezier(0.2, 0, 0, 1)` (standard), spring physics on Android/M3 Expressive.
- Animate `transform` and `opacity` only; avoid animating layout properties.
- One choreographed "hero moment" per product is plenty; everywhere else motion should be quiet.
- Reduced motion: replace movement with fade or instant change; keep essential progress indicators.

## 7. Iconography and imagery

- One icon set (Lucide, Material Symbols, SF Symbols), one stroke weight, 16/20/24 px sizes.
- Icon-only buttons need an accessible name and a tooltip.
- Images: modern formats (AVIF/WebP), explicit `width`/`height`, `srcset`/`sizes`, `loading="lazy"` below the fold, meaningful `alt` or `alt=""` for decoration.
- Use real or realistic content in mockups; lorem ipsum hides layout problems.

## 8. Dark mode

- Design both themes from day one; ship a toggle plus `prefers-color-scheme` default.
- Background is very dark gray (L≈10–15%), not pure black; text is off-white (L≈90%).
- Reduce accent saturation slightly in dark; raise surfaces by lightness rather than shadow.
- Re-check every contrast pair in dark; status tints often fail.
- Set `color-scheme: light dark` so native controls and scrollbars match.

## 9. Data visualization

- Categorical palette of ≤8 hues, distinguishable for color-vision deficiencies (test with a simulator); after 8, group as "Other".
- Sequential: single hue light→dark. Diverging: two hues around a neutral midpoint.
- Direct labels over legends; start bar axes at zero; show units; tabular numbers; every chart has a text summary or data table alternative.

## 10. Theming per platform

- **Web/CSS:** `assets/design-tokens.css` (`:root` + `[data-theme="dark"]` + `prefers-color-scheme`).
- **Tailwind v4:** `assets/tailwind-theme.css` maps tokens into `@theme` so utilities like `bg-card`, `text-fg`, `text-muted`, and `bg-brand` exist (names differ from the source tokens to avoid circular `var()` references).
- **Compose:** `assets/Theme.kt` — `lightColorScheme`/`darkColorScheme` from brand tokens, `dynamicLightColorScheme` on Android 12+ when the product allows dynamic color.
- **Figma ↔ code:** keep tokens in one JSON (W3C Design Tokens format) and generate CSS/Kotlin from it (Style Dictionary) when a design team exists.
