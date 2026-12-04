---
name: afterglow-design
description: Build UI in Afterglow, Hà's own dark design system — near-black carved chrome, one violet primary action, stacked micro-shadows, carved grooves, glass only where things float, Inter + Lucide (stroke 1.5), and a node-based workflow canvas with gradient edges. Use this skill whenever the user asks to design, build, restyle or review any screen, dashboard, admin/internal tool, list/table page, sidebar app shell, settings page, or workflow/automation/agent-pipeline editor and mentions Afterglow, "design system của tao", "style của tao", "theo design kia", dark tool UI, or a node canvas — and for UI work on his own products (AI Factory, GMRAG, HRM Grag, internal dashboards) even if the system isn't named. Covers plain HTML / claude.ai artifacts and React / Next.js.
---

# Afterglow

A dark, single-theme system for tools people build in: dashboards, lists, and above all a
node-based workflow canvas. The chrome is near-black and carved; the only saturated colour is
one violet action per view and the accents of the things being built.

This skill ships the real system, not a description of it:

| file | what it is | when to open |
|---|---|---|
| `assets/tokens.css` | every token as a CSS variable | always linked, never retyped |
| `assets/bundle.css` | all `ag-*` component classes, motion, reduced-motion | always linked |
| `assets/bundle.js` | `window.Afterglow`: `icons()`, `nav()`, `tabs()`, `nodeHTML()`, `route()`, `workflow()` | HTML pages only |
| `assets/starter.html` | app shell: rail + frame + header + groove + page header + filters + table | start every HTML page from it |
| `assets/tokens.json` | source of truth for tokens (name, value, usage) | only if generating tokens elsewhere |
| `references/brand-book.md` | the full brand book: principles, colour roles, type, depth, motion, states | read before your first screen in a session |
| `references/tokens.md` | every token with value and usage note | when picking a colour/space/shadow by role |
| `references/components.md` | spec for all 13 components (anatomy, states, rules) | before using a component the first time |
| `references/examples/<Name>.html` | working markup per component (+ Cover, Motion) | copy markup from here |
| `references/react-nextjs.md` | wiring, lucide-react, Tailwind bridge, component sketches, canvas port | any React / Next.js work |
| `scripts/inline.py` | inlines tokens.css + bundle.css + bundle.js into one HTML file | single-file artifacts |

## Why it looks the way it does (keep these, or it stops being Afterglow)

1. **Colour belongs to the work.** Grounds, panels, controls are greys `bg-app` → `bg-canvas` →
   `surface-100` → `surface-200` → `raised` → `raised-top`. Saturated colour appears in exactly two
   places: the single `primary` (#5016ff) action of a view, and node accents on the canvas. A second
   violet button, a coloured card background or a gradient hero breaks the whole idea.
2. **Depth is stacked, not blurred.** Raised things get a stack of small drop shadows plus a 4% white
   inner rim (`--shadow-button`, `--shadow-raised`, `--shadow-panel`, `--shadow-menu`). Separations are
   carved grooves (`ag-groove` between header/tabs/content, `ag-rule` inside panels), never grey borders.
3. **Text is pressed in.** Control labels carry `text-shadow: 0 -1px .25px rgba(0,0,0,.32)`; status text
   glows instead (badges).
4. **Ink is white at fixed alphas**: `ink`, `ink-90`, `ink-80`, `ink-60`, `ink-50`, `ink-40`, `ink-32`,
   `ink-30`. Pick by role (see brand book), never invent a new grey.
5. **Things travel, states fade.** Movement `ease-smooth-in-out`; colour/opacity/shadow
   `ease-power3-in-out`; arrivals `ease-power3-out`. Durations 100/150/200/300/400/900 by token.
   Collapse with `grid-template-rows: 0fr → 1fr`, never by animating height. Hover never moves things.
6. **Glass only where something floats**: nodes 16px, menus 10px, canvas pills 4px, scrim 3px. Nowhere else.
7. **State lives in ARIA/data attributes** (`aria-current`, `aria-selected`, `aria-pressed`,
   `data-state`, `data-open`, `data-run`, `data-busy`). CSS reads them; set the attribute, not a class.
8. **No emoji anywhere in the UI** — names, badges, empty states included. Lucide icons only, outline,
   stroke 1.5, 18px (16 dense, 20 brand slot), `currentColor`. One icon library, no filled sets.
9. **Spacing is deliberately odd**: 2, 4, 6, 8, 10, 12, 14, 16, 20, 32, 40. Button padding 6/8, panel
   padding 18/20. Copy them; snapping to an 8-grid flattens the craft.
10. **Radii nest**: inner always smaller than outer (track 9 → tab 2; node 12 → body 10; menus 16;
    canvas pills full).

## Setup

**HTML / claude.ai artifact**
1. Copy `assets/starter.html` and build inside its `.page` (or replace the frame content with a canvas).
2. Keep these in `<head>`: `tokens.css`, `bundle.css`, Lucide pinned
   `https://cdn.jsdelivr.net/npm/lucide@0.460.0/dist/umd/lucide.min.js`, then `bundle.js`.
3. Body is `class="ag-root"`. Write icons as `<i data-lucide="name"></i>`, then call `Afterglow.icons()`
   after any markup you inject.
4. For a single-file deliverable run `python scripts/inline.py page.html -o out.html` (it swaps the
   three local tags for inline code; Lucide stays on the CDN).
5. `bundle.css` has no `.sr-only`; the starter defines one — keep it if you use visually hidden labels.

**React / Next.js**: read `references/react-nextjs.md`. Short version: import `tokens.css` +
`bundle.css` in `app/layout.tsx`, `<body className="ag-root">`, render the same `ag-*` markup as JSX,
icons from `lucide-react` with `strokeWidth={1.5}`. Don't port the styles into Tailwind utilities.

**Reminder to pass on to coding agents** (Claude Code etc.): no emoji in UI — icons only (Lucide React).

## Building a screen

1. Decide the view's ONE primary action. Everything else is secondary/ghost.
2. Pick the frame: list page (starter as-is), editor (header + groove + `ag-tabs` + groove + canvas),
   settings (page head + sections 40px apart).
3. Reach for existing components first (list below). Open `references/components.md` for the one you
   use and copy its markup from `references/examples/`. Only build something new when nothing fits —
   then compose it from tokens (surface, shadow stack, inner rim, groove) so it reads as the same family.
4. Copy: Title Case on buttons/tabs/nav ("Run once", "Create New"), sentence case for descriptions,
   verb-first actions, one-line descriptions, numbers bright + units dim (`ag-num` + `ag-unit`).
5. Check the list at the bottom before handing it over.

### Components (class roots)

- **Button** `ag-btn ag-btn--primary|secondary|ghost|raised|square` (+`--lg` 40px). Icon-only → `aria-label`.
  Busy: `data-busy` + `ag-spinner` inside `ag-btn__icon-slot`.
- **Badge** `ag-badge--draft|running|paused|upgrade`; canvas **Pill** `ag-pill ag-accent-<kind>`, `ag-pill--if`.
- **SearchInput** `label.ag-field` > icon first > `input.ag-input` (`--lg` for mobile).
- **SegmentedTabs** `ag-tabs` > `ag-tab` with ghost/label/active spans; `Afterglow.tabs(list)`.
- **SidebarNav** `ag-rail` (`data-open`) > `ag-nav` with ONE `ag-nav__indicator`, `--nav-index`; `Afterglow.nav(ul)`.
- **AppHeader** `ag-frame` > `ag-header` (start/center/end) + `ag-groove`; crumbs `ag-crumbs`.
- **PageHeader** `ag-page-head` with `ag-icon-tile`, `ag-page-title`, `ag-page-desc`.
- **DataTable** `ag-table-wrap` > `ag-table` (`--cols`) > `ag-table__row` / `ag-cell`; whole row clickable.
- **ProfileMenu** `ag-scrim` + `ag-menu` (glass, `data-state`); scrim only for context-changing menus.
- **ActionsPanel** `ag-panel` + `ag-palette-item ag-accent-<kind>` on the canvas.
- **WorkflowCanvas / Node / Edge** `ag-canvas` > `ag-world`; build with
  `Afterglow.workflow(worldEl, {nodes, edges, branches})` → `{run(), reset()}`.

### Workflow canvas specifics

- Node kinds and accents: trigger violet `zap`, email sky `mail`, update green `refresh-cw`, webhook amber
  `webhook`, wait pink `circle-dashed`, delay coral `timer`, branch mint `git-branch`, enroll blue
  `user-plus`. Each accent has a dark `-body` partner. Accents are read at 10–20% as fills, 100% only as
  text/icon/handle/edge stop. New kinds get a new accent + `-body` pair in the same pastel-bright family.
- Edges are 2px with a per-edge user-space gradient source-accent → target-accent at 40% (70% hover,
  100% after a run). Branch stubs fade to white and end in a white open endpoint with TRUE/FALSE pills.
- Nodes 400px wide, stacked ~225px apart down the centre; plane is `bg-canvas` + dot grid scaling with zoom.
- Run: node `data-run="active"` (ping) → `done` → white 4-on-8 dashes stream down the edge → edge lit → next.

## Accessibility you can't skip

- `ink-32` / `ink-30` are ~2.9:1: icons or with a brighter neighbour only, never running text. Collapsed
  rail items need `aria-label` + tooltip.
- `violet-ink` is ~4.1:1 on `surface-100`: keep it at 12px/550 or larger.
- Status always says the word; colour is never alone.
- Focus: 2px violet ring at 60% (rows/list items: 1px inset violet ring; inputs: `--shadow-focus-input`).
  Never remove it.
- `prefers-reduced-motion` is handled in `bundle.css`; any extra JS animation must respect it too.

## Before handing over — check

- [ ] Exactly one `primary` button in the view.
- [ ] No hex/rgba typed by hand where a token exists; no new greys.
- [ ] No grey `border:` used as a separator — grooves/rules/shadow stacks instead.
- [ ] Zero emoji. Every icon is Lucide at stroke 1.5.
- [ ] Icon-only buttons have `aria-label`; status badges have words.
- [ ] State expressed through ARIA/data attributes, not ad-hoc classes.
- [ ] Mobile: rail hidden or collapsed, 16px gutters, tables scroll horizontally with a `min-width`,
      no page-level horizontal scroll.
- [ ] No AI-template tropes: blue-purple gradient heroes, emoji cards, left-border accent cards,
      glassmorphism on static surfaces.

## Extending the system

No logo ships: the brand slot is Lucide `sunset` + name in `.brand-name`; swap both when a real mark exists.
When adding a token, add it to `tokens.css` with a role that fits an existing family (and to
`tokens.json` if that file is being kept in sync). When adding a component, write its spec in the same
shape as `references/components.md` (what the consumer provides / anatomy / states / rules).
