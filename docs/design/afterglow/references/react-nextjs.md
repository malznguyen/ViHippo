# Afterglow in React / Next.js (App Router)

The system is plain CSS classes driven by ARIA/data attributes, so React only has to render the
right markup and flip attributes. Do not re-implement the styles in Tailwind utilities or CSS-in-JS:
`bundle.css` already holds every shadow stack, groove and motion curve exactly; retyping them is how
the look drifts.

## Contents
1. Wiring the CSS
2. Fonts
3. Icons (lucide-react)
4. Tailwind v4 bridge (optional)
5. Component sketches: Button, Badge, SegmentedTabs, SidebarNav, SearchInput
6. Workflow canvas in React
7. Gotchas

---

## 1. Wiring the CSS

Copy `assets/tokens.css` and `assets/bundle.css` into the app (e.g. `app/styles/afterglow/`), then:

```tsx
// app/layout.tsx
import "./styles/afterglow/tokens.css";
import "./styles/afterglow/bundle.css";
import "./globals.css";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="dark">
      <body className="ag-root">{children}</body>
    </html>
  );
}
```

`bundle.js` is NOT needed in React: its jobs (icons, nav indicator, tabs, workflow) are done by
components below. Only `KINDS` and `route()` are worth porting (section 6).

## 2. Fonts

`bundle.css` starts with an `@import` of Inter (opsz axis, 400–700) from Google Fonts. In Next you can
keep it, or self-host with `next/font` and drop the `@import` line:

```tsx
import { Inter } from "next/font/google";
const inter = Inter({ subsets: ["latin", "vietnamese"], axes: ["opsz"], variable: "--font-inter" });
// <html className={inter.variable}> and in globals.css:
// :root { --font-sans: var(--font-inter), ui-sans-serif, system-ui, sans-serif; }
```

Weight 550 is used on purpose (strong labels); variable Inter renders it, static cuts would not.

## 3. Icons (lucide-react)

Lucide, outline, stroke 1.5, 18px default (16 dense, 20 brand slot). Never emoji, never a second icon set.

```tsx
// components/ui/icon.tsx
import type { LucideIcon, LucideProps } from "lucide-react";
export function Icon({ as: C, size = 18, ...p }: { as: LucideIcon } & LucideProps) {
  return <C size={size} strokeWidth={1.5} aria-hidden {...p} />;
}
```

`bundle.css` targets `svg.lucide`; lucide-react adds the `lucide` class, so sizes and colours apply.

Kind → icon: trigger `Zap`, email `Mail`, update `RefreshCw`, webhook `Webhook`, wait `CircleDashed`,
delay `Timer`, branch `GitBranch`, enroll `UserPlus`; grip `GripVertical`; brand slot `Sunset`.

## 4. Tailwind v4 bridge (optional)

For layout utilities that should still speak in tokens, expose them via `@theme inline` (values stay in
tokens.css, Tailwind only points at them):

```css
/* globals.css */
@import "tailwindcss";
@theme inline {
  --color-app: var(--bg-app);
  --color-canvas: var(--bg-canvas);
  --color-surface: var(--surface-100);
  --color-surface-2: var(--surface-200);
  --color-raised: var(--raised);
  --color-ink: var(--ink);
  --color-ink-80: var(--ink-80);
  --color-ink-60: var(--ink-60);
  --color-ink-50: var(--ink-50);
  --color-primary: var(--primary);
  --color-violet-ink: var(--violet-ink);
  --radius-sm: var(--radius-sm);
  --radius-md: var(--radius-md);
  --radius-lg: var(--radius-lg);
  --radius-xl: var(--radius-xl);
  --ease-out-3: var(--ease-power3-out);
  --ease-in-out-3: var(--ease-power3-in-out);
  --ease-smooth: var(--ease-smooth-in-out);
}
```

Use Tailwind for layout (flex, grid, gap, padding with the system's odd steps like `p-[18px]` when the
spec says so). Use `ag-*` classes for anything with depth, glass, grooves or state.

## 5. Component sketches

```tsx
// Button — one primary per view; busy swaps icon for spinner without a width jump.
type Variant = "primary" | "secondary" | "ghost" | "raised" | "square";
export function Button({ variant = "secondary", icon: I, busy, children, lg, ...p }:
  { variant?: Variant; icon?: LucideIcon; busy?: boolean; lg?: boolean } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button {...p} data-busy={busy ? "" : undefined}
      className={`ag-btn ag-btn--${variant}${lg ? " ag-btn--lg" : ""} ${p.className ?? ""}`}>
      {I && (variant === "primary" && busy !== undefined
        ? <span className="ag-btn__icon-slot"><Icon as={I} /><span className="ag-spinner" data-hidden={busy ? undefined : ""} /></span>
        : <Icon as={I} />)}
      {children && <span className="ag-btn__label">{children}</span>}
    </button>
  );
}
// Icon-only variants (ghost/raised/square) MUST get aria-label.
```

```tsx
// Badge — the word is required; colour is never alone.
export const Badge = ({ tone, children }: { tone: "draft" | "running" | "paused" | "upgrade"; children: React.ReactNode }) =>
  <span className={`ag-badge ag-badge--${tone}`}>{tone === "upgrade" && <Icon as={Sparkles} size={12} />}{children}</span>;
```

```tsx
// SegmentedTabs — label written three times so the bold active state never shifts width.
export function SegmentedTabs({ items, value, onChange }: { items: string[]; value: string; onChange(v: string): void }) {
  return (
    <div role="tablist" className="ag-tabs">
      {items.map((t) => (
        <button key={t} role="tab" className="ag-tab" aria-selected={t === value} tabIndex={t === value ? 0 : -1} onClick={() => onChange(t)}>
          <span className="ag-tab__ghost" aria-hidden>{t}</span>
          <span className="ag-tab__label">{t}</span>
          <span className="ag-tab__active" aria-hidden>{t}</span>
        </button>
      ))}
    </div>
  );
}
```

```tsx
// SidebarNav — ONE indicator; position via --nav-index; current via aria-current.
export function SidebarNav({ items, current, open, onSelect }: {
  items: { id: string; label: string; icon: LucideIcon }[]; current: string; open: boolean; onSelect(id: string): void }) {
  const idx = Math.max(0, items.findIndex((i) => i.id === current));
  return (
    <div className="ag-rail" data-open={open ? "" : undefined}>
      <nav aria-label="Primary" className="ag-rail__nav">
        <span className="ag-rail__brand"><span className="ag-rail__slot"><Icon as={Sunset} size={20} /></span><span className="ag-rail__label" style={{ color: "var(--ink)" }}>Afterglow</span></span>
        <div className="ag-rail__main">
          <ul className="ag-nav" style={{ ["--nav-index" as string]: idx }}>
            <span className="ag-nav__indicator" aria-hidden />
            {items.map((it) => (
              <li key={it.id}>
                <button className="ag-nav__item" aria-label={it.label} title={open ? undefined : it.label}
                  aria-current={it.id === current ? "page" : undefined} onClick={() => onSelect(it.id)}>
                  <span className="ag-rail__slot"><Icon as={it.icon} /></span><span className="ag-rail__label">{it.label}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </nav>
    </div>
  );
}
```

```tsx
// SearchInput — icon is the FIRST child of .ag-field; label visually hidden.
<label className="ag-field" style={{ width: 280 }}>
  <span className="sr-only">Search automations</span>
  <Icon as={Search} size={16} />
  <input className="ag-input" type="search" placeholder="Search" />
</label>
```

ProfileMenu, ActionsPanel and DataTable follow the same pattern: copy the markup from
`references/examples/<Name>.html`, convert `class` → `className`, drive state with the attributes the
spec names (`data-open`, `data-state`, `data-highlighted`, `data-dragging`). For menus, Radix
primitives fit well: Radix already writes `data-state` and `data-highlighted`, which `bundle.css` reads.

## 6. Workflow canvas in React

Port the geometry; keep the classes.

```ts
// lib/afterglow-route.ts — same path the bundle draws: straight when aligned, else orthogonal with r=8 corners.
export function route(x1: number, y1: number, x2: number, y2: number, r = 8, drop?: number) {
  if (Math.abs(x1 - x2) < 0.5) return `M${x1} ${y1} L${x2} ${y2}`;
  const ym = y1 + (drop ?? (y2 - y1) / 2), dir = x2 > x1 ? 1 : -1;
  const s1 = dir > 0 ? 0 : 1, s2 = dir > 0 ? 1 : 0;
  return `M${x1} ${y1} L${x1} ${ym - r} A${r} ${r} 0 0 ${s1} ${x1 + dir * r} ${ym} L${x2 - dir * r} ${ym} A${r} ${r} 0 0 ${s2} ${x2} ${ym + r} L${x2} ${y2}`;
}
```

```tsx
// One edge: gradient in USER SPACE from source accent to target accent (bounding-box gradients vanish on vertical lines).
function Edge({ id, a, b, from, to, done, flowing }: { id: string; a: {x:number;y:number}; b: {x:number;y:number}; from: string; to: string; done?: boolean; flowing?: boolean }) {
  const d = route(a.x, a.y, b.x, b.y);
  return (
    <g className="ag-edge" data-done={done ? "" : undefined}>
      <defs>
        <linearGradient id={id} gradientUnits="userSpaceOnUse" x1={a.x} y1={a.y} x2={b.x} y2={b.y}>
          <stop stopColor={from} /><stop offset="1" stopColor={to} />
        </linearGradient>
      </defs>
      <path d={d} className="ag-edge__line" stroke={`url(#${id})`} />
      {flowing && <path d={d} className="ag-edge__flow" />}
      <path d={d} className="ag-edge__hit" />
    </g>
  );
}
```

- Accent colours: read them from CSS (`getComputedStyle(nodeEl).getPropertyValue("--accent")`) or map
  kind → `var(--node-<kind>)` resolved once at mount; SVG `stop-color` accepts the resolved hex.
- Nodes: render `Afterglow.nodeHTML` markup as JSX (`.ag-node.ag-accent-<kind>` with `--node-x/--node-y`,
  shell, head, body, handles). Measure with `useLayoutEffect` before drawing edges.
- Gradient ids must be unique per canvas instance (`useId()`).
- Run sequence: per node set `data-run="active"` → after ~600ms `done` → mount the `ag-edge__flow` path
  for ~450ms → set `data-done` on the edge → next node.
- Pan/zoom: write `--view-x`, `--view-y`, `--view-zoom` on `.ag-canvas` from pointer/wheel handlers
  (no React re-render per frame: set style on a ref).
- Or skip the port: load `bundle.js` with `next/script` and call `window.Afterglow.workflow(el, spec)`
  in an effect on a ref'd `.ag-world` div. Fine for internal tools; less idiomatic.

## 7. Gotchas

- `"use client"` for anything with state (rail, tabs, menus, canvas).
- Don't strip the 1px `text-shadow` on buttons when restyling; it is the "pressed in" look.
- `aria-current`, `aria-selected`, `aria-pressed`, `data-state` ARE the styling hooks. Removing them for
  "cleaner" JSX breaks the visuals.
- Keep the odd spacings (6/8 button padding, 18/20 panel padding). Snapping to an 8-grid flattens it.
- Reduced motion is already handled in `bundle.css`; don't add JS animations that bypass it
  (if you use Framer Motion, gate with `useReducedMotion()`).
