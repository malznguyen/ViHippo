# Afterglow components — guidelines

Each section is the component's own spec. Working markup for each is in `references/examples/<Name>.html` (those files assume tokens.css, bundle.css, bundle.js and Lucide are already loaded — see SKILL.md › Setup).

Contents: ActionsPanel · AppHeader · Badge · Button · DataTable · PageHeader · ProfileMenu · SearchInput · SegmentedTabs · SidebarNav · WorkflowCanvas · WorkflowEdge · WorkflowNode

---

## ActionsPanel

The floating palette on the canvas: node kinds grouped under uppercase overlines, each with its accent-coloured icon, dragged onto the canvas to add a step.

### What the consumer provides
- Sections (overline + list) and items. Each item: `ag-palette-item ag-accent-<kind>`, the kind's Lucide icon, its name. `role="button"`, `tabindex="0"`, `aria-label="Add <name>"`.
- Drag handling (pointer events). While dragging, set `data-dragging` (item drops to 50%).

### Anatomy
- Panel: 320px, `surface-200`, `radius-lg`, `shadow-panel` + inner rim, 16px from the canvas's top-left corner.
- Head 52px: title 550 with dark text-shadow, ghost collapse button. Body collapses via `grid-template-rows: 0fr → 1fr` over `duration-slow` / `ease-smooth-in-out` (no height measuring).
- Item: 8px radius, icon in `--accent`, label `ink`. Hover: white 3% fill + `shadow-button` (it rises into a button); a grip icon fades in on the right. Keyboard focus: 1px violet ring.

### Kinds and accents
Trigger `node-trigger` · Send Email `node-email` · Update Subscription `node-update` · Send Webhook `node-webhook` · Wait Until `node-wait` · Time Delay `node-delay` · True/False Branch `node-branch` · Enroll `node-enroll`. Each has a `-body` partner for the node body.

---

## AppHeader

The 64px bar on top of the main frame: sidebar toggle and breadcrumb on the left, the document title dead centre, actions and avatar on the right, then a carved groove.

### What the consumer provides
- Breadcrumb: parent as `ag-crumb-link` (`ink-30`, hover 70%), a 14px `chevron-right`, the current page as `ag-crumb-current` (550, `ink`).
- An optional status badge right after the crumbs.
- An optional centred title (`ag-doc-title`, `ink-90`, cursor text: double-click to rename).
- Up to three actions: secondary buttons, then the single primary, then `ag-avatar`.

### The frame and the groove
- Main content lives in `ag-frame`: `surface-100`, `radius-md`, inset 6px from `bg-app`, ringed by `shadow-frame` with a faint inner top light.
- Sections are separated by `ag-groove`: a 4px band holding a 1.5px black-32% line with a 0.5–1px grey-blue highlight under it. A cut, not a border. Use `ag-rule` (2px) inside panels and menus.

### Rules
- The header is the same colour as the frame; depth comes only from the groove.
- Hide secondary actions below `md` and fold them into a “More” ghost button.

---

## Badge

A 24px status chip whose text glows: the fill is only a 5% tint of the text colour, the colour lives in the type and in a soft 4px text-shadow halo below it.

### What the consumer provides
- One short word or a count (`tabular-nums` is on).
- A tone: `ag-badge--draft` (`violet-ink`), `--running` (`status-running`), `--paused` (`status-paused`), `--upgrade` (`upgrade-ink`, with a 12px Lucide icon).

### Pill labels (canvas)
- `ag-pill` is the 20px, fully rounded, bold 12px sibling used ON the canvas: branch labels TRUE / FALSE and the IF chip in a node header.
- It takes `--accent` from an accent class (`ag-accent-branch` …): fill is 15% of the accent, text is the accent, with a 4px backdrop blur so it floats over edges.

### Rules
- Status always says the word; never colour alone.
- `violet-ink` text is about 4.1:1 on `surface-100`, just under 4.5:1. Kept from the source; do not use it for anything smaller than 12px/550.
- No icons in status badges except Upgrade.

---

## Button

Five shapes, one voice: violet **primary** for the single thing the view is for, dark **secondary** for everything else, transparent **ghost** for header icons, gradient **raised** squares for canvas tools, and the 36px **square** toggle.

### What the consumer provides
- A label (verb first, Title Case as in the source: “Run once”, “Create New”, “Connect MCP”) and/or one Lucide icon at 18px, stroke 1.5.
- Icon-only buttons need `aria-label`.
- `ag-btn ag-btn--primary|secondary|ghost|raised|square`, plus `ag-btn--lg` for the 40px mobile size.

### Rules
- One `primary` per view. It carries `shadow-primary`, a violet underglow; never stack two glows side by side.
- Secondary label is `ink-80`, lifting to `ink` on hover; fill steps `raised` → `raised-hover` → `raised-active`.
- Text sits on a 1px dark text-shadow (`0 -1px .25px` black 32%): labels look pressed into the surface.
- Wrap the label in `ag-btn__label` (4px right padding) so icon+label buttons are optically centred (pl 6px / pr 8px).
- Busy state: put `data-busy` on the button and drop `data-hidden` from `ag-spinner`; the icon shrinks to 25% while the spinner unblurs in over `duration-medium` / `ease-power3-out`. Keep a `min-width` so the label swap does not jump.
- Focus ring: 2px violet at 60% (`violet-ink`), never removed.
- Do not put emoji in labels; use a Lucide icon.

---

## DataTable

Rows as separate dark strips 2px apart, columns cut by a double hairline (black then faint white), header a step lighter.

### What the consumer provides
- `--cols` on `.ag-table`: a `grid-template-columns` value (the source uses `minmax(Npx, Nfr)` per column so widths scale together).
- Rows of `ag-cell`s. Title cell uses `ag-cell__title`; prose uses `ag-cell__muted`; numbers use `ag-num` + `ag-unit` (“76 subscribers”: the number bright, the unit `ink-60`).

### Anatomy
- Wrapper `ag-table-wrap`: `radius-lg`, black 12% ring outside, 4% white rim inside.
- Head row: 44px, `surface-head`, labels `ink-50` 500.
- Body rows: 44px, `surface-row`, 2px gaps, a `#131317` line on top; hover/focus `surface-row-hover` over `duration-base`. Keyboard focus adds a 1px violet inset ring.
- Column divider: `ag-cell + .ag-cell` paints 1px black 12% + 1px white 1.8% at its left edge.

### Rules
- Whole row is the click target (`tabindex="0"`); do not add per-row buttons unless needed.
- Wrap in a horizontal scroller with a `min-width` on mobile; never squeeze columns.

---

## PageHeader

The top of a list page: a 40px glass icon tile, a 24px title, one line of description with an optional link.

### What the consumer provides
- The section's Lucide icon (same as its rail item), the title, one sentence of description.

### Anatomy
- `ag-icon-tile`: 1px `edge-black` border, `radius-tile`, half-transparent raised gradient, 4-layer drop shadow with a 10% white top edge, 3px backdrop blur. The icon itself carries a black drop shadow AND a soft white glow, so it looks lit from inside.
- Title `page-title` (24/32, 600). Description `body` in `ink-80`.

### Rules
- Content is centred in a `max-width: 1200px` column with 32px padding (16px on mobile); sections below are 40px apart (28px mobile).

---

## ProfileMenu

The account menu: a smoked-glass panel that opens from the avatar while the whole app behind it blurs and dims.

### What the consumer provides
- The trigger (`ag-avatar`, 32px, white with a dark ring; hover adds a 4px white-8% halo, open 12%).
- The menu content in sections split by `ag-rule`: profile, a sunken `ag-menu__box` group (workspace switcher), plain items (Lucide icon + label), a `--danger` item last.

### The scrim (backdrop blur overlay)
- `ag-scrim`: fixed, full-screen, `z-index 40`, black at `opacity-scrim` (25%) + `blur-scrim` (3px) backdrop blur. It fades with opacity over `duration-medium` / `ease-power3-out`; the blur never animates (blur radius transitions are janky).
- The trigger sits above the scrim; the menu at `z-index 50`.
- Reduced motion drops the blur, keeps the dim.

### The menu glass
- `surface-menu` (80% fill) + `blur-menu` (10px) + a radial white-8% highlight placed over the avatar corner (43px, 11px), as if lit by the trigger.
- `radius-xl`, `shadow-menu` (a long -10px/32px/64px black-50% throw plus the usual stack and inner rim).
- Opens with fade + scale from 0.96 over `duration-base` / `ease-power3-out`, origin at the trigger. Closes with a 100ms fade.
- Items: 36px, `radius-sm`, highlight white 5% on hover/keyboard (`data-highlighted`), 100ms. Danger: `danger` text, red 10% highlight.

### Rules
- Use the scrim only for menus that change context (account, workspace). Ordinary dropdowns (sort, filter) open without it.
- Escape and outside click close it.

---

## SearchInput

A dark well for typing: half-strength `raised` fill with the button's hairline shadow, and a violet double ring on focus.

### What the consumer provides
- A visually hidden label, a 16px `search` icon (first child of `ag-field`), and the input with a short placeholder.
- `ag-input` (32px, header/filter bars) or `ag-input--lg` (40px, mobile, `radius-md`).

### States
- Rest: `surface-input`, `shadow-button`, text `ink-90`, placeholder `ink-80` (`ag-input--lg`: 45%).
- Hover: fill white 3%.
- Focus: `shadow-focus-input`, a 1px `focus-violet` inner ring plus a 4px violet halo at 20%, separated from the field by a 1px dark gap.
- Disabled: 50% opacity, not-allowed cursor.

### Rules
- Hide the native search clear button; add your own ghost button if needed.
- Filters sit left as secondary buttons; search and the primary action sit right.

---

## SegmentedTabs

Keys in a tray: idle tabs are raised keys, the selected one is pressed in, all inside a sunken track.

### What the consumer provides
- 2–5 short labels, each written three times inside the button: `ag-tab__ghost` (invisible, at 600, reserves the bold width so nothing shifts), `ag-tab__label`, `ag-tab__active`.
- `role="tablist"` / `role="tab"` and `aria-selected`; `Afterglow.tabs(list)` wires clicks.

### Anatomy
- Track `ag-tabs`: `surface-150`, `radius-track`, 1px padding, 2px gaps, `shadow-track` (inner shadow = sunken).
- Idle tab: gradient `tab-top` → `raised`, `radius-tab` (2px; the track clips the outer corners), `shadow-tab` with a 0.8px `tab-highlight` top edge; label `tab-ink`, hover `tab-ink-hover` over `duration-slow`.
- Active layer: gradient `surface-head` → `tab-active-bottom`, `shadow-tab-active` (inner shadows only), 600 `ink` with a faint white text glow. It cross-fades in over `duration-medium`.

### Rules
- Never animate a sliding thumb here; the active state fades, the rail indicator is the only thing that slides.
- On mobile the track goes full width as a grid of equal columns.

---

## SidebarNav

The left rail: 70px collapsed, 236px open, with a single 2px white bar that slides to the current item and a raised pill under it.

### What the consumer provides
- Items: a Lucide icon + label each, as `ag-nav__item` buttons inside `ul.ag-nav`; the current one carries `aria-current="page"`.
- `--nav-index` on `ul.ag-nav` (0-based) to place the indicator; `Afterglow.nav(ul)` wires clicks.
- `data-open` on `.ag-rail` to expand.

### Anatomy
- **Sliding indicator** `ag-nav__indicator`: ONE element, 2×20px, `ink`, right corners 4px, `shadow-nav-indicator` glow, sitting 17px left of the items so it touches the window edge. It moves with `translateY(var(--nav-index) * 46px)` (item 36px + gap 10px) over `duration-slow` / `ease-smooth-in-out`.
- **Raised pill** on the current item: 1px `edge-black` border, gradient `raised-top` → `raised` (right to left), `shadow-raised`.
- **Idle items** are `ink-32` (icons only when collapsed; tooltip carries the name), `ink` 60% on hover, 150ms colour change.
- **Create** button: fully round when collapsed, morphs to `radius-lg` when open (border-radius transitions on `ease-smooth-in-out`).
- **Labels** fade in after the rail grows (opacity, `duration-medium`, `ease-power3-out`).

### Rules
- Only one indicator per list; never give each item its own bar.
- Drive state with `aria-current="page"`, not a class.
- `ink-32` is below 4.5:1 on `bg-app`: every collapsed item needs a tooltip and `aria-label`.
- Respect reduced motion: the indicator and width jump instead of sliding.

---

## WorkflowCanvas

The whole editor surface: a dark dotted plane you pan and zoom, nodes stacked down the middle joined by gradient edges, the Actions palette floating top-left and a zoom toolbar bottom-right.

### What the consumer provides
- A spec for `Afterglow.workflow(worldEl, spec)`: `nodes` (`id, kind, title, desc, x, y`), `edges` (`from, to`), `branches` (`from`). It returns `{ run(), reset(), nodes, edges }`.
- View state as CSS variables on `.ag-canvas`: `--view-x`, `--view-y`, `--view-zoom`. Pointer drag and wheel update them.

### Anatomy
- Plane `ag-canvas`: `bg-canvas` with a `dot-grid` dot field (1.2px dots fading to 1.7px) whose pitch scales with zoom (22.24px at 100%).
- World `ag-world`: anchored at the horizontal centre, `transform: translate(view) scale(zoom)` from top-left. Nodes are absolutely placed in world pixels; the edge SVG is a 1×1 overflow-visible layer at the world origin, so path coordinates are world coordinates.
- Overlays (`data-canvas-overlay`): Actions panel at 16px from top-left (`z-index 20`), zoom bar of three `ag-btn--raised` buttons 10px apart, 16px from bottom-right.
- Vertical rhythm in the source: nodes 225px apart (≈145px node + 80px edge).

### Run once
The header's primary button turns into a busy state (spinner, “Running…”) while `run()` walks the graph; see WorkflowEdge for the sequence.

### Rules
- The canvas never scrolls the page: `touch-action: none`, wheel pans.
- Overlays sit above nodes; nodes being dragged go to `z-index 10`.
- Keep the plane free of borders: depth comes from blur (nodes 16px, labels 4px) over the dot grid.

---

## WorkflowEdge

Connections that carry colour: every line is a 2px gradient that starts in the accent of the card it leaves and ends in the accent of the card it enters, at 40% opacity until something runs through it.

### How the gradient works
- Each edge gets its own `<linearGradient gradientUnits="userSpaceOnUse">` whose `x1,y1` is the source out-handle and `x2,y2` the target in-handle, with two stops: source `--accent` → target `--accent`. Because it is in user space (not `objectBoundingBox`), a perfectly vertical line still gets a gradient (bounding-box gradients collapse on zero-width paths).
- Branch stubs use the same trick, fading from the branch accent to **white**, because they end in a white open endpoint.
- `Afterglow.workflow()` measures node sizes, builds the paths, gradients, labels and endpoints.

### Geometry
- Straight vertical when nodes are aligned: `M cx bottom L cx top`.
- Otherwise orthogonal with 8px rounded corners: drop, arc, run sideways, arc, drop (`Afterglow.route`). Branch stubs drop 40px to the bend, then 47px more to the endpoint, and end at the node's left (TRUE) and right (FALSE) edges.
- Branch labels (`ag-pill`, accent `node-branch`) sit on the horizontal run, slightly past its middle.
- Open endpoint `ag-endpoint`: 12px white dot with a black plus, `shadow-endpoint` (3px white-30% ring); hover grows the ring to 5px, a snapping drag to 7px.

### States
- Rest `opacity-edge` (0.4), hover `opacity-edge-hover` (0.7) over `duration-base`. A 16px transparent twin path is the hit area.
- While a run passes: a white path at 90% with `stroke-dasharray: 4 8` streams along it (`ag-dash-flow`: dashoffset → -12px, 0.5s linear, looping), then the edge stays at `opacity-edge-done` (1).

### Run sequence (what `run()` does)
Node `data-run="active"` (ping ring + glow) → `done` → dashes flow down the outgoing edge → edge lit → next node active. The source timing is about 450–900ms active and 450ms of flow per hop.

---

## WorkflowNode

A step on the canvas: a 400px tinted glass shell in its kind's accent, a header row in the accent colour, and a darker body holding what the step does.

### What the consumer provides
- `kind` (sets `ag-accent-<kind>`, the icon and the header label), a `title`, a one-line `desc`, position `--node-x`/`--node-y`. Optional header chip (`ag-pill--if`).
- `Afterglow.nodeHTML(spec)` returns the markup.

### Anatomy
- Shell `ag-node__shell`: `radius-lg`, 1px border at accent 20%, fill at accent 10%, `blur-node` (16px) backdrop blur, padding 5/5/7, 3px gap.
- Header 36px: 18px icon + label in `--accent` (`node-kind`), grip on hover.
- Body `ag-node__body`: `--accent-body`, `radius-md`, 12×14 padding: `node-title` in `ink`, `node-desc` in `ink-40`.
- Handles `ag-handle`: 8px dots in the accent with a 2px accent-30% ring, centred on the top (in) and bottom (out) edges. The out-handle has a 24px invisible hit area and a crosshair cursor.

### States (on the `.ag-node` element)
| attribute | border | extra |
|---|---|---|
| none | accent 20% | |
| `data-selected` | 45% | |
| `data-targeted` | 70% | 4px accent-16% ring |
| `data-run="active"` | 80% | 32px accent-24% glow + `ag-run-ping` ring (scale to 1.035×1.09, fade, 1.2s loop) |
| `data-run="done"` | 40% | |
| `data-dragging` | | `shadow-node-drag`, grabbing cursor, z-index 10 |

All border/shadow changes run `duration-base` / `ease-power3-in-out`.
