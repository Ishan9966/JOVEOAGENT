---
name: Talent Market Scout
description: An evidence-backed talent market brief, with the agent's run shown beside it as an audit trail.
colors:
  bg: "#ffffff"
  bg-chrome: "#f7f8fa"
  bg-subtle: "#f3f4f6"
  bg-muted: "#e5e7eb"
  border: "#e5e7eb"
  border-strong: "#d1d5db"
  text: "#111827"
  text-2: "#374151"
  text-3: "#4b5563"
  text-4: "#6b7280"
  accent: "#5b5bd6"
  accent-hover: "#4f4fc9"
  accent-press: "#4545b8"
  accent-text: "#4040b0"
  accent-subtle: "#f0f0fe"
  accent-subtle-2: "#e2e2fc"
  accent-border: "#c5c5f5"
  on-accent: "#ffffff"
  on-status: "#ffffff"
  focus-ring: "#8d8deb"
  data-1: "#3e3ebd"
  data-2: "#7272e0"
  data-3: "#a8a8ef"
  data-4: "#d4d4f7"
  good: "#15803d"
  good-text: "#166534"
  good-bg: "#ecfdf3"
  good-border: "#bbf0cf"
  warn: "#b45309"
  warn-text: "#92400e"
  warn-bg: "#fff8eb"
  warn-border: "#fbdba7"
  bad: "#c2262d"
  bad-text: "#9f1c22"
  bad-bg: "#fef1f1"
  bad-border: "#f8c9cb"
typography:
  display:
    fontFamily: "Inter Variable, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "-0.025em"
  figure:
    fontFamily: "Inter Variable, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1.375rem"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.02em"
    fontFeature: "'tnum'"
  title:
    fontFamily: "Inter Variable, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 600
    lineHeight: 1.5
    letterSpacing: "-0.01em"
  body-lg:
    fontFamily: "Inter Variable, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.65
  body:
    fontFamily: "Inter Variable, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "'cv11', 'ss01'"
  label:
    fontFamily: "Inter Variable, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 500
    lineHeight: 1.45
  caption:
    fontFamily: "Inter Variable, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 500
    lineHeight: 1.5
rounded:
  sm: "6px"
  default: "8px"
  lg: "12px"
  pill: "999px"
spacing:
  s-1: "4px"
  s-2: "8px"
  s-3: "12px"
  s-4: "16px"
  s-5: "20px"
  s-6: "24px"
  s-8: "32px"
  s-10: "40px"
  s-12: "48px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    typography: "{typography.body}"
    rounded: "{rounded.default}"
    padding: "0 14px"
    height: "34px"
  button-primary-hover:
    backgroundColor: "{colors.accent-hover}"
  button-primary-active:
    backgroundColor: "{colors.accent-press}"
  button-secondary:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.text}"
    rounded: "{rounded.default}"
    padding: "0 14px"
    height: "34px"
  button-secondary-hover:
    backgroundColor: "{colors.bg-subtle}"
  button-secondary-active:
    backgroundColor: "{colors.bg-muted}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.text-2}"
    rounded: "{rounded.default}"
    padding: "0 14px"
    height: "34px"
  button-ghost-hover:
    backgroundColor: "{colors.bg-subtle}"
    textColor: "{colors.text}"
  button-sm:
    typography: "{typography.label}"
    padding: "0 10px"
    height: "30px"
  input-field:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.text}"
    rounded: "{rounded.default}"
    padding: "0 12px"
    height: "36px"
  composer:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
    padding: "16px 16px 8px"
  nav-item:
    backgroundColor: "transparent"
    textColor: "{colors.text-2}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "0 8px"
    height: "32px"
  nav-item-hover:
    backgroundColor: "{colors.bg-muted}"
    textColor: "{colors.text}"
  nav-item-active:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.text}"
  badge-neutral:
    backgroundColor: "{colors.bg-subtle}"
    textColor: "{colors.text-2}"
    typography: "{typography.caption}"
    rounded: "{rounded.pill}"
    padding: "0 8px"
    height: "22px"
  badge-accent:
    backgroundColor: "{colors.accent-subtle}"
    textColor: "{colors.accent-text}"
    rounded: "{rounded.pill}"
  badge-good:
    backgroundColor: "{colors.good-bg}"
    textColor: "{colors.good-text}"
    rounded: "{rounded.pill}"
  badge-warn:
    backgroundColor: "{colors.warn-bg}"
    textColor: "{colors.warn-text}"
    rounded: "{rounded.pill}"
  badge-bad:
    backgroundColor: "{colors.bad-bg}"
    textColor: "{colors.bad-text}"
    rounded: "{rounded.pill}"
  pick:
    backgroundColor: "{colors.bg}"
    textColor: "{colors.text-2}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "0 10px"
    height: "28px"
  pick-on:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
  tag:
    backgroundColor: "{colors.accent-subtle}"
    textColor: "{colors.accent-text}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "0 10px"
    height: "26px"
  panel:
    backgroundColor: "{colors.bg}"
    rounded: "{rounded.lg}"
    padding: "20px"
  step-marker-done:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.pill}"
    size: "20px"
  step-marker-waiting:
    backgroundColor: "{colors.warn}"
    textColor: "{colors.on-status}"
    rounded: "{rounded.pill}"
    size: "20px"
  step-badge:
    backgroundColor: "{colors.accent-subtle}"
    textColor: "{colors.accent-text}"
    typography: "{typography.caption}"
    rounded: "{rounded.pill}"
    padding: "0 7px"
    height: "20px"
---

# Design System: Talent Market Scout

## Overview

**Creative North Star: "The Audited Brief"**

The brief is the document; the agent's run is its audit trail, standing beside it as a stage stepper. Everything in the system serves that pairing. The work surface is plain white paper for the deliverable, framed by cool-gray chrome (the sidebar, the run panel, the head of a pause form) for everything that explains how the deliverable was made. It is the category standard for professional B2B software at full fidelity, held to the bar set by Linear, Stripe Dashboard and Attio: dense enough to read the outlook, pay band and lead skills in seconds, calm enough to forward to a client unedited.

Hierarchy comes from one typeface at a handful of sizes and two weights, from hairlines, and from a single indigo that marks only what you can act on, what is selected, and what is data. Green, amber and red exist only to say how the market or the evidence stands, and never speak without an icon and a word beside them. Depth is almost absent: surfaces are flat and divided by 1px rules, and real shadow is reserved for things that float above the page.

The system is a deliberate rejection of the "AI-native" look the previous build carried: no warm cream or sand grounds, no moss or novelty accents, no decorative mono eyebrows, and no pastel card-per-stat dashboard. Light and dark themes are both first-class and follow the operating system.

**Key Characteristics:**
- White document surface, cool-gray chrome, 1px hairlines.
- Inter Variable as the only family; tabular numerals on every figure.
- One indigo accent for action, selection, focus and chart marks.
- Status colour only for outlook, confidence and run state, always with icon and label.
- Tables and divided panels over separate cards.
- 150 to 200ms state transitions; nothing decorative moves.

## Colors

A cool neutral gray scale carries almost every pixel; one restrained indigo and a three-tone status set do all the signalling.

### Primary
- **Working Indigo** (`accent`): the primary button, the checked switch, a selected answer pick, the done stage marker, the focus-within border on inputs and the composer, the input caret. It is the only saturated colour that appears without a status meaning.
- **Indigo Hover / Press** (`accent-hover`, `accent-press`): stepped darker fills for primary controls under the pointer and on press.
- **Indigo Ink** (`accent-text`): links, link-buttons ("Show as table", evidence toggles), accent badges, skill tags and answered-question lines in the activity log. Darker than the fill so text clears AA on white and on its tint.
- **Indigo Wash** (`accent-subtle`, `accent-subtle-2`): tint fills for tags, the stepper's attempt badge and accent badges; `accent-subtle-2` doubles as the 3px focus halo around fields and as the text-selection colour.
- **Indigo Rule** (`accent-border`): borders on accent badges and the stepper's connector line once a stage is done or skipped.
- **Focus Ring** (`focus-ring`): the outer ring of the two-ring keyboard focus (2px of page colour, then 2px of this).

### Data
- **Data Indigo 1 to 4** (`data-1` darkest to `data-4` lightest): the sequential indigo ramp for charts. `data-1` marks the salary median and the hovered bar; `data-2` is the default bar fill; `data-3` is the salary middle-50% band; `data-1..4` segment the freshness bar from newest to oldest. Charts never introduce another hue.

### Status
- **Signal Green** (`good`, `good-text`, `good-bg`, `good-border`): Favourable outlook, High confidence, Complete run, live API dot.
- **Caution Amber** (`warn`, `warn-text`, `warn-bg`, `warn-border`): Competitive outlook, Medium confidence, a paused run ("Needs your input"), the waiting stage marker and the pause-form icon.
- **Alert Red** (`bad`, `bad-text`, `bad-bg`, `bad-border`): Hard to fill outlook, Low confidence, failed run or stage, error alerts.
Each family has a solid (icons, dots, markers), a dark ink (text), a pale fill and a border, used together as one set.

### Neutral
- **Paper** (`bg`): the document column, the top bar, buttons, inputs, panels and menus.
- **Cool Chrome** (`bg-chrome`): the sidebar, the run panel, the head strip of a pause form, and funnel chips in Methodology.
- **Mist** (`bg-subtle`): hover fill for secondary buttons, ghost buttons, menu items, picks and example cards; resting fill for neutral badges.
- **Fog** (`bg-muted`): pressed fill, chart tracks, skipped stage markers, count pills, nav-item hover on the chrome.
- **Hairline** (`border`) and **Strong Hairline** (`border-strong`): every divider and container edge uses `border`; control outlines (secondary buttons, inputs, picks, the composer, pending stage markers) use `border-strong`.
- **Ink 1 to 4** (`text`, `text-2`, `text-3`, `text-4`): headings and values; body and control text; secondary text, labels and meta; placeholders, timestamps, chart scale and shares. `text-4` is the floor, kept at 4.6:1 or better on Paper and Cool Chrome.

In dark mode every token above keeps its role and swaps value (Paper becomes near-black, Cool Chrome a raised zinc, the indigo lightens for contrast and the data ramp inverts so `data-1` stays the most prominent mark). The dark values live in the sidecar.

### Named Rules
**The Reserved Indigo Rule.** Indigo means "act here, this is selected, or this is data." It never tints a heading, a background area or a decoration. If a view has two indigo-filled actions, one of them is wrong (a selected answer pick is selection, not action).

**The Never-Alone Rule.** Green, amber and red appear only for hiring outlook, confidence and run state, and always beside an icon and a text label ("Competitive", "Medium confidence", "Needs your input"). Colour is the third signal, never the first.

**The Paper-and-Chrome Rule.** The deliverable sits on white; the machinery that explains it sits on cool gray. A new surface chooses one by asking whether it is part of the brief or part of the audit trail.

## Typography

**Display Font:** Inter Variable (with ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif)
**Body Font:** Inter Variable (same stack)
**Label/Mono Font:** none; there is no second family.

**Character:** One neutral, highly legible grotesque doing every job, tuned with Inter's single-storey `a` (`cv11`) and open-digit (`ss01`) alternates and slight negative tracking on large sizes. Simple by the user's own instruction; hierarchy is size and weight, never a novelty face.

### Hierarchy
- **Display** (600, 28px, 1.2, -0.025em, balanced wrap): the brief's role title and the composer question "What role are you hiring for?". One per view.
- **Figure** (600, 22px, 1.3, -0.02em, tabular): the four key figures (postings, median pay, disclose pay, freshness).
- **Title** (600, 17px, -0.01em): section headings in the brief, pause-form headings, the recommended job title, empty and error state headings. The composer textarea also runs at 17px, weight 400, line-height 1.5.
- **Body Large** (400, 15px, 1.65): the summary prose and insight statements, capped at 70 to 72ch; the composer subline at 15px/1.5.
- **Body** (400, 14px, 1.5): the base size for the app, buttons, field labels (at 500), the top-bar title and run-panel heading (at 600).
- **Label** (500 or 400, 13px, 1.45): small buttons, nav items, picks, tags, stage details, insight meta, table cells and headers, legend labels, section notes.
- **Caption** (500, 12px): badges, the attempt badge, count pills, the sidebar's "Briefs" heading, chart scale ticks, field help, tooltips. Sentence case always.

### Named Rules
**The One Family Rule.** Inter Variable is the only typeface, with no monospace and no display face. Weight stops at 600; nothing is bold for decoration.

**The Tabular Figures Rule.** Every number a reader might compare (figures, salary legend, table numeric columns, elapsed time, log timestamps, counts) is set in tabular numerals and right-aligned in tables.

**The Sentence Case Rule.** Section labels, badges and table headers are sentence case in Ink 3 at normal tracking. Uppercase tracked labels do not exist in this system.

## Layout

A three-column application frame on a 4px spacing grid (`s-1` to `s-12`).

- **Frame:** a fixed 248px sidebar on Cool Chrome, a fluid main column, and while a run exists a fixed 320px run panel on the right, also on Cool Chrome. A 52px top bar spans the main column with the brief title on the left and export actions on the right. The frame fills the viewport; only the document column and the run panel scroll.
- **Document column:** content capped at 800px and centred, with 32px top, 40px side and 48px bottom padding. Brief sections stack with a 32px gap; inside a section, heading and content sit 12px apart.
- **Composer (idle):** a 600px centred column starting 12vh from the top: display question, subline, the composer box, a provenance note, then a two-column grid of example cards (8px gap).
- **Density:** controls are 28 to 36px tall; list rows 28 to 32px; panel padding 16 to 20px; table cells 8px by 12px.
- **At 1180px and below:** the run panel moves above the document as a full-width strip and the stepper turns horizontal, with only the active, waiting or failed stage showing its detail line.
- **At 860px and below:** the sidebar becomes a 280px off-canvas drawer behind a menu button and a scrim; the stepper becomes a 3-by-2 grid with the attempt badge shortened to "2 of 3"; key figures go 2-by-2; recommendations, splits, field rows and examples collapse to one column; the export buttons collapse into a single "Export" disclosure menu.
- **Print:** chrome, top bar and run panel are removed and the brief prints as a document with sections kept whole.

## Elevation & Depth

The system is flat. Depth is conveyed by the Paper/Chrome tonal split and 1px hairlines, not by shadow. Resting controls carry only a 1px contact shadow so they read as pressable; real shadow is reserved for elements that float above the page.

### Shadow Vocabulary
- **Contact** (`box-shadow: 0 1px 2px rgba(17, 24, 39, 0.05)`): primary and secondary buttons, form inputs, the active nav item (paired with a 1px Hairline ring). The primary button adds `inset 0 1px 0 rgba(255,255,255,0.12)` as a faint top edge.
- **Float** (`box-shadow: 0 16px 40px -8px rgba(17, 24, 39, 0.16), 0 4px 10px -4px rgba(17, 24, 39, 0.08)`): the export menu, chart tooltips and the open mobile drawer. Nothing else.
- **Focus** (`box-shadow: 0 0 0 2px <page>, 0 0 0 4px <focus-ring>`): keyboard focus on every interactive element; fields and the composer instead shift their border to Working Indigo with a 3px Indigo Wash halo.

### Named Rules
**The Hairline-First Rule.** Separate with a 1px Hairline before reaching for a fill change, and with a fill change before reaching for a shadow. Panels, figures, insights, tables and the stepper are all built from rules.

**The Only-What-Floats Rule.** A large shadow means the element is above the page and will go away (menu, tooltip, drawer). A resting surface never wears one.

## Shapes

Gently rounded, small-radius geometry with clear edges. Four steps only: 6px (`sm`) for small controls inside other surfaces (nav items, picks, tags, menu items, tooltips, skeleton lines); 8px (`default`) for buttons, inputs, example cards, alerts, funnel chips and the menu; 12px (`lg`) for every containing panel (composer, pause form, outlook banner, figures strip, insights list, recommendation and methodology panels); and fully round (`pill`) for badges, count pills, the switch and stage markers. Borders are always 1px (1.5px on stage markers). Chart marks use 3 to 4px radii and stay flat-ended on the baseline side. Adjacent buttons in a group share edges with inner corners squared.

## Components

### Buttons
Quiet, compact and confident; one primary per view.
- **Shape:** gently rounded (8px), 34px tall, 14px side padding, 6px icon gap, weight 500.
- **Primary:** Working Indigo fill, white text, Contact shadow plus inner top highlight. Used for "Generate brief" and the confirming action of a pause form.
- **Hover / Active:** fill steps to Indigo Hover, then Indigo Press, over 150ms. Disabled drops to 50% opacity.
- **Secondary:** Paper fill, Strong Hairline border, Ink 1 text, Contact shadow; hover Mist, press Fog. "New brief", "Copy Markdown", the Markdown / JSON group, "Run again". When it marks the current page its border and text go Indigo.
- **Ghost:** transparent with Ink 2 text, Mist on hover; used for "Skip" alongside a pause-form primary.
- **Small:** 30px tall, 10px padding, 13px text (top-bar export actions).
- **Link button:** Indigo Ink, 13px, 500, underline on hover; for in-content toggles such as "Show as table" and evidence disclosure.
- **Icon button:** 32px square, transparent, Ink 3, Mist on hover.

### Badges
- **Style:** 22px pill, 1px border, 12px weight 500, optional 12 to 14px leading icon.
- **Tones:** neutral (Mist on Hairline, e.g. "Synthetic demo data"), accent ("Running"), good, warn, bad. Confidence badges always pair a signal-strength icon with "High / Medium / Low confidence".

### Chips: answer picks and skill tags
- **Pick (selectable):** 28px, 6px radius, Strong Hairline outline on Paper, Ink 2 text; selected fills Working Indigo with white text. Used for suggested answers in a clarifying pause.
- **Tag (static):** 26px, 6px radius, Indigo Wash fill, Indigo Ink text, no border. Used for lead skills.

### Cards / Containers
- **Corner Style:** 12px.
- **Background:** Paper; a pause form's head strip is Cool Chrome.
- **Shadow Strategy:** none at rest (see Elevation & Depth).
- **Border:** 1px Hairline.
- **Internal Padding:** 16 to 24px; divided containers (figures, insights, recommendations, disclosures) split into cells with internal 1px rules instead of gaps.
- **Example cards:** the one card-like element, an 8px-radius button with a 500-weight first line and a muted second line, in an equal two-column grid.

### Inputs / Fields
- **Style:** 36px tall, 8px radius, Strong Hairline border on Paper, Contact shadow, 12px side padding; label above at 14px/500, help below at 12px Ink 3. The sidebar's compact profile field is 28px with a 6px radius.
- **Hover:** border darkens to Ink 4.
- **Focus:** border becomes Working Indigo with a 3px Indigo Wash halo, 150ms.
- **Disabled:** Ink 3 text on Mist.
- **Composer:** the large request box, a 12px-radius container holding a borderless 17px textarea over a bar with the plan-review switch and the primary button; it takes the same Indigo border and halo on focus-within.
- **Switch:** 28 by 16px pill track in Strong Hairline, Working Indigo when on, 12px white thumb sliding over 180ms.

### Navigation
- **Sidebar:** Cool Chrome with a right Hairline. Brand mark (a 22px indigo rounded square with a white trend line) and "Scout" at 15px/600, then the full-width "New brief" secondary button, a "Briefs" caption, and the session's briefs as 32px rows with a 15px status icon (spinner, amber pause, red alert, muted check) and an ellipsised label.
- **States:** hover fills Fog; the active row lifts to a Paper fill with Contact shadow and Hairline ring at weight 500.
- **Footer:** above a Hairline, the profile field, a one-line note of remembered preferences, and an API status line with a 7px status dot plus text.
- **Mobile:** an off-canvas drawer opened from the top bar's menu button, sliding in over 220ms with a scrim and Float shadow.

### Stage Stepper (signature)
The audit trail made visible. Six stages (Understand, Clarify, Plan, Search, Analyse, Write) in a vertical list joined by a 1px connector.
- **Markers:** 20px circles with a 1.5px border. Pending is a Strong Hairline ring on Paper; active is an Indigo ring with a spinner; done is solid Working Indigo with a white check; skipped is Fog with a dash; waiting is solid Caution Amber with a pause glyph in `on-status` and a 4px amber-wash halo; failed is solid Alert Red with an `on-status` glyph. `on-status` is white in light mode and near-black (#111113) in dark mode, where the amber and red solids lighten too far for a white glyph to hold 3:1. Marker colour changes ease over 200ms.
- **Connector:** Strong Hairline, turning Indigo Rule once the stage above is done or skipped.
- **Text:** stage name at 14px/500 (pending drops to Ink 3, 400), detail line at 13px Ink 3. A waiting stage's detail reads in amber ink at 500 ("Needs your answer", "Waiting for your approval").
- **Broadening:** the Search stage carries an Indigo Wash pill reading "Attempt N of 3".
- **Run header:** "Agent run" with a status badge (Running, Needs your input, Complete, Failed) and tabular elapsed time; below, a collapsible activity log with a count pill and tabular timestamps, open while the run is live.

### Outlook Banner
A 12px-radius banner in the status family's pale fill and border, led by the status icon (check circle, triangle, octagon) at 20px, reading "Hiring outlook: **Competitive**" with the reason beneath in Ink 2.

### Charts
Indigo-only and hairline-quiet: a salary range plot (Fog track, `data-3` middle-50% band, `data-1` median tick, each ringed in page colour), horizontal bar lists in `data-2` that darken to `data-1` on row hover with a dark tooltip, and a segmented freshness bar. Every chart has a "Show as table" link-button fallback and a labelled legend with tabular values.

## Do's and Don'ts

### Do:
- **Do** put the deliverable on Paper (`bg`) and the explanatory machinery (sidebar, run panel, pause head) on Cool Chrome (`bg-chrome`).
- **Do** keep Working Indigo (`accent`) to one primary action per view, plus selection, focus and chart marks.
- **Do** pair every green, amber or red with an icon and a text label.
- **Do** set every comparable number in tabular numerals and right-align numeric table columns.
- **Do** group related figures in one 12px-radius container divided by 1px Hairlines rather than separate cards.
- **Do** keep transitions to 150 to 200ms on colour, border and shadow with `cubic-bezier(0.16, 1, 0.3, 1)`, and honour reduced motion.
- **Do** use the two-ring focus (`0 0 0 2px <page>, 0 0 0 4px <focus-ring>`) on every interactive element.
- **Do** give every chart a table fallback and a labelled legend.

### Don't:
- **Don't** use warm cream or sand grounds, moss or novelty accents, or decorative mono eyebrows (PRODUCT.md brand commitment).
- **Don't** introduce a second typeface, a monospace face, or weights above 600.
- **Don't** write uppercase, letter-spaced section labels; labels are sentence case in Ink 3.
- **Don't** build a dashboard of pastel cards, one per statistic.
- **Don't** add a second accent hue or use status colours for decoration, branding or emphasis.
- **Don't** put the Float shadow on a resting surface, or any shadow heavier than Contact on a control.
- **Don't** fill surfaces or buttons with gradients; the only gradient is the neutral skeleton shimmer while a brief loads.
- **Don't** animate anything that is not a state change, beyond the running spinner and the loading shimmer.
