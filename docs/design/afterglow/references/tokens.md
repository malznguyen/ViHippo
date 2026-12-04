# Afterglow tokens — full reference

Generated from `assets/tokens.json`. Every name below is a CSS custom property in `assets/tokens.css` (`--<name>`). Single dark theme.

## color

| token | value | usage |
|---|---|---|
| `bg-app` | `#0c0c0f` | App ground behind the rail and the main frame. The darkest step. |
| `bg-canvas` | `#0e0e12` | Workflow canvas ground, under the dot grid. |
| `surface-100` | `#111114` | Main frame, header, tab bar and table body. The default working surface. |
| `surface-150` | `#121215` | Track of the segmented tab list (sunken). |
| `surface-200` | `#131317` | Floating panels on the canvas (Actions panel). |
| `surface-row` | `#101014` | Table rows at rest. |
| `surface-row-hover` | `#15151a` | Table row hover and focus. |
| `surface-head` | `#16161a` | Table header row; top of an active (pressed) tab. |
| `surface-menu` | `#17171ccc` | Dropdown menus: 80% fill under a 10px backdrop blur. |
| `surface-input` | `#1b1b2080` | Search inputs: half-strength raised fill. |
| `raised` | `#1b1b20` | Secondary buttons, nav pill bottom, icon chips. The one raised fill. |
| `raised-hover` | `#222228` | Hover on `raised` buttons. |
| `raised-active` | `#18181c` | Pressed `raised` buttons. |
| `raised-top` | `#27272e` | Top/left stop of the raised gradient (active nav item, zoom buttons). |
| `raised-pressed` | `#26262d` | Toggle buttons with aria-pressed=true. |
| `tab-top` | `#222229` | Top stop of an idle segmented tab. |
| `tab-active-bottom` | `#1e1e24` | Bottom stop of the active (pressed-in) tab. |
| `tab-highlight` | `#4b4c4d` | 0.8px inset top highlight on idle tabs. |
| `dot-grid` | `#1c1c21` | Canvas dot grid (1.2px dots, 10.86px pitch at 100% zoom). |
| `edge-black` | `#000000` | 1px borders around raised controls and the hairline under them. Separation is drawn in black, not grey. |
| `ink` | `#ffffff` | Primary text and icons on every surface above. Active nav label. |
| `ink-90` | `#fcfdffe6` | Row titles and the centred document title on `surface-100`. |
| `ink-80` | `#ffffffcc` | Secondary button labels and body copy on `surface-100`. |
| `ink-60` | `#ffffff99` | Secondary words in a phrase ('Sorted by', 'subscribers', 'Personal'). |
| `ink-50` | `#ffffff80` | Overlines, table column headers, collapsed rail labels. |
| `ink-40` | `#ffffff66` | Node descriptions on a node body. |
| `ink-32` | `#ffffff52` | Idle nav icons. Source value kept: about 2.9:1 on `bg-app`, below 4.5:1, so use only for icons with a label or tooltip, never for running text. |
| `ink-30` | `#fcfdff4d` | Breadcrumb parent link at rest (hover lifts to 70%). Below 4.5:1: source value kept; pair with a current crumb in `ink`. |
| `tab-ink` | `#989899` | Idle segmented-tab label on `raised` (about 6:1). |
| `tab-ink-hover` | `#c2c2c3` | Idle segmented-tab label on hover. |
| `primary` | `#5016ff` | Primary action fill (Run once, Create New). One per view. Label in `ink` (about 7:1). |
| `primary-hover` | `#5b25ff` | Primary hover. |
| `primary-active` | `#4812e6` | Primary pressed. |
| `violet-ink` | `#7f59f0` | Links, Draft badge, focus ring (at 60%). About 4.1:1 on `surface-100`: source value kept; fine for 14px medium links with underline on hover, flag it for small text. |
| `violet-ink-hover` | `#9b7dff` | Link hover. |
| `focus-violet` | `#7445ff` | 1px inset ring of a focused input, inside a 4px 20% violet halo. |
| `upgrade-ink` | `#6359f0` | Upgrade chip text on its 14% indigo fill. |
| `status-running` | `#59f089` | Running badge text, on a 5% fill of itself, with a green glow. |
| `status-paused` | `#f05959` | Paused badge text, on a 5% fill of itself, with a red glow. |
| `danger` | `#ff6b61` | Destructive menu items (Logout). Highlight fill #e33e31 at 10%. |
| `node-trigger` | `#9875ff` | Trigger node accent: header text, icon, handles, 20% border, 10% fill. Edge gradient stop. |
| `node-trigger-body` | `#272438` | Trigger node inner body. |
| `node-wait` | `#ff75e3` | Wait Until node accent. |
| `node-wait-body` | `#382434` | Wait Until node body. |
| `node-branch` | `#75ffd3` | True/False Branch accent; branch labels TRUE/FALSE. |
| `node-branch-body` | `#243832` | Branch node body. |
| `node-email` | `#75caff` | Send Email accent. |
| `node-email-body` | `#243038` | Send Email body. |
| `node-update` | `#75ff77` | Update Subscription accent. |
| `node-update-body` | `#243824` | Update Subscription body. |
| `node-webhook` | `#ffb575` | Send Webhook accent. |
| `node-webhook-body` | `#382d24` | Send Webhook body. |
| `node-delay` | `#ff7575` | Time Delay accent. |
| `node-delay-body` | `#382424` | Time Delay body. |
| `node-enroll` | `#75aaff` | Enroll in Automation accent. |
| `node-enroll-body` | `#242c38` | Enroll in Automation body. |
| `workspace-pink` | `#e471cd` | Workspace monogram tile (M) in the profile menu. |

## spacing

| token | value | usage |
|---|---|---|
| `space-0-5` | `2px` | Gap between list items and tabs; panel hairline height. |
| `space-1` | `4px` | Node handle offset, tight gaps. |
| `space-1-5` | `6px` | Badge x-padding; main frame inset around the content. |
| `space-2` | `8px` | Icon-to-label gap in buttons. |
| `space-2-5` | `10px` | Nav item gap; zoom toolbar gap. |
| `space-3` | `12px` | Header button gap; menu section padding; node body y-padding. |
| `space-3-5` | `14px` | Node body x-padding. |
| `space-4` | `16px` | Header padding, panel inset from canvas edge. |
| `space-5` | `20px` | Panel body x-padding; table cell x-padding. |
| `space-8` | `32px` | Rail item gap; page padding on desktop. |
| `space-10` | `40px` | Gap between page sections on desktop. |

## radius

| token | value | usage |
|---|---|---|
| `radius-tab` | `2px` | Segmented tabs inside their track. |
| `radius-xs` | `6px` | Breadcrumb link, workspace monogram. |
| `radius-sm` | `8px` | Buttons, badges, inputs, list items, avatar. |
| `radius-track` | `9px` | Segmented tab track. |
| `radius-md` | `10px` | Nav items, main frame, node body, square icon buttons. |
| `radius-tile` | `11px` | Page icon tile (40px). |
| `radius-lg` | `12px` | Nodes, floating panels, tables, open-rail create button. |
| `radius-xl` | `16px` | Dropdown menus. |
| `radius-pill` | `21px` | Branch labels and the IF chip (20px tall). |
| `radius-full` | `9999px` | Handles, endpoints, the collapsed create button. |

## shadow

| token | value | usage |
|---|---|---|
| `shadow-hairline` | `inset 0 1px 0 rgba(255,255,255,0.04), inset 0 0 0 1px rgba(253,253,…` | The inner rim every raised thing carries. |
| `shadow-button` | `0 2px 4px -1px rgba(0,0,0,0.08), 0 1px 1px -1px rgba(0,0,0,0.12), 0…` | Secondary buttons, inputs, list-item hover. |
| `shadow-raised` | `0 4px 8px rgba(0,0,0,0.08), 0 2px 4px rgba(0,0,0,0.12), 0 1px 2px r…` | Active nav pill, zoom buttons, create button, icon chips. |
| `shadow-primary` | `0 2px 6.5px rgba(80,22,255,0.22), 0 4px 4px rgba(80,22,255,0.25), 0…` | Primary button: a violet underglow. |
| `shadow-badge` | `0 1px 2px rgba(0,0,0,0.08), 0 1px 0 rgba(0,0,0,0.12), 0 0 0 1px rgb…` | Badges and canvas pill labels. |
| `shadow-panel` | `0 24px 48px rgba(0,0,0,0.12), 0 10px 18px rgba(0,0,0,0.12), 0 5px 8…` | Floating panels on the canvas. |
| `shadow-menu` | `-10px 32px 64px 2px rgba(0,0,0,0.5), 0 24px 48px rgba(0,0,0,0.12), …` | Dropdown menus. |
| `shadow-frame` | `0 0 0 1px rgba(0,0,0,0.4), 0 0 2px rgba(0,0,0,0.3)` | Main content frame on `bg-app`. |
| `shadow-track` | `0 0 0 1px rgba(0,0,0,0.24), 0 1px 1px rgba(0,0,0,0.05), inset 0 2px…` | Segmented tab track: sunken. |
| `shadow-tab` | `0 2px 4px -1px rgba(0,0,0,0.5), inset 0 0.8px 0 #4b4c4d, inset 0 1p…` | Idle tab: a raised key. |
| `shadow-tab-active` | `inset 0 -1px 2px rgba(0,0,0,0.32), inset 0 2px 4px rgba(0,0,0,0.2),…` | Active tab: pressed in. |
| `shadow-node-drag` | `0 24px 48px rgba(0,0,0,0.32), 0 8px 16px rgba(0,0,0,0.24)` | A node while dragging. |
| `shadow-endpoint` | `0 0 0 3px rgba(255,255,255,0.3), 0 0 4px 3px rgba(0,0,0,0.25)` | White open endpoint at a branch end. |
| `shadow-endpoint-hover` | `0 0 0 5px rgba(255,255,255,0.4), 0 0 4px 5px rgba(0,0,0,0.25)` | Endpoint hover. |
| `shadow-endpoint-snap` | `0 0 0 7px rgba(255,255,255,0.45), 0 0 4px 7px rgba(0,0,0,0.25)` | Endpoint while a dragged node snaps to it. |
| `shadow-nav-indicator` | `2px 0 8px 1px rgba(255,255,255,0.25)` | Glow of the 2px sliding nav indicator. |
| `shadow-focus-input` | `0 0 0 1px #17171c, 0 0 0 4px rgba(117,71,255,0.2), inset 0 0 0 1px …` | Focused inputs. |

## easing

| token | value | usage |
|---|---|---|
| `ease-power3-out` | `cubic-bezier(.25,1,.5,1)` | Things arriving: menus opening, labels fading in, scrim. |
| `ease-power3-in` | `cubic-bezier(.5,0,.75,0)` | Things leaving fast. |
| `ease-power3-in-out` | `cubic-bezier(.76,0,.24,1)` | Default for hover and state colour/opacity/shadow changes. |
| `ease-smooth-in-out` | `cubic-bezier(.7,0,0,1)` | Movement: rail width, sliding nav indicator, panel collapse, radius morph. |

## duration

| token | value | usage |
|---|---|---|
| `duration-fast` | `100ms` | Menu close, menu item highlight. |
| `duration-base` | `150ms` | Hover, focus, menu open, edge opacity. |
| `duration-medium` | `200ms` | Fades: scrim, rail labels, tab active layer. |
| `duration-slow` | `300ms` | Travel: rail width, nav indicator, panel collapse, tab colour. |
| `duration-fade-in` | `400ms` | Page content fade-in. |
| `duration-chart` | `900ms` | Chart line draw-in. |

## blur

| token | value | usage |
|---|---|---|
| `blur-scrim` | `3px` | Full-screen scrim behind the profile menu (with black at 25%); page icon tile. |
| `blur-label` | `4px` | Canvas pill labels (TRUE/FALSE); spinner exit. |
| `blur-menu` | `10px` | Dropdown menu glass. |
| `blur-node` | `16px` | Node shell over the dot grid. |

## opacity

| token | value | usage |
|---|---|---|
| `opacity-edge` | `0.4` | Edges at rest. |
| `opacity-edge-hover` | `0.7` | Edge under the pointer. |
| `opacity-edge-done` | `1` | Edge a run has travelled. |
| `opacity-scrim` | `0.25` | Black scrim strength behind menus. |

## size

| token | value | usage |
|---|---|---|
| `size-rail` | `70px` | Collapsed rail width. |
| `size-rail-open` | `236px` | Expanded rail width. |
| `size-header` | `64px` | Header height. |
| `size-control` | `32px` | Buttons and inputs in the header and toolbars. |
| `size-nav-item` | `36px` | Rail items; nav pitch is 36 + 10 gap = 46px. |
| `size-node` | `400px` | Node width on the canvas. |
| `size-handle` | `8px` | Node connection handle. |
| `size-endpoint` | `12px` | Open branch endpoint. |

## type

Families: `sans` = "Inter", "Inter Fallback", ui-sans-serif, system-ui, sans-serif; `mono` = ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace

| style (class) | size / line | weight | tracking | usage |
|---|---|---|---|---|
| `.page-title` (Display) | 24px / 32px | 600 | — | Page title under the icon tile. |
| `.heading` (Display) | 32px / 0.923 | 700 | -0.03em | h1–h6 default: tight leading, -3% tracking. |
| `.lead` (Display) | 16px / 1.5 | 500 | -0.01em | Intro paragraphs. |
| `.brand-name` (Display) | 15px / 20px | 550 | -0.01em | Product name beside the logo in the open rail. |
| `.label-strong` (UI) | 14px / 24px | 550 | — | Current breadcrumb, panel titles, row titles. |
| `.ui` (UI) | 14px / 24px | 500 | — | Buttons, nav labels, menu items. The default UI text. |
| `.body` (UI) | 14px / 24px | 400 | — | Descriptions and table text. |
| `.tab` (UI) | 14px / 20px | 500 | -0.2596px | Segmented tabs; the active one goes 600. |
| `.caption` (UI) | 12px / 16px | 400 | — | Menu secondary lines, plan names. |
| `.badge` (Labels) | 12px / 24px | 550 | — | Status badges, counts. |
| `.overline` (Labels) | 12px / 24px | 550 | — | Section labels in panels, uppercase, `ink-50`. |
| `.pill-label` (Labels) | 12px / 24px | 700 | — | Branch labels and the IF chip on canvas. |
| `.node-kind` (Node) | 14px / 24px | 500 | — | Node header, in the node's accent. |
| `.node-title` (Node) | 14px / 24px | 600 | — | First line of the node body, `ink`. |
| `.node-desc` (Node) | 14px / 20px | 500 | — | Second line of the node body, `ink-40`. |
