---
version: "4.0.0"
schemaVersion: "1.0.0"
name: Highlighter Design System
status: stable
description: >
  A portable, cross-domain design system: black ink on cool white and one marker
  yellow that means "look here". Quiet, type-led composition on soft tiles.
  This manifest is normative; prose below explains it.
tokenContract:
  root: tokens
  layers: [primitive, semantic, component]
  referenceSyntax: "{tokens.<layer>.<group>.<name>}"
  modeResolution: "Resolve semantic light/dark values before platform export."
  portability: "Adapters emit resolved values; platform syntax is not copied verbatim."
tokens:
  primitive:
    color:
      transparent: "transparent"
      ink-950: "#17191d"
      white: "#ffffff"
      wall-100: "#e9ebee"
      wall-950: "#0a0b0d"
      sheet-950: "#16181c"
      surface-900: "#1d2025"
      snow-100: "#f0f2f5"
      mark-400: "#ffe32e"
      mark-500: "#f7d300"
      mark-200: "#fff08a"
      slate-600: "#5b6675"
      slate-dark-400: "#9aa6b5"
      green-700: "#1b7a4b"
      green-dark-400: "#4cc38a"
      orange-700: "#9a5b00"
      orange-dark-400: "#f0a34a"
      red-700: "#c2281d"
      red-800: "#9c1d14"
      red-dark-400: "#ff7a6b"
      red-dark-300: "#ff9c90"
      blue-700: "#2f6690"
      blue-dark-400: "#7fb4dd"
      purple-600: "#6f5fa8"
      purple-dark-300: "#a896d8"
    space:
      "0": "0px"
      half: "2px"
      "1": "4px"
      "2": "8px"
      "3": "12px"
      "4": "16px"
      "5": "20px"
      "6": "24px"
      "8": "32px"
      "10": "40px"
      "12": "48px"
      "16": "64px"
    radius:
      none: "0px"
      xs: "9px"
      sm: "10px"
      md: "16px"
      lg: "20px"
      full: "9999px"
    size:
      border-width: "1px"
      focus-width: "2px"
      focus-offset: "1px"
      target-min: "24px"
      target-preferred: "44px"
      control-height: "44px"
      icon-compact: "12px"
      icon-default: "14px"
      icon-stroke: "1.5px"
      status-dot: "7px"
      sidebar: "224px"
      page-inset: "32px"
      content-max: "1100px"
      reading-measure: "66ch"
    glyph:
      brand: "¶"
      loader: "▍"
    duration:
      fast: "140ms"
      base: "240ms"
      slow: "420ms"
      toast: "6000ms"
      toast-error: "10000ms"
      caret: "1.05s"
    breakpoint:
      sm: "640px"
      md: "880px"
      lg: "1128px"
      xl: "1440px"
    font:
      display: "'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif"
      sans: "'Atkinson Hyperlegible Next', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, system-ui, sans-serif"
      mono: "'JetBrains Mono', 'Cascadia Code', 'SF Mono', ui-monospace, Menlo, Consolas, monospace"
  semantic:
    color:
      ink: { light: "{tokens.primitive.color.ink-950}", dark: "{tokens.primitive.color.snow-100}" }
      ink-soft: { light: "#4a4c4f", dark: "#c0c2c5" }
      paper: { light: "{tokens.primitive.color.white}", dark: "{tokens.primitive.color.sheet-950}" }
      wall: { light: "{tokens.primitive.color.wall-100}", dark: "{tokens.primitive.color.wall-950}" }
      tile: { light: "#f4f5f6", dark: "#212327" }
      paper-sunken: { light: "{tokens.primitive.color.wall-100}", dark: "{tokens.primitive.color.wall-950}" }
      surface: { light: "{tokens.primitive.color.white}", dark: "{tokens.primitive.color.surface-900}" }
      surface-raised: { light: "{tokens.primitive.color.white}", dark: "{tokens.primitive.color.surface-900}" }
      field: { light: "{tokens.primitive.color.white}", dark: "{tokens.primitive.color.surface-900}" }
      mark: { light: "{tokens.primitive.color.mark-400}", dark: "{tokens.primitive.color.mark-400}" }
      mark-hover: { light: "{tokens.primitive.color.mark-500}", dark: "{tokens.primitive.color.mark-200}" }
      mark-stroke: { light: "#fff092", dark: "#3e3b1f" }
      mark-disabled: { light: "#fff2a1", dark: "#7f7324" }
      on-mark: { light: "{tokens.primitive.color.ink-950}", dark: "{tokens.primitive.color.ink-950}" }
      accent: { light: "{tokens.primitive.color.ink-950}", dark: "{tokens.primitive.color.mark-400}" }
      accent-hover: { light: "#000000", dark: "{tokens.primitive.color.mark-200}" }
      secondary: { light: "{tokens.primitive.color.slate-600}", dark: "{tokens.primitive.color.slate-dark-400}" }
      text-primary: { light: "{tokens.primitive.color.ink-950}", dark: "{tokens.primitive.color.snow-100}" }
      text-secondary: { light: "#4a4c4f", dark: "#c0c2c5" }
      text-tertiary: { light: "#66676a", dark: "#a6a8ab" }
      text-quaternary: { light: "#a7a8a9", dark: "#696b6e" }
      hairline: { light: "#eaeaeb", dark: "#2a2c30" }
      border: { light: "#82868d", dark: "#747982" }
      border-strong: { light: "{tokens.primitive.color.slate-600}", dark: "{tokens.primitive.color.slate-dark-400}" }
      focus-ring: { light: "{tokens.primitive.color.ink-950}", dark: "{tokens.primitive.color.mark-400}" }
      stroke-hair: { light: "#f3f4f4", dark: "#212327" }
      success: { light: "{tokens.primitive.color.green-700}", dark: "{tokens.primitive.color.green-dark-400}" }
      warning: { light: "{tokens.primitive.color.orange-700}", dark: "{tokens.primitive.color.orange-dark-400}" }
      error: { light: "{tokens.primitive.color.red-700}", dark: "{tokens.primitive.color.red-dark-400}" }
      error-strong: { light: "{tokens.primitive.color.red-800}", dark: "{tokens.primitive.color.red-dark-300}" }
      info: { light: "{tokens.primitive.color.blue-700}", dark: "{tokens.primitive.color.blue-dark-400}" }
      on-error: { light: "{tokens.primitive.color.white}", dark: "{tokens.primitive.color.ink-950}" }
      selection: { light: "{tokens.primitive.color.mark-400}", dark: "{tokens.primitive.color.mark-400}" }
      scrim: { light: "rgba(0,0,0,0.32)", dark: "rgba(0,0,0,0.50)" }
      fill-primary: { light: "#fff092", dark: "#3e3b1f" }
      fill-secondary: { light: "#e5e6e6", dark: "#2e3034" }
      fill-tertiary: { light: "#eceded", dark: "#27292d" }
      fill-quaternary: { light: "#f1f1f1", dark: "#232529" }
      fill-quinary: { light: "#f6f6f6", dark: "#1f2125" }
      fill-info: { light: "#e6edf2", dark: "#232b33" }
      fill-success: { light: "#e4efe9", dark: "#1c2d29" }
      fill-warning: { light: "#f3ebe0", dark: "#302922" }
      fill-error: { light: "#f8e5e4", dark: "#322425" }
      cat-1: { light: "{tokens.primitive.color.ink-950}", dark: "{tokens.primitive.color.mark-400}" }
      cat-2: { light: "{tokens.primitive.color.blue-700}", dark: "{tokens.primitive.color.blue-dark-400}" }
      cat-3: { light: "{tokens.primitive.color.orange-700}", dark: "{tokens.primitive.color.orange-dark-400}" }
      cat-4: { light: "{tokens.primitive.color.green-700}", dark: "{tokens.primitive.color.green-dark-400}" }
      cat-5: { light: "{tokens.primitive.color.purple-600}", dark: "{tokens.primitive.color.purple-dark-300}" }
      cat-6: { light: "{tokens.primitive.color.red-700}", dark: "{tokens.primitive.color.red-dark-400}" }
    typography:
      display: { fontFamily: "{tokens.primitive.font.display}", fontSize: "4rem", fontWeight: 720, lineHeight: 1.02, letterSpacing: "-0.035em" }
      h1: { fontFamily: "{tokens.primitive.font.display}", fontSize: "2.5rem", fontWeight: 720, lineHeight: 1.08, letterSpacing: "-0.035em" }
      h2: { fontFamily: "{tokens.primitive.font.display}", fontSize: "1.75rem", fontWeight: 680, lineHeight: 1.15, letterSpacing: "-0.022em" }
      h3: { fontFamily: "{tokens.primitive.font.display}", fontSize: "1.25rem", fontWeight: 680, lineHeight: 1.25, letterSpacing: "-0.022em" }
      h4: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "1rem", fontWeight: 650, lineHeight: 1.35 }
      body-read: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "1.0625rem", fontWeight: 400, lineHeight: 1.62, measure: "{tokens.primitive.size.reading-measure}" }
      ui-sans: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "0.875rem", lineHeight: 1.5 }
      ui-sans-compact: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "0.8125rem", lineHeight: 1.5 }
      ui-mono: { fontFamily: "{tokens.primitive.font.mono}", fontSize: "0.8125rem", lineHeight: 1.5 }
      label-caps: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "0.75rem", fontWeight: 600, letterSpacing: "0.12em", textTransform: uppercase }
      kbd: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "0.75rem", fontWeight: 600, lineHeight: 1 }
      print-body: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "11pt", lineHeight: 1.5, measure: "60–72 characters" }
      chapter-number: { fontFamily: "{tokens.primitive.font.display}", fontWeight: 720 }
      folio: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "9pt", letterSpacing: "0.08em" }
      footnote: { fontFamily: "{tokens.primitive.font.sans}", fontSize: "8.5pt", lineHeight: 1.35 }
    radius:
      none: "{tokens.primitive.radius.none}"
      xs: "{tokens.primitive.radius.xs}"
      sm: "{tokens.primitive.radius.sm}"
      md: "{tokens.primitive.radius.md}"
      lg: "{tokens.primitive.radius.lg}"
      full: "{tokens.primitive.radius.full}"
    space:
      xxs: "{tokens.primitive.space.half}"
      xs: "{tokens.primitive.space.1}"
      sm: "{tokens.primitive.space.2}"
      md: "{tokens.primitive.space.4}"
      lg: "{tokens.primitive.space.6}"
      xl: "{tokens.primitive.space.12}"
      section: "{tokens.primitive.space.16}"
    elevation:
      flat: "none"
      shadow-card: "0 1px 2px rgba(0,0,0,0.05), 0 0 0 1px rgba(23,23,26,0.06)"
      shadow-page: "0 .125rem .25rem -.125rem rgba(0,0,0,.08), 0 .5rem .75rem -.375rem rgba(0,0,0,.07), 0 1.25rem 1.75rem -.875rem rgba(0,0,0,.06)"
    motion:
      fast: "{tokens.primitive.duration.fast}"
      base: "{tokens.primitive.duration.base}"
      slow: "{tokens.primitive.duration.slow}"
      ease-out: "cubic-bezier(0.16, 1, 0.3, 1)"
      ease-standard: "cubic-bezier(0.2, 0, 0, 1)"
      caret: "{tokens.primitive.duration.caret} step-end"
    layout:
      content-max: "{tokens.primitive.size.content-max}"
      reading-measure: "{tokens.primitive.size.reading-measure}"
      sidebar: "{tokens.primitive.size.sidebar}"
      page-inset: "{tokens.primitive.size.page-inset}"
      breakpoint-sm: "{tokens.primitive.breakpoint.sm}"
      breakpoint-md: "{tokens.primitive.breakpoint.md}"
      breakpoint-lg: "{tokens.primitive.breakpoint.lg}"
      breakpoint-xl: "{tokens.primitive.breakpoint.xl}"
    z-index: { base: 0, sticky: 100, dropdown: 200, overlay: 300, scrim: 400, modal: 401, tooltip: 500 }
  component:
    button-base:
      minHeight: "{tokens.primitive.size.control-height}"
      radius: "{tokens.semantic.radius.sm}"
      focusRing: "{tokens.primitive.size.focus-width} {tokens.semantic.color.focus-ring}"
      focusOffset: "{tokens.primitive.size.focus-offset}"
      loadingAccessibleName: preserve-action-and-append-progress
    button-primary:
      default: { background: "{tokens.semantic.color.mark}", text: "{tokens.semantic.color.on-mark}", radius: "{tokens.semantic.radius.sm}", minHeight: "{tokens.primitive.size.control-height}", paddingBlock: "{tokens.primitive.space.2}", paddingInline: "{tokens.primitive.space.5}" }
      hover: { background: "{tokens.semantic.color.mark-hover}" }
      active: { background: "{tokens.semantic.color.mark-hover}" }
      focus: { ring: "{tokens.primitive.size.focus-width} {tokens.semantic.color.focus-ring}", offset: "{tokens.primitive.size.focus-offset}" }
      disabled: { background: "{tokens.semantic.color.mark-disabled}", text: "{tokens.semantic.color.text-quaternary}" }
      loading: { visual: "{tokens.component.loader-caret.glyph}", accessibleName: preserve-action-and-append-progress }
    button-secondary: { default: "{tokens.semantic.color.fill-quaternary}", hover: "{tokens.semantic.color.fill-tertiary}", active: "{tokens.semantic.color.fill-primary}", text: "{tokens.semantic.color.accent}", base: "{tokens.component.button-base}" }
    button-ghost: { default: "{tokens.primitive.color.transparent}", hover: "{tokens.semantic.color.fill-tertiary}", active: "{tokens.semantic.color.fill-primary}", text: "{tokens.semantic.color.accent}", base: "{tokens.component.button-base}" }
    button-text: { default: "{tokens.primitive.color.transparent}", text: "{tokens.semantic.color.accent}", decoration: underline-on-hover, base: "{tokens.component.button-base}" }
    button-destructive: { default: "{tokens.semantic.color.error}", hover: "{tokens.semantic.color.error-strong}", active: "{tokens.semantic.color.error-strong}", text: "{tokens.semantic.color.on-error}", base: "{tokens.component.button-base}" }
    input:
      default: { background: "{tokens.semantic.color.field}", border: "{tokens.primitive.size.border-width} {tokens.semantic.color.border}", radius: "{tokens.semantic.radius.sm}", minHeight: "{tokens.primitive.size.control-height}", paddingInline: "{tokens.primitive.space.3}" }
      hover: { border: "{tokens.primitive.size.border-width} {tokens.semantic.color.border-strong}" }
      focus: { border: "{tokens.primitive.size.border-width} {tokens.semantic.color.focus-ring}", ring: "{tokens.primitive.size.focus-width} {tokens.semantic.color.focus-ring}", offset: "{tokens.primitive.size.focus-offset}" }
      error: { border: "{tokens.primitive.size.border-width} {tokens.semantic.color.error}", helper: "{tokens.semantic.color.error}" }
      disabled: { background: "{tokens.semantic.color.paper-sunken}", text: "{tokens.semantic.color.text-quaternary}" }
      read-only: { background: "{tokens.semantic.color.paper-sunken}", text: "{tokens.semantic.color.text-primary}", border: "{tokens.primitive.size.border-width} {tokens.semantic.color.hairline}" }
    select-native: { visual: "{tokens.component.input}", semantics: native-select }
    select-rich: { trigger: "{tokens.component.input}", menu: "{tokens.component.popover}", semantics: aria-combobox-listbox }
    segmented-control: { background: "{tokens.semantic.color.fill-quaternary}", hover: "{tokens.semantic.color.fill-tertiary}", selectedBackground: "{tokens.semantic.color.surface-raised}", selectedText: "{tokens.semantic.color.ink}", selectedMarker: "raised-thumb", focus: "{tokens.semantic.color.focus-ring}", disabledText: "{tokens.semantic.color.text-quaternary}", radius: "{tokens.semantic.radius.sm}" }
    switch: { on: "{tokens.semantic.color.mark}", off: "{tokens.semantic.color.border}", focus: "{tokens.semantic.color.focus-ring}", disabled: "{tokens.semantic.color.text-quaternary}", radius: "{tokens.semantic.radius.full}" }
    search-field: { background: "{tokens.primitive.color.transparent}", underline: "{tokens.semantic.color.hairline}", focusUnderline: "{tokens.semantic.color.focus-ring}", typography: "{tokens.semantic.typography.ui-sans}" }
    card: { background: "{tokens.semantic.color.tile}", edge: "{tokens.primitive.color.transparent}", radius: "{tokens.semantic.radius.md}" }
    page-sheet: { background: "{tokens.semantic.color.paper}", wall: "{tokens.semantic.color.wall}", shadow: "{tokens.semantic.elevation.shadow-page}", radius: "{tokens.semantic.radius.lg}" }
    overlay: { background: "{tokens.semantic.color.surface-raised}", shadow: "{tokens.semantic.elevation.shadow-page}", edge: "{tokens.semantic.color.stroke-hair}", radius: "{tokens.semantic.radius.lg}", scrim: "{tokens.semantic.color.scrim}" }
    popover: { background: "{tokens.semantic.color.surface-raised}", shadow: "{tokens.semantic.elevation.shadow-page}", edge: "{tokens.semantic.color.stroke-hair}", radius: "{tokens.semantic.radius.lg}" }
    tooltip: { background: "{tokens.semantic.color.ink}", text: "{tokens.semantic.color.paper}", shadow: "none", edge: "{tokens.primitive.color.transparent}", radius: "{tokens.semantic.radius.xs}", typography: "{tokens.semantic.typography.ui-sans}" }
    toast: { background: "{tokens.semantic.color.ink}", text: "{tokens.semantic.color.paper}", shadow: "{tokens.semantic.elevation.shadow-page}", edge: "{tokens.semantic.color.stroke-hair}", radius: "{tokens.semantic.radius.lg}", timeout: "{tokens.primitive.duration.toast}", errorTimeout: "{tokens.primitive.duration.toast-error}" }
    banner-info: { background: "{tokens.semantic.color.fill-info}", icon: "{tokens.semantic.color.info}", text: "{tokens.semantic.color.text-primary}" }
    banner-success: { background: "{tokens.semantic.color.fill-success}", icon: "{tokens.semantic.color.success}", text: "{tokens.semantic.color.text-primary}" }
    banner-warning: { background: "{tokens.semantic.color.fill-warning}", icon: "{tokens.semantic.color.warning}", text: "{tokens.semantic.color.text-primary}" }
    banner-error: { background: "{tokens.semantic.color.fill-error}", icon: "{tokens.semantic.color.error}", text: "{tokens.semantic.color.text-primary}" }
    badge: { background: "{tokens.semantic.color.fill-quaternary}", text: "{tokens.semantic.color.accent}", radius: "{tokens.semantic.radius.full}", typography: "{tokens.semantic.typography.label-caps}" }
    status-dot: { size: "{tokens.primitive.size.status-dot}", radius: "{tokens.semantic.radius.full}" }
    chip: { background: "{tokens.semantic.color.fill-quinary}", text: "{tokens.semantic.color.text-secondary}", radius: "{tokens.semantic.radius.full}", typography: "{tokens.semantic.typography.ui-sans-compact}" }
    progress: { track: "{tokens.semantic.color.fill-tertiary}", fill: "{tokens.semantic.color.ink}", active: "{tokens.semantic.color.mark}", indeterminateGlyph: "{tokens.primitive.glyph.loader}" }
    citation: { background: "{tokens.semantic.color.fill-primary}", text: "{tokens.semantic.color.ink}", radius: "{tokens.semantic.radius.xs}" }
    headline-mark: { background: "{tokens.semantic.color.mark}", text: "{tokens.semantic.color.on-mark}" }
    skeleton: { background: "{tokens.semantic.color.fill-tertiary}", edge: "{tokens.semantic.color.hairline}" }
    brand-mark: { glyph: "{tokens.primitive.glyph.brand}", tile: "{tokens.primitive.color.mark-400}", glyphColor: "{tokens.primitive.color.ink-950}", radius: "{tokens.semantic.radius.xs}" }
    favicon: { glyph: "{tokens.primitive.glyph.brand}", tile: "{tokens.primitive.color.mark-400}", glyphColor: "{tokens.primitive.color.ink-950}", radius: "{tokens.semantic.radius.xs}" }
    loader-caret: { glyph: "{tokens.primitive.glyph.loader}", color: "{tokens.semantic.color.accent}", animation: "{tokens.semantic.motion.caret}" }
    reading-view: { typography: "{tokens.semantic.typography.body-read}", measure: "{tokens.semantic.layout.reading-measure}" }
---

## Overview

This is the **Highlighter** system: **black ink on cool white, and one marker
yellow that means "look here"**. It marks what is selected, what is cited and
what to press. Everything else is ink, white and grey. It is written to be
**reused across domains**: web and desktop software, terminal apps, print and
long-form, and demos. **Writing Agent** is the reference implementation
(Appendix A); the core below is portable.

**Voice.** A careful editor with a highlighter: exact, plain, and quick to show
you the line that matters.

**Normative boundary.** The YAML manifest is the normative token source. Sections
from Overview through Adopting this system define normative design and behavior.
Appendices are non-normative implementation notes. If prose and a token disagree,
the token wins and the prose must be corrected in the same change.

**Principles.**

1. **Type is the interface.** A sans with character carries titles, a highly
   legible sans carries reading and controls, mono carries figures. Prose
   respects an optimal *measure* (~66ch). Nothing competes with the text.
2. **Ink and one marker.** Ink does the reading and the linking. The marker
   yellow `#ffe32e` sits *behind* things: the main action, the selected item, a
   cited number, one word of a headline. If everything is marked, nothing is.
3. **A sheet on a wall, not boxes.** The page is one rounded sheet floating on a
   tinted wall. Inside it, group with whitespace first, then a soft **filled
   tile** (`tile`, no outline). No card-in-card.
4. **Borderless + shadow for elevation.** Overlays float on one shadow
   (`shadow-page`) plus a near-invisible hairline. No hard borders on dialogs,
   menus, toasts.
5. **Tokens over literals.** Every reusable visual, spatial, timing, and layout
   value is a token. Platform adapters consume resolved values; components never
   introduce literals.
6. **One primitive per pattern.** Each interactive pattern - button, field,
   overlay, toast, loader - exists once. Forking a primitive is a regression.
7. **Accessible by construction.** Every permitted foreground/background and
   essential component-boundary pair meets its WCAG target; color is never the
   sole signal and focus is always visible. See Accessibility.

## Design tokens & architecture

Tokens are layered so the system ports to any stack without rewrites:

- **Primitive tokens** - raw colors, dimensions, durations, and font stacks.
  Components never reference primitive colors directly; fixed brand assets are
  the sole exception.
- **Semantic tokens** - role-named values (`accent`, `text-secondary`, `border`,
  `error`, `shadow-page`) with explicit light and dark modes where applicable.
- **Component tokens** - anatomy and state values (`button-primary.hover`,
  `input.error`). They reference semantic tokens, plus primitive dimensions when
  the dimension has no semantic meaning.

**Naming:** `role[-variant][-state]` - e.g. `accent`, `accent-hover`,
`text-tertiary`, `banner-error`. Lowercase, hyphenated, stable across platforms.

**Portability targets (adapter mapping):**

| Platform | Form |
|---|---|
| Web (CSS) | Custom properties: `--accent`, `--text-secondary`, `--shadow-page` |
| Tailwind | `theme.extend.colors.accent`, `boxShadow['page']`, etc. |
| JS / TS | Resolved object: `tokens.semantic.color.accent`, etc. |
| Figma | Variables with Light/Dark modes and matching semantic names |
| Terminal | Palette dict / YAML skin (see Theming → TUI) |
| Print | CSS Paged Media / typesetting stylesheet (see Typography → Print) |

The source manifest stores resolved cross-platform values. A theme generator may
use OKLCH or `color-mix()` during authoring, but exported tokens must be concrete
values so CSS, Figma, native apps, terminals, and print produce the same result.
Adapters must not copy CSS-only syntax into platforms that cannot interpret it.

## Colors

**Ink on white with one marker.** Deliberately cool and neutral, so the yellow is
the only thing with a temperature.

**Anchors**
- **Ink `#17191d`** - text, links, focus rings and icons in light mode. 17.6:1 on
  the sheet, 14.7:1 on the wall.
- **Marker `#ffe32e`** - a *background*, with ink on it (13.6:1). It is
  1.3:1 on white, so in light mode it **never colours text, an icon or a
  lone boundary**. Hover is `#f7d300`.
- **Marker stroke** - the same yellow, pressed lightly (52% light, 17% dark): selected
  rows, source numbers, the passage being edited.
- In **dark mode** the marker may also be text: links, rings and active labels use
  it at 13.8:1 on the sheet.
- **Slate `#5b6675` / `#9aa6b5`** - the quiet second colour for charts and secondary marks.

**Surfaces** - sheet `#ffffff`, wall `#e9ebee`, tile `#f4f5f6`. Dark: sheet
`#16181c`, raised `#1d2025`, wall `#0a0b0d`, tile `#212327`. Dark text is `#f0f2f5`,
never `#fff`.

**Semantic / status** - separate from the marker, so yellow never means "warning":

| Role | Light | Dark | On the sheet (light / dark) |
|---|---|---|---|
| success | `#1b7a4b` | `#4cc38a` | 5.3:1 / 8.0:1 |
| warning | `#9a5b00` | `#f0a34a` | 5.4:1 / 8.5:1 |
| error / destructive | `#c2281d` | `#ff7a6b` | 5.8:1 / 7.0:1 |
| info | `#2f6690` | `#7fb4dd` | 6.1:1 / 8.0:1 |

Warning is a brown-orange with an icon and words beside it, which keeps it apart from
the marker.

**Text hierarchy** uses resolved solid colors so contrast does not change with
the implementation's compositing behavior:

| Token | Light | Contrast on the tile | Use |
|---|---|---|---|
| text-primary | `#17191d` | 16.1:1 | body, headings |
| text-secondary | `#4a4c4f` | 7.9:1 | supporting, metadata |
| text-tertiary | `#66676a` | 5.2:1 | muted labels, placeholders |
| text-quaternary | `#a7a8a9` | exempt | **disabled/decorative only - never information** |

**Fills** are explicit semantic tokens: `fill-primary` (selected),
`fill-secondary` (active rows), `fill-tertiary` (hover), `fill-quaternary`
(secondary controls), and `fill-quinary` (subtle decoration). Their resolved
light/dark values are in the manifest; they are not interaction signals alone.

**Categorical / data-viz** - indicators only (charts, telemetry), never
interaction: ink (marker in dark) · blue · orange · green · purple · red (ordered
for distinctness). See Data visualization for scales.

## Accessibility

The system targets **WCAG 2.2 AA**. Verification is automated for every shipped
theme and repeated whenever a color, mode, or component-boundary token changes.

**Contrast.** Text is ≥ 4.5:1 (normal) / 3:1 (large ≥ 24px, or ≥ 18.66px bold);
essential UI boundaries and graphics are ≥ 3:1. Test every foreground against
every surface on which it is allowed—not only against the canvas.

- `text-tertiary` is normal-text safe on every light and dark surface.
- **The marker** is a background in light mode, never text, an icon or the only edge of
  a control. A selected item also changes weight, icon or a check.
- `hairline` and `stroke-hair` are decorative. They must never be the only
  visible boundary or state signal. Interactive boundaries use `border` or
  `border-strong`, both ≥ 3:1 on their supported adjacent surfaces.
- `text-quaternary` is restricted to disabled or decorative content. Required
  instructions, values, status, and placeholder text use `text-tertiary` or
  stronger.
- A new theme must pass the complete contrast matrix before shipping.

**Baseline verified pairs.** Ink on the marker 13.6:1; ink on a marker stroke
15.2:1 (dark text on a dark stroke 10.1:1); dark marker text on the
sheet 13.8:1. The `border` token is 3.7:1 on the light sheet and
4.1:1 on the dark one. `tests/test_contrast.py` checks the palette.

**Focus.** Every interactive element shows a visible focus ring: 2px
`focus-ring` (ink in light, marker in dark), 1px offset. Never remove focus outlines; style them.

**Target size.** Prefer **44×44 CSS px** for primary and touch controls. The
WCAG 2.2 AA floor is 24×24 CSS px, subject to its spacing and inline exceptions.
Icon buttons receive padding to reach 44×44 wherever layout permits.

**Keyboard.** Everything operable without a mouse. Overlays **trap focus**
(Tab cycles within; Esc closes; focus returns to the opener). Provide a skip
link to main content. Logical tab order follows visual order.

**Color is never the sole signal.** Status pairs color with an icon or label
(error field shows an icon + message, not just a red border). Charts add
pattern/label, not hue alone.

**Motion.** Honor `prefers-reduced-motion`: disable non-essential animation,
keep a plain fade. No parallax/auto-play under reduced motion.

**Content.** Images carry `alt`; decorative images use empty `alt`. Form fields
have programmatic labels; errors are linked via `aria-describedby`. Live regions
announce toasts and asynchronous results. Loading controls retain their original
accessible name and append a progress state such as “Saving, in progress.”

## Typography

Three families, strictly separated by role. All text fonts are vendored variable
WOFF2 files under the SIL OFL, with their licence beside them, so nothing loads
from the network.

**Bricolage Grotesque** (titles). A grotesque with visible quirks at large sizes.
Weights 680 and 720, tracked in (−0.022em, −0.035em at display size). Titles only,
never a paragraph.

**Atkinson Hyperlegible Next** (reading and controls). Drawn by the Braille
Institute so that similar letters stay apart, which is what long reading and dense
settings both need. Reading is 400 at line-height 1.62 and a 66ch measure, with a
true italic. Controls are 0.875rem / 1.5; compact UI may use 0.8125rem.

**JetBrains Mono** (code / figures / data). Stack falls back to Cascadia → SF
Mono → system mono.

**Kbd** - native UI face, small caps, never themed.

**Reading surfaces** constrain prose to the **measure** (66ch). Sources sit in the
margin and source numbers carry a marker stroke.

**Substitutes.** If the fonts can't be vendored, the system sans works for both roles;
keep the weights and the tracking.

### Print & long-form (books, PDF/EPUB)

For book, report, and print output the screen scale gives way to a print scale:

- **Page geometry.** Symmetric or golden-ratio margins; generous inner margin
  for binding. Single measure of **60–72 characters**. Body at ~11pt / 1.5.
- **Baseline grid.** Vertical rhythm on a consistent leading; headings snap to
  the grid.
- **Running heads & folios.** Author/title verso, chapter recto; folio (page
  number) in `label-caps` at the foot or outer corner. Suppress on chapter
  openers and blank versos.
- **Chapter openers.** Recto start, sinkage from the top, oversized
  `chapter-number`, optional small-caps first line.
- **Detailing.** Real small-caps, old-style figures, ligatures; hang punctuation
  on justified measures; control widows/orphans (min 2 lines); enable
  hyphenation for justified text.
- **Footnotes / marginalia** in `footnote` (8.5pt), separated by a short rule.
- **Front/back matter.** Half-title, title, copyright, dedication, epigraph,
  TOC; then back matter (acknowledgments, about, colophon).
- **Images & plates.** Full-measure or full-bleed; captions in `ui-sans` /
  small; figure numbering.
- **Color management.** Screen tokens are sRGB; for offset print convert to
  CMYK and expect the marker yellow to shift - proof it, or print it as a spot colour. Provide **bleed**
  (3mm) and trim marks for print PDFs. EPUB uses the screen tokens as-is.

## Layout & responsive

**Spacing** - 4px base: `xxs 2 · xs 4 · sm 8 · md 16 · lg 24 · xl 48 · section
64`. Group with space before rules.

**Grid & containers.** Content max is `content-max` (1100px); the web app uses 720px to write, 940px for a piece and its margin;
**reading surfaces cap at `reading-measure` (66ch)** and center. Desktop sidebar
and page inset use the `sidebar` and `page-inset` layout tokens.

**Breakpoints.**

| Viewport class | Width | Behavior |
|---|---|---|
| xs | < 640 | single column; sidebar → floating bottom **dock** of icons; controls stack |
| sm | 640–879 | one or two columns; sidebar is an icon rail |
| md | 880–1127 | full sidebar + main; grids up to two columns |
| lg | 1128–1439 | full sidebar; grids up to three columns |
| xl | ≥ 1440 | content caps; gutters absorb the rest |

The manifest values are min-width thresholds: `sm 640`, `md 880`, `lg 1128`,
and `xl 1440`. Use those names consistently in CSS and application code.

Reduce columns at each step - never reflow rows unpredictably. Reading measure
never exceeds 66ch regardless of width.

**Layering (z-index).** `base 0 · sticky 100 · dropdown 200 · overlay 300
(toasts) · scrim 400 · modal 401 · tooltip 500`. Never hand-pick z-index - use
the scale.

**Density.** Default is comfortable. An optional **compact** mode tightens
row padding and control heights for data-dense demos; it never changes type
sizes below legibility or targets below the a11y floor.

## Shape & radius

Soft and consistent: the bigger the surface, the bigger the radius, and a child
never has a larger radius than its parent.

| Scale | Value | Use |
|---|---|---|
| none | 0px | the reading column, print |
| xs | 9px | things inside controls: segmented thumb, menu options, tooltips |
| sm | 10px | buttons, inputs, selects, the brand tile |
| md | 16px | tiles, tables' containers, banners, menus |
| lg | 20px | the page sheet, the Write composer, dialogs |
| full | 9999px | switches, chips, status dots, progress |

## Elevation & depth

One shadow system, three levels:

- **Flat** - everything on the sheet: tiles are a fill, rows a hairline, no shadow.
- **`shadow-card`** - cards/composer that must read against any background: soft
  1px + hairline. Usually cards stay flat; elevation is for things that *float*.
- **`shadow-page`** - the one overlay shadow (layered, downward-weighted, no hard
  border), paired with `stroke-hair` (3% currentColor). Every dialog, menu,
  popover, tooltip, toast uses it.
- **Scrim** - `rgba(0,0,0,0.32)` light / `0.5` dark behind modal overlays.

## Motion

Quick and functional. Tokens: `fast 140ms` (controls), `base 240ms`, `slow
420ms` (overlays/views); easings `ease-out` / `ease-standard`.

- **Hover:** color transition `fast`. **Focus:** ring appears immediately (no
  animate-in).
- **Overlay enter/exit:** fade + subtle scale (0.98→1, `slow`; reverse faster).
- **View transitions:** fade and rise 10px once per view change; tabs and polls
  repaint silently.
- **Selection thumb:** the raised thumb of a segmented control or the sidebar
  *slides* from the old item to the new one (`slow`), so the eye follows the choice.
- **Theme change:** the whole page crossfades through one View Transition.
- **The authored moment:** a marker stroke draws itself behind one word of the headline
  when you arrive, then holds still. The Write wall shows page lines with a few marked
  passages, in the margins only.
- **Loader - the Caret:** a blinking `▍` at `motion.caret` (see Notifications).
- **Reduced motion:** collapse everything beyond a fade.

## Edges & borders

Edges are ink at low strength, never a separate gray. Four weights + the overlay hairline:

| Token | Use |
|---|---|
| `hairline` | dividers, row separators, section rules (the default line) |
| `border` | resting input/card borders |
| `border-strong` | hover/active edges, focus-adjacent |
| `focus-ring` | 2px ink (dark: marker) ring on `:focus-visible`, 1px offset |
| `stroke-hair` | the near-invisible 3% hairline on floating overlays |

Rules: prefer **whitespace over lines**; one hairline where a divider is truly
needed; never nest bordered boxes; tables use hairline row separators, no
column borders; the last row drops its border.

## Components

Each pattern exists once. Specify only states that apply; do not manufacture
meaningless states to complete a checklist.

| Primitive | Required states |
|---|---|
| Button | default · hover · active · focus · disabled · loading |
| Field | default · hover · focus · disabled · error · read-only |
| Select/menu | closed · open · focus · disabled · option-selected · error |
| Toggle/segmented | off/unselected · on/selected · hover · focus · disabled |
| Overlay | closed · entering · open · exiting |
| Async feedback | idle · loading · success · empty · error |

**Anatomy and behavior.** Every component specification records its parts,
keyboard interaction, accessible name/description, focus behavior, content
rules, and applicable states alongside its visual tokens. Native semantics are
preferred. Custom widgets follow the relevant ARIA Authoring Practices pattern
and receive automated keyboard tests.

### Buttons
- **Primary** - marker fill, ink text; hover → `mark-hover`; flat. One per view.
- **Destructive** - `error` fill, `on-error` text (never the marker).
- **Secondary** - `fill-quaternary` wash, ink text.
- **Ghost** - transparent, hover `fill-tertiary`.
- **Text / link** - links in prose are ink with a marker underline that turns to ink on hover.
- **Disabled** - `mark-disabled` (primary) / reduced opacity; `not-allowed`.
- **Loading** - the visible label may swap to the Caret, but the button retains
  its action name and exposes progress (for example, “Export, in progress”). The
  button stays sized and cannot be activated twice.
Icons inherit one size; never re-set per instance.

### Inputs, selects & forms
Shared control shape. Resting `border`; hover `border-strong`; focus full
`focus-ring` + 2px ring (immediate). Background uses the `field` token. Keep
native number spinners unless the product supplies equally discoverable and
keyboard-operable increment/decrement controls. Prefer native `<select>` for
simple forms. Use custom `.csel` only when search, rich options, or controlled
cross-platform rendering is a product requirement; it must implement the
combobox/listbox keyboard and ARIA contract. **Error state** below.

### SegmentedControl / Switch / SearchField
- **Segmented** - small mutually-exclusive sets; a raised `surface` thumb with ink
  text marks the selected segment. Too many to fit: it scrolls sideways. It may visually replace radio controls, but
  preserves an accessible radiogroup and arrow-key behavior.
- **Switch** - bare toggle, `full` radius, marker when on, with the knob moved across. It has a visible label
  or an equivalent accessible name and exposes `aria-checked`.
- **SearchField** - borderless, underline-on-focus, auto-width; never a boxed
  tile.

### Surfaces
- **Card (tile)** - `tile` fill, `md` radius, no outline or shadow. No
  card-in-card. Stat tiles lead with the number in the title face, label beneath.
- **ListRow** - flat, flush-left: label / description / action. Prefer spacing to
  dividers.
- **Code / CodeBlock** - JetBrains Mono; inline code 5% ink fill; blocks ride the
  editor surface. A code frame may carry three **window-control dots**, visible in both
  light and dark. **Wide code** (e.g. ASCII diagrams) **scrolls
  horizontally within its own frame - never clipped**, with a themed scrollbar.
- **ReadingView** - the hero prose surface: measure + reading spec + margin sources.

### Brand mark, Masthead & Loaders
- **BrandMark** - a drawn **pilcrow `¶`** in ink on a marker-yellow tile, identical in
  light and dark. The app, the favicon, the docs and the banner use the same path. No
  substitute logo.
- **TUI masthead** - a big gradient figlet wordmark (default face `ansi_shadow`), white
  running into the marker yellow (`ui.STOPS`), between two rules. On a wide terminal a
  GET STARTED column sits beside it; on a narrow one it stacks beneath, then collapses to
  a one-line wordmark. It prints on every launch. The gradient and the face are per
  theme, all at the same block scale, with a fallback chain when a face is missing.
  `/theme <name>` reprints it, so a theme previews without relaunching.
- **Loader - the Caret** - a blinking `▍` for view/content loading,
  optionally with a live word/token counter. “Loading…” is never shown visually,
  but an equivalent localized status is always available to assistive technology.
- **Loader - the live-run grid spinner** - the dashboard's "now running" activity
  indicator is a **3×3 grid of rounded cells**: a comet lights the 8-cell outer ring
  clockwise (staggered `animation-delay`s), trailing off to a dim tint, with no glow;
  the centre cell stays a dim core. It is shown only while something runs;
  reduced-motion = a static legible grid. Pure CSS.
- **Progress - units** - a run shows one segment per section/chapter: ink when
  committed, marker while it is being written.

## Overlays

All floating surfaces share `shadow-page` + `stroke-hair` + `lg` radius and the
layer scale. Taxonomy:

| Overlay | Trigger / behavior | Dismiss |
|---|---|---|
| **Modal / Dialog** | blocking; scrim behind; **focus-trapped** | Esc · optional scrim click · × icon |
| **Sheet** | edge-anchored panel (mobile nav, filters) | Esc · scrim · swipe |
| **Popover / Menu** | anchored to a control (`.csel`, actions) | outside click · Esc · select |
| **Tooltip** | hover/focus hint; ink fill, paper text | blur / mouseout |
| **Toast** | transient feedback (see Notifications) | auto-timeout · × |

Rules: use an × icon when a compact visual close control is appropriate, but give
it a localized accessible name such as “Close dialog.” Outside-click dismissal
is disabled for destructive confirmation, unsaved work, onboarding, and other
flows where accidental dismissal loses effort. Menus flip or shift near viewport
edges and remain reachable at 400% zoom.

## Notifications & feedback

- **Toast** - transient, bottom-right (above the dock on phones), ink fill with
  paper text + `shadow-page`; a check or warning icon tells success from error. Default timeout is 6s and error timeout 10s. Pause the
  timer on hover/focus; do not auto-dismiss a toast containing an action or
  information the user must retain. Provide an accessible close control and live
  announcement. Several stack; they never
  cover each other.
- **Banner** - persistent, in-flow, full-width: `info` / `success` / `warning` /
  `error`, using the corresponding `fill-*` token + icon + message + optional
  action. The manifest's resolved fills are equivalent to a 12% authoring tint;
  do not recompute them at runtime. No accent side-bar—stripes read as decoration.
  For state that must stay visible (quota, degraded mode).
- **Alert (inline)** - a compact banner scoped to a section or form.
- **Badge** - small count/label pill (`fill-quaternary` + ink).
- **Status dot** - 7px `full` dot: success/warning/error/accent (e.g. a live-run
  pulse). Always paired with a text label (color-not-sole-signal).
- **Progress** - thin ink bar on a faint track; indeterminate uses the Caret.
- **Empty / loading / skeleton** - `EmptyState` (centered, one guiding line);
  loading uses the Caret; skeletons are hairline-outlined blocks at `fill-tertiary`
  (no shimmer under reduced motion).

## Highlights & selection

- **Text selection** - ink on the marker, via `::selection`.
- **Selected item** - `fill-primary` marker stroke + ink text, or a raised thumb (nav item,
  list row, segmented segment, `.csel` option with a ✓).
- **Active row** - `fill-secondary`.
- **Hover** - `fill-tertiary` (never a heavy block).
- **Search / match highlight** - a marker stroke on the matched span;
  keep text contrast ≥ 4.5:1.
- **"New" / emphasis marker** - a small accent badge or dot, plus a label; never
  color alone.
- **Focus highlight** - the `focus-ring`, distinct from selection.

## Error states

Errors are explicit, calm, and never rely on color alone.

- **Field validation** - border → `error`, an **icon + helper message** in
  `error` beneath, linked with `aria-describedby`; on submit, focus the first
  invalid field and summarize errors at the top of the form.
- **Inline / section error** - an `alert` (error banner) scoped to the region
  with a retry action where relevant.
- **Toast error** - for async/action failures; error text, longer timeout,
  live-region announced.
- **Full-page / boundary error** - a canonical `ErrorState`: mark/icon, a plain
  title, one-sentence cause, and a primary recovery action. Same look for React
  error boundaries, boot failures, and empty-with-error.
- **Destructive confirm** - a modal with **type-to-confirm** for irreversible
  actions; the confirm button is `destructive`.
- **Copy** - say what happened and what to do next ("Couldn't reach the model -
  check your key and retry"), never a raw stack trace.

## Iconography

Inline SVGs, one set, no mixing libraries. 14px (0.875rem) standard / 12px
compact; 1.5px stroke; inherit `currentColor`. Editorial glyphs (pilcrow ¶,
caret ▍, em-dash -, section §) are typographic, set in the font; only the brand mark is drawn.
Icons that carry meaning get an accessible label; icons beside text are
`aria-hidden`. Terminal: Rich box-drawing + the caret motif (no emoji spinners).
**Heading anchor links** (the copy-link affordance) use a **muted** icon that
reveals on heading hover and turns **accent on hover** - never a loud, always-on
colored mark.

## Data visualization

- **Categorical** - use the mode-specific `cat-1`…`cat-6` values in the manifest;
  stop at 6, then group “other.” Every light and dark mark is ≥ 3:1 against its
  supported surface. Each series also gets a label/shape, not hue alone.
- **Sequential** - use a tested single-hue ramp. Any cell or mark required to
  understand the data must meet 3:1 against adjacent colors or receive a
  contrasting outline/direct label. Near-paper tints are decorative only.
- **Diverging** - `error` ↔ neutral ↔ `success` for signed values.
- **Contrast** - essential chart strokes/fills are ≥ 3:1 against their supported
  surface; axis and legend text use `text-tertiary` or stronger and meet normal
  text contrast.
- **Colorblind-safe** - for critical distinctions use the Okabe-Ito set (shipped
  as the `highcontrast` theme in the reference impl) and rely on shape + label.

## Imagery & brand

- **Brand mark** - the pilcrow `¶`. **Clear space** ≥ the pilcrow's cap height on
  all sides; **min size** 16px (favicon) / 20px (UI). Marker tile + ink glyph,
  constant across themes. Misuse: don't recolor per theme, don't add effects,
  don't substitute a mascot.
- **Favicon** - the same tile, `xs` radius.
- **Photography/illustration** (marketing/book) - full-measure or full-bleed;
  let imagery carry visual weight so type can stay quiet.

## Voice & microcopy

- **Case** - sentence case for UI text, buttons, and headings ("Propose angles",
  not "Propose Angles"). `label-caps` is the only uppercase, for tiny labels.
- **Buttons** - a verb ("Save", "Propose angles", "Export"), not "OK/Submit".
- **Errors** - plain, specific, actionable; no blame, no jargon, no stack traces.
- **Empty states** - one line of guidance + the primary action.
- **Numbers/dates** - tabular figures for aligned numerals; ISO or localized
  dates consistently; currency/units explicit.
- **Tone** - exact, plain, unfussy.

## Localization & RTL

- Use **logical properties** (`margin-inline`, `padding-block`, `start/end`), not
  left/right, so layouts mirror for RTL automatically.
- Mirror directional icons (chevrons, arrows) in RTL; never mirror the brand mark.
- Allow text to grow ~30% (German/Finnish) - don't fix widths to English.
- Provide non-Latin font fallbacks; the 66ch measure is Latin - adjust for
  scripts with different density (CJK ~ 40–45 characters).
- Keep number/date/currency formatting locale-aware.

## Theming

One identity, **recolored - never restructured**.

**Modes (web).** System · Light · Dark, independent of the theme palette.
- **System** follows the OS and uses the **editorial CSS tokens** (sheet
  `#ffffff` / `#16181c`). No JS recolor of editorial.
- **Light / Dark** pin mode. With **editorial**, colours still come only from
  CSS. With a **named theme**, the same surface ladder is kept; brand colour
  tints bg/sidebar lightly; body text stays ink or off-white (≥ 4.5:1).
- Preference is per-browser (`localStorage`), separate from engine `settings.theme`
  (palette name shared with the TUI).

`editorial` is the id of the default theme. It is kept from earlier versions so saved
settings still work.

**Named themes.** The shared catalog (TUI `ui.THEMES`, exposed as `/api/state`
`themes` including `stops`) recolors accents and soft surface tint only.
Structure, shape, type scale, and shadows do not change. Each theme may set a
display font. Body text must not follow a washed `parch`/`gold_hi` on dark
surfaces.

**Theming contract.** Body text ≥ 4.5:1 and essential UI ≥ 3:1 on every allowed
surface. Accents on named themes are contrast-fitted to surface. Editorial and
System must match the baked CSS tokens in `webui/static/index.html` — never
derive editorial colours from the TUI GOLD/PARCH map.

**Terminal (TUI).** The default skin is the marker yellow on the terminal's own
background, with slate for secondary text. Success, warning, error and data colors keep
their semantic roles. Switch with `/theme`. Terminal
adapters use resolved ANSI colors with tested fallback pairs; missing skin values
inherit the complete default semantic map. User skins live in
`~/.<app>/skins/` as YAML.

**CLI.** Inherits the active skin for styled output; plain when piped.

## Do's and Don'ts

- **Do** anchor on ink + one marker. Add a color only by extending the palette,
  and only for a semantic/categorical role.
- **Do** let type lead: a title face, one legible sans, mono data; respect the
  measure.
- **Do** use the radius scale; a child's radius never exceeds its parent's.
- **Do** use `shadow-page` + `stroke-hair` on every floating overlay; reference
  the z-index scale.
- **Do** reuse primitives; forking one is a regression.
- **Do** verify a new color/theme against the AA contrast table.
- **Don't** set yellow text on white, or use a second bright color beside the marker.
- **Don't** nest cards; group with whitespace + a hairline.
- **Don't** display a generic spinner or visual “Loading…” label—use the Caret;
  do expose a localized loading status to assistive technology.
- **Don't** signal state with color alone; pair an icon/label.
- **Don't** remove focus outlines; style them.
- **Don't** mark more than one word of a headline or one action per view. Reserve `text-tertiary` for short muted
  labels/placeholders rather than primary reading text; never use
  `text-quaternary` for information.
- **Don't** let a named theme change layout, shape, type, or shadows - colors
  only.
- **Don't** style chrome with a bare class selector (`.header`, `.card`) that can
  also match a component's own sub-parts (e.g. a code-frame's `.header`) - scope to
  the element (`header.header`), or you get doubled borders and stray fills.
- **Don't** size an icon in `em` next to large display type - it inherits the
  heading's font size and balloons. Use a fixed `rem` for anchor/inline icons.

## Governance & versioning

- **SemVer** the system using `major.minor.patch`. Breaking = renamed/removed
  token or changed semantic meaning. `schemaVersion` changes only when the
  manifest structure changes; `version` changes for design-system releases.
- **Changelog** every token addition, rename, and deprecation. During minor
  releases keep a deprecated alias for at least one minor cycle; a major release
  may remove aliases when it includes an explicit migration map.
- **Definition of done** for a component: applicable states specified, anatomy
  documented, AA verified, keyboard/focus/accessibility semantics tested, tokens
  only, RTL/zoom/reduced-motion covered, and visual regression fixtures added.
- **Single source of truth** - the YAML manifest is normative. Generated platform
  files are build artifacts and are never edited by hand. Prose and reference
  notes are reviewed for drift in the same pull request.

## Adopting this system in a new project

1. Run a platform adapter against the manifest; do not manually copy values.
   Resolve light/dark modes and references before emitting platform files.
2. Vendor **Bricolage Grotesque** and **Atkinson Hyperlegible Next** with their OFL
   texts (or accept the system-sans fallback); wire the mono stack.
3. Build the primitives once: Button, Input/Field, native Select plus `.csel`
   where justified, Overlay, Toast/Banner, Loader (Caret), BrandMark, ReadingView.
4. Set modes (System/Light/Dark); if adding a named theme, run the **theming
   contract** check.
5. Verify the complete contrast matrix, keyboard contracts, focus return, target
   sizes, zoom/reflow, RTL, reduced motion, and accessible loading states.
6. For print/book output, add the **Print & long-form** stylesheet.
7. Add token-reference validation, contrast tests, component accessibility tests,
   and light/dark visual regression pages to CI.

---

# Non-normative reference material

The appendices record product implementation status. They do not redefine core
tokens or grant exceptions silently; any divergence is listed as a known gap.

## Appendix A - Reference implementation: Writing Agent

Writing Agent (an autonomous writing system) implements this system across three
surfaces that share one identity: a **web dashboard** (pure-stdlib server + SPA),
an **interactive TUI** (Rich + prompt_toolkit), and a **one-shot CLI**.

- **Type:** Bricolage Grotesque and Atkinson Hyperlegible Next (SIL OFL), served from
  `/static/fonts/`; JetBrains Mono if installed for figures. Fully offline, with a system
  fallback.
- **Identity:** ink on cool white, one marker yellow; a page sheet on a grey wall, soft
  tiles, `shadow-page` overlays, the pilcrow tile, the Caret loader.
- **Web views:** three places, **Write · Library · Settings**, plus the page of one
  piece (Read · Sources · History). One dialog shell (`openModal`), one popover
  (`popAt`) for sources and menus, custom `.csel` dropdowns, themed scrollbars.
- **Reading page:** text column of 66ch with that section's sources in the margin
  (under the section below 1080px). Source numbers are small filled chips that never
  leave the word they follow. The edit pencil shows on hover or focus, and after a
  tap on touch screens. Edits open under the passage, never in a dialog.
- **Words:** say what happens to the piece, not what the engine calls it ("needs your
  decision", not "escalated"). Engine names appear only under Settings → Advanced.
- **Theming:** System / Light / Dark × named palette (`ui.THEMES`). Editorial and
  System use pure CSS tokens; other themes tint the same ladder. Matched to TUI
  palette names; web mode preference is browser-local.
- **TUI:** `GOLD #ffe32e`, `GOLD_HI #fff08a`, slate `#9aa6b5` and `STOPS` in `ui.py`.
- **Documentation site (Astro + Starlight, repo `writingagentdocs`):** the same tokens,
  fonts and mark through Starlight's CSS variables in `src/styles/custom.css`, with the
  fonts bundled. Screenshots are taken in light and dark and follow the reader's mode.

## Appendix B - Reference implementation audit & known gaps (2026-07-18)

**Fixed in the redesign:** justified rich selects use `.csel`; native scrollbars
are themed where supported; native `prompt()/confirm()` became `ConfirmModal`;
visual “Loading…” became the Caret while retaining an accessible status;
custom-select keyboard/ARIA, artifact copy affordances, horizontally scrollable
wide tables, and an accessible run badge were added. The normative palette now
uses solid text colors, ≥3:1 interactive borders, complete dark semantics, and
mode-specific categorical colors.

**Known gaps (accepted / documented):**
- **Control size** - dashboard controls are 36–42px tall, below the 44px preferred
  target (above the 24px floor).
- **Input borders** - resting field borders are softer than the 3:1 `border` token;
  `prefers-contrast: more` restores a full-strength edge.
- **Contrast automation** - baseline tokens are verified; the complete
  theme/surface/state matrix must still be enforced in CI.
- **SSE reconnect** is best-effort (no exponential backoff).

## Appendix C - Changelog and migration

### 4.0.0 - 2026-12-25

- **New identity: Highlighter.** Ink on cool white with a marker yellow replaces ink on
  warm paper with manuscript red. Why: the cream, serif and rust look was hard to tell
  apart from other AI products.
- **Changed meaning:** in light mode `accent` is now ink (text, links, rings). The colour
  moved to the new `mark`, `mark-hover`, `mark-stroke`, `mark-disabled` and `on-mark`.
- **Fonts:** Bricolage Grotesque and Atkinson Hyperlegible Next replace Fraunces and the
  system sans. `font.serif` is now `font.display`.
- **Brand mark:** a drawn pilcrow in ink on a yellow tile, the same everywhere.
- **Added** `citation`, `headline-mark`, `secondary`. **Removed** `brass`, `on-accent`,
  `accent-disabled` and the drop cap.
- The Write wall is page lines with marked passages, not an open book.

**Migration from version 3:** `accent` as a *fill* → `mark`; `on-accent` → `on-mark`;
`accent-disabled` → `mark-disabled`; `brass` → `secondary`; `font.serif` →
`font.display` for titles and `font.sans` for reading.

### 3.2.0 - 2026-12-25

- The dashboard has three places instead of six; the reading page, margin sources,
  source popover, in-place edit box and first-run form are new.
- Dark accent lifted from `#d8664c` to `#df735a`: it was 4.27:1 on the tile it is now
  read on.

### 3.1.0 - 2026-12-25

- **Sheet, wall, tiles.** Added `wall`, `tile` and `page-sheet`: the page is a rounded
  sheet on a tinted wall, and groups are filled tiles. This replaces the "square
  content surfaces" rule.
- **Radius scale** is now 9 / 10 / 16 / 20; **motion** 140 / 240 / 420ms.
- Dark `paper` is `night-900`, so the sheet lifts off the darker wall.
- Section labels, table heads and stat labels are sentence case at body size instead
  of tracked capitals.
- Named themes fit accent and status colors to 4.5:1 on the strongest tint they are
  read on (was 3:1 on the bare surface).
- Tiled booleans are switches; the live run shows one progress segment per unit; the
  live-run spinner lost its glow.

### 3.0.0 - 2026-07-18

- Replaced the ambiguous top-level token block with the normative
  `tokens.primitive`, `tokens.semantic`, and `tokens.component` schema.
- Added complete light/dark semantic colors, concrete cross-platform values,
  missing fill tokens, mode-specific data colors, layout dimensions, timeouts,
  typography roles, and component state tokens.
- Raised interactive borders and tertiary text to their required contrast floors.
- Clarified native/custom select policy, loading announcements, close-control
  naming, toast timing, target sizing, responsive ranges, and chart contrast.
- Made the pilcrow and manuscript-red interaction contracts consistent across
  web, TUI, CLI, documentation, and brand guidance.
- Marked reference implementation notes as non-normative and recorded remaining
  product migrations explicitly.

**Migration from version 2:** read former root paths through the new layers:
`colors.*` → `tokens.semantic.color.*`, `typography.*` →
`tokens.semantic.typography.*`, `rounded.*` → `tokens.semantic.radius.*`, and
`components.*` → `tokens.component.*`. Platform adapters resolve the requested
light/dark mode before emitting values. Removed CSS-only derived values must be
replaced with the resolved semantic values in this manifest.
