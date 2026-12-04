Afterglow is a dark, single-theme system for tools people build in: dashboards, lists and above all a node-based workflow canvas. The chrome is near-black and carved; the only saturated colour is one violet action and the accents of the things being built.

## Principles

- **Colour belongs to the work.** Grounds, panels and controls are greys from `bg-app` to `raised-top`. Saturated colour appears in exactly two places: the single `primary` action of a view, and node accents on the canvas.
- **Depth is stacked, not blurred.** Every raised thing gets a stack of small drop shadows plus a 4% white inner rim (`shadow-hairline`). Separation lines are carved grooves (black line + faint highlight), never grey borders.
- **Text is pressed in.** Labels on controls carry a 1px dark text-shadow (`0 -1px .25px` black 32%); status text glows instead.
- **Things travel, states fade.** Movement uses `ease-smooth-in-out`; colour, opacity and shadow changes use `ease-power3-in-out`; things that appear use `ease-power3-out`.

## Content

- Title Case for buttons, tabs and nav (“Run once”, “Create New”, “Connect MCP”); sentence case for descriptions.
- Short, verb-first actions. Descriptions are one line: what a step does, in plain words (“Ensures the welcome email is sent at an optimal time”).
- Numbers bright, units dim: `ag-num` + `ag-unit` (“76 subscribers”, “9 minutes ago”).
- **No emoji anywhere in the UI**, including names and badges. Use a Lucide icon when a thing needs a picture.

## Colour

- Grounds, darkest to lightest: `bg-app` (behind everything) → `bg-canvas` (workflow plane) → `surface-100` (main frame, header, tables) → `surface-200` (floating panels) → `raised` (buttons, chips) → `raised-top` (top stop of raised gradients). Table rows use `surface-row` / `surface-row-hover` / `surface-head`.
- Ink is white at fixed alphas: `ink` (primary), `ink-90` (row titles), `ink-80` (body, secondary labels), `ink-60` (units, secondary words), `ink-50` (overlines, column heads), `ink-40` (node descriptions), `ink-32` (idle nav icons), `ink-30` (breadcrumb parent).
- `primary` (#5016ff) fills the one main action per view; `violet-ink` is links, the Draft badge and the focus ring.
- Status: `status-running` green, `status-paused` red, Draft in `violet-ink`. Always with the word.
- Node accents: each kind has an accent (`node-trigger` violet, `node-email` sky, `node-update` green, `node-webhook` amber, `node-wait` pink, `node-delay` coral, `node-branch` mint, `node-enroll` blue) and a dark `-body` partner. Accents are pastel-bright on purpose: they are read at 10–20% as fills and 100% only as text, icons, handles and edge stops.
- Contrast flags (source values kept): `ink-32` (~2.9:1) and `ink-30` are for icons or with a brighter neighbour, never running text; `violet-ink` is ~4.1:1 on `surface-100`, keep it at 12px/550 or larger.

## Type

- One family: Inter (`--font-sans`), loaded from Google Fonts with the optical-size axis. Weights 400, 500, 550, 600, 700; 550 is the “strong label” weight between medium and semibold.
- 14px is the UI size: `ui` (500) for controls, `body` (400) for prose, `label-strong` (550) for current crumbs and panel titles. 12px for `badge`, `overline` (uppercase, `ink-50`) and `caption`. `page-title` is 24/32 600. Headings default to tight leading (0.923) and -3% tracking.
- `tab` has its own -0.2596px tracking; the active tab is the same text at 600.

## Space, size, radius

- Spacing steps: 2, 4, 6, 8, 10, 12, 14, 16, 20, 32, 40 (`space-*`). The source uses odd values on purpose (button padding 6/8, panel padding 18/20): copy them, do not snap.
- Fixed sizes: rail 70 → 236 (`size-rail`, `size-rail-open`), header 64, controls 32, nav items 36 (pitch 46), nodes 400 wide, handles 8, endpoints 12.
- Radii nest: track 9 holds tabs at 2; frame and node body at 10 sit inside nodes and panels at 12; menus are 16; canvas pills are fully round. Inner radius is always smaller than outer.

## Depth, glass, grooves

- Controls: `shadow-button` (secondary, inputs), `shadow-raised` (nav pill, zoom buttons, chips), `shadow-primary` (violet underglow).
- Floating: `shadow-panel` for canvas panels, `shadow-menu` for menus (a long, offset black throw).
- Sunken: `shadow-track` for the tab track, `shadow-tab-active` for the pressed tab.
- Glass only where something floats over content: nodes `blur-node` 16px, menus `blur-menu` 10px, canvas pills `blur-label` 4px, the full-screen scrim `blur-scrim` 3px with black at 25%.
- Section breaks: `ag-groove` (4px band, 1.5px black-32% line, grey-blue highlight) between header, tabs and content; `ag-rule` (2px) inside panels and menus.

## Motion

- Curves: `ease-power3-out` cubic-bezier(.25,1,.5,1) for arrivals; `ease-power3-in` cubic-bezier(.5,0,.75,0) for exits; `ease-power3-in-out` cubic-bezier(.76,0,.24,1) for state changes; `ease-smooth-in-out` cubic-bezier(.7,0,0,1) for travel.
- Durations: 100 (`duration-fast`: menu close, item highlight), 150 (`duration-base`: hover, focus, menu open, edges), 200 (`duration-medium`: fades, scrim, labels), 300 (`duration-slow`: rail width, nav indicator, panel collapse, tab colour), 400 (`duration-fade-in`: content), 900 (`duration-chart`: line draw).
- Signature motions: the nav indicator sliding 46px per item; the rail growing then labels fading in; the Create button morphing from a circle to `radius-lg`; menus scaling from 0.96 out of the trigger corner; the Run button's icon shrinking while a spinner unblurs in; nodes pinging (`ag-run-ping`: 1.2s, scale to 1.035×1.09, fade) while active; white dashes streaming down an edge (`ag-dash-flow`: 4-on-8 dashes, offset −12px every 0.5s) as a run passes.
- Collapse panels with `grid-template-rows: 0fr → 1fr`, never by animating height.
- Every animation honours `prefers-reduced-motion`: slides jump, pings and dashes stop, the scrim keeps its dim but loses its blur.

## States

- Hover lifts colour (ink 32 → 60%, `raised` → `raised-hover`) or adds a white 3–5% wash; it never moves things.
- Pressed steps darker (`raised-active`, `primary-active`).
- Focus is a 2px violet ring at 60%, or a 1px violet inset ring on rows and list items; inputs use the double ring in `shadow-focus-input`.
- Current/selected is carried by ARIA (`aria-current`, `aria-selected`, `aria-pressed`, `data-state`), and CSS reads those attributes.

## Workflow canvas

- The plane is `bg-canvas` with a `dot-grid` dot field whose pitch scales with zoom. Nodes stack down the centre, 225px apart.
- Every edge is a 2px line with its own user-space gradient from the source node's accent to the target node's accent, at 40% (`opacity-edge`), 70% on hover, 100% once a run has passed through. Branch stubs bend with 8px rounded corners, fade to white and end in a white open endpoint, with TRUE/FALSE pills on their horizontal runs.
- Use `Afterglow.workflow(worldEl, spec)` from `components/bundle.js` to build nodes, gradients, stubs and run the sequence; see WorkflowEdge and WorkflowCanvas.

## Iconography

- Lucide icons, outline, stroke 1.5, 18px (16px inside panels and dense rows, 20px for the brand slot). The library ships with the system as `components/lib/lucide.js`; write `<i data-lucide="name">` and call `Afterglow.icons()`.
- Icons take the text colour of their slot (`currentColor`): nav icons follow `ink-32`/`ink`, node icons follow `--accent`.
- Kind icons: trigger `zap`, email `mail`, update `refresh-cw`, webhook `webhook`, wait `circle-dashed`, delay `timer`, branch `git-branch`, enroll `user-plus`; drag grip `grip-vertical`.
- No emoji, no filled icon sets, no mixing libraries.

## Logo

- No logo is included. The brand slot holds a Lucide `sunset` icon and the name set in `brand-name`; replace both with a real mark when there is one.
