---
name: mobile-web-layout
description: Use when mobile layouts look broken or cramped on a phone.
---

# Mobile Web Layout Remediation

Patterns for the common ways a desktop-fine layout breaks on phones: form
inputs squeezed to nothing, headers wrapping into ragged rows, touch targets
too small, safe-area/notch collisions, fixed overlays (drawers/pills) hiding
behind the sticky header. Each pattern below was hit live on FeedEcho
(Aug-Sep 2026); the fixes are app-agnostic. Session detail: `feedecho`
skill, `references/mobile-form-layout-1.26.2.md` and
`references/mobile-navbar-redesign-1.26.3.md`.

## 1. Form inputs squeezed to nothing (flex-squeeze)

**Symptom:** label text sits beside the input on one flex line and the input
is `flex: 1; min-width: 0`, so on a narrow viewport it collapses to whatever
width the label leaves over. Measured 30px on FeedEcho's "Name" input — typed
content unreadable.

**Fix (mobile media block only; desktop untouched):**

```css
.form-row label { display: block; width: 100%; }   /* label on its own line */
.form-row input[type="text"],
.form-row input[type="url"],
.form-row input[type="email"],
.form-row input[type="password"] { flex: 1 1 100%; width: 100%; }
.form-row input[type="number"] { flex: 1 1 100%; width: 100%; min-width: 5rem; }
.form-row button { flex: 0 0 auto; }                /* don't stretch */
.form-row .controls { width: 100%; }               /* standalone-label pairs */
```

- Number inputs (poll intervals, ports) keep `min-width: 5rem` so they stay
  tappable/readable instead of shrinking to ~2 digits.
- **Audit sr-only labels**: any screen-reader-only label in the row renders as
  a floating empty line above its input in the stacked layout — convert it to
  a real visible label and move the hint out of the placeholder.

## 2. Header wrapping into ragged rows

**Symptom:** a sticky header carrying brand + page tabs + theme toggle +
account email/logout flex-wraps into 3-4 ragged rows on phones (390px → 3,
320px → 4), and the email ellipsizes to garbage.

**Fix — two-row header with a scrollable tab strip:**
- **Row 1:** brand left, theme toggle right, account avatar far right.
- **Row 2:** the page tabs as a full-width horizontally scrollable strip
  (`flex-wrap: nowrap; overflow-x: auto;` hidden scrollbar). Cut-off of the
  next tab is the scroll cue; every primary destination stays one tap away.
- Collapse secondary account actions (email, logout) into a **zero-JS
  `<details>` menu** behind a first-initial avatar. The panel shows the FULL
  email (wrapping, never ellipsized) and a full-width 44px logout. Native
  `<details>` gives keyboard + screen-reader behavior for free.
- Desktop keeps one inline row and `display:none` the details menu at the
  desktop breakpoint, so **exactly one copy of account links exists per
  breakpoint** (AT + tab order see only one).

Why not the alternatives (from a Kimi K3 design consult): 7-9 flat,
equal-weight destinations are too many for a bottom tab bar and too important
to hide behind a hamburger.

**Rules:**
- All header touch targets >= 44px. Remove any small-screen font/padding
  shrink that would drop targets below touch size — let the strip scroll
  instead.
- Safe-area padding via `env(safe-area-inset-*)` when the app ships
  `viewport-fit=cover` (notch/home-indicator collision).
- **Nav test helpers:** when nav children are hoisted in/out of their
  container (e.g. theme toggle and account menu moving out of `.nav-links`),
  re-check any regex helper that slices the nav markup — anchor it to the
  container's OWN close tag, not `</nav>`, or it silently over-matches into
  whatever now sits after the div.

## 3. Fixed overlays behind the sticky header (z-index + offset)

**Symptom:** an off-canvas drawer or floating pill (`position: fixed`) slides
in *underneath* the sticky navbar — its top is hidden, or a hardcoded `top:`
offset lands inside the header. Hit 2026-09-01 on FeedEcho's reader: the
mobile feeds drawer (`z-index: 90`) and the "N new — Load" poll pill
(`top: 80px; z-index: 95`) both rendered behind the navbar (`z-index: 100`),
so the drawer's heading was covered and the pill was invisible.

Two root causes, both mobile-specific:

- **The wrapped header is much taller than on desktop.** A `flex-wrap`
  navbar measuring 53px at 1280px is ~105px at 390px. A `top:` offset that
  clears the desktop header lands *inside* the mobile one.
- **z-index below the header.** Any fixed overlay with `z-index < header`
  renders behind it wherever the two overlap.

Fix rules:

- Give every fixed overlay (drawers, pills, toasts) a z-index **above** the
  header's — 110 > 100 here. Overlay layers should sit in one band above the
  chrome, not scattered between content and header.
- **Measure, don't guess the offset.** In Playwright, read
  `navbar.getBoundingClientRect().height` at the target widths (390px,
  1280px), then set the overlay `top` to header height + ~11px per
  breakpoint (media query for the mobile value). A desktop-only value is
  always wrong on phones.
- **Raising the drawer above the header covers its own opener.** The ☰
  toggle that opened the drawer now sits underneath it — add a close button
  (×, 44px target) inside the drawer itself, `display: none` at desktop
  widths where the drawer is a normal sidebar.

Verify with the same measurement script after the fix: drawer z-index > nav
z-index, close button visible, pill `top` clears the header.

## 4. Composer/toolbar controls overflowing at narrow widths

**Symptom:** a rich input composer (tools + model picker + send) that renders
fine on desktop is clipped at 390-320px: the model label truncates to `De…`,
a chip beside the workspace picker is cut off at the right edge, and touch
targets sit at 28-36px. Hit live on the DeepSeek Harness web client
(2026-09-03); project-specific detail and the verification loop in
`references/deepseek-harness-web-client-mobile.md`.

Fixes, all scoped to `@media (max-width: 480px)` unless noted (desktop
touched only where a fix says so):

- **Two-row composer split.** One flex line carrying many tools + model +
send will always clip at ≤390px. Split it into two explicit rows below 480px
(tools on row 1, model + send on row 2), or `flex-wrap: wrap` the tool
group. Reflow; never shrink the send/model targets to fit.
- **Drop width caps on the primary trigger.** `max-width: 45cqw` (or any
cap) truncates a long model name that would otherwise fit the full row
("DeepSeek-V4-Pro Max" → "De…"). Remove the cap below 480px; the label
keeps its own `text-overflow: ellipsis` as the backstop.
- **Chips on one flex line wrap instead of shrink.** Two chips sharing a row
(workspace + preset), each `white-space: nowrap` + ellipsis, cannot shrink
below their text — the right one clips off-screen. Add `flex-wrap: wrap` +
`row-gap` to the shared row so the second chip drops to its own line.
- **Hero dead band = desktop centering.** `justify-content: center` on the
scroll body is a desktop-height choice; at phone height it leaves a huge
blank band above the title. Below 480px use `flex-start` plus
`padding-top: clamp(24px, 12vh, 96px)`.
- **Touch targets via `pointer: coarse`, not width.** A width-based media
bump to 44px also enlarges targets in small desktop windows; `(pointer:
coarse)` matches real touch devices at any width. Where the visual box must
stay small, expand the hit area invisibly: `position: relative` on the
control + `::after { content: ""; position: absolute; inset: -8px; }`.
- **Hide desktop scrollbars on touch.** An authored `::-webkit-scrollbar`
  renders a permanent thumb on a phone, where the platform uses auto-hiding
  overlay bars — it reads as a desktop webview. `@media (pointer: coarse) {
  html { scrollbar-width: none; } ::-webkit-scrollbar { display: none; } }`.
  Screenshots taken with pointer emulation off legitimately still show it.
- **16px font kills iOS tap-zoom.** Safari zooms the page into any tapped
control whose computed font-size is < 16px. Give small toolbar
selects/triggers `font-size: 16px` (scope under `pointer: coarse` if
desktop must keep the compact size).
- **Bottom safe-area on the composer.** With `viewport-fit=cover` in the
meta, pad the composer's bottom edge by `env(safe-area-inset-bottom)` —
`padding-bottom: calc(8px + env(safe-area-inset-bottom))` keeps the send row
clear of the home indicator; the env resolves to 0 on desktop, so the calc
is a no-op there.

## 5. Phantom blank line from a reserved-empty status element

**Symptom:** a persistent empty gap between the toolbar and the first piece of
content, reported as "a strange empty gap on mobile". A status/search-feedback
div given `min-height` (to prevent layout shift while typing) reserves a line
on EVERY page load — subtle on desktop, glaring at phone width where vertical
space is scarce.

Fix: an element that is usually empty must not cost space when it is empty.

```css
#search-status { margin: 0.4rem 0 0; }
#search-status:empty { display: none; }   /* JS clears textContent to '' -> :empty */
```

The `:empty` selector applies as long as the JS clears via `textContent = ''`
(no whitespace, no child nodes). The shift risk only exists during the moment
the user is typing; paying a permanent line of vertical space for it on every
page is the wrong trade.

## 6. Bottom-docked chrome: tab bars and bottom sheets

**Symptom:** a composer/dialog meant to dock to the bottom of a phone screen
floats mid-viewport or pins to the TOP instead, and toasts/overlays land
underneath the bottom tab bar. Hit live on a fediverse client's mobile
composer (Sep 2026); the fixes are app-agnostic.

- **A native `<dialog>` cannot be docked with `bottom: 0` alone.** The
  user-agent stylesheet sets `top: 0` on `dialog:modal`, so `bottom: 0` +
  `margin: 0` resolves against a top anchor at full height and the sheet
  renders at the top of the viewport. `top: auto` is the load-bearing line:

```css
@media (max-width: 560px) {
  dialog[open] {
    top: auto;            /* neutralize the UA top:0 before bottom:0 can win */
    bottom: 0; left: 0; right: 0;
    width: 100%; max-width: 100%;
    margin: 0; max-height: 92dvh;
    border-radius: var(--radius-lg) var(--radius-lg) 0 0;
    padding-bottom: calc(12px + env(safe-area-inset-bottom));
  }
}
```

  Add a drag handle (`::before`, small centered rounded bar) — the affordance
  that reads as "sheet" rather than "dialog".
- **A bottom tab bar is a fixed overlay like any header.** Offset bottom-float
  chrome (toast host, snackbars, FABs) by the bar's height plus
  `env(safe-area-inset-bottom)` or it renders underneath the bar. Same
  z-index discipline as the sticky-header case in section 3, mirrored.
- **Content must out-scroll the bar.** Bottom padding on the scroll container
  >= bar height + safe area. Content passing under the bar mid-scroll is
  normal; the bug is the LAST row failing to clear it, which is only visible
  scrolled to the end (see verification step 7).
- **Multi-control footers stack, they do not shrink.** A composer footer of
  [toolbar | visibility select | Post] collides below ~420px. Below that
  breakpoint give the select its own full-width row and the primary action
  (`Post`) its own full-width row. Also `resize: none` on the textarea under
  `(pointer: coarse)` — a resize grip is unreachable on touch and mangles the
  sheet.
- **Mixed `<a>` and `<button>` tabs drift apart unless typography is spelled out on the
  shared class.** A `font: inherit` / `color: inherit` on the button-only modifier (an
  overflow "More" tab) resets it to the body font size and full-strength ink, so its label
  is bigger, brighter, and sits on a different line box than its siblings. Put
  `font-family: inherit; font-size; font-weight; line-height; margin: 0; appearance: none`
  on the shared `.tab` rule, never `font` shorthand on the variant, and give bare and
  badge-wrapped icons the same fixed box. Verify by reading computed `fontSize`/`color` and
  the label/icon `getBoundingClientRect().top` of every tab: all must match exactly.
- **A whole-card tap target flashes the entire card on every inner tap in Chrome Android.**
  A card made clickable (`cursor: pointer` + click handler to open a detail view) becomes
  the element Chrome paints its native tap-highlight over, so tapping a favourite/boost
  button inside it flashes the whole post. Set `-webkit-tap-highlight-color: transparent`
  on the card (it inherits to the card's controls) and give the inner buttons an explicit
  `:active` background so taps still read as acknowledged. Not reproducible headless (no
  highlight is painted); verify the rule ships in the served CSS and confirm on a phone.
- **The primary action leaves the tab bar entirely — it becomes a circular FAB
  floating ABOVE it.** A "Post"/"+" tab is an action wearing a destination's
  slot: it competes for the 4-5 available tabs and it neither navigates nor
  lights up like the others. Do not just resize or lift it in place — a button
  nudged up inside the bar (`margin-top: -14px` and friends) reads as
  MISALIGNMENT, not emphasis, and the user will ask for it to line up. The
  request that resolves this is "take it out of the toolbar and make it a
  floating button above it": render a separate component beside the tab bar
  (never a child of it), `position: fixed`, 56px circle, accent fill, icon only
  with an `aria-label` since no text rides along, plus a small scale-down on
  `:active`:

```css
.mobile-fab {
  position: fixed;
  right: max(1rem, env(safe-area-inset-right, 0px));
  bottom: calc(56px + env(safe-area-inset-bottom, 0px) + 12px); /* bar + gap */
  z-index: var(--z-nav);   /* same band as the bar, above content */
  width: 56px; height: 56px; border-radius: 50%;
  background: var(--accent); color: var(--on-accent);
  box-shadow: var(--shadow-pop); border: none;
}
@media (min-width: 920px) { .mobile-fab { display: none; } } /* rail owns compose */
```

  Mount it only when signed in (same guard as the tab bar) — a compose FAB on
  the start screen opens a composer with no session. Hide it at the desktop
  breakpoint where the rail already carries Post, or posting has two entry
  points on desktop. And **re-derive the bar's grid column count** after the
  control leaves: a bar laid out `repeat(5, 1fr)` was sized for the old child
  list, so a stale count leaves a phantom empty column that reads as a gap.
  Verify by measurement — the FAB's `innerHeight - rect.bottom` must equal the
  bar height + the 12px gap, `innerWidth - rect.right` the side inset, and
  tapping it must open the composer sheet.

### Keyboard-safe bottom sheets

Docking a sheet to `bottom: 0` is not enough on a phone: **the layout viewport
does not shrink when the on-screen keyboard opens**, so a flush-bottom sheet
stays put and the keyboard covers the textarea and the button under it — the
composer becomes unusable exactly when typing. The *visual* viewport does
shrink, so the overlap between the two IS the keyboard height; lift the open
sheet by that overlap.

```ts
export function installKeyboardSheetFix(): void {
  const vv = window.visualViewport
  if (!vv) return
  const update = () => {
    // Ignore URL-bar jitter; a keyboard is >150px.
    const overlap = Math.max(0, window.innerHeight - (vv.height + vv.offsetTop))
    document.querySelectorAll<HTMLDialogElement>('dialog[open].sw-dialog').forEach((dlg) => {
      if (overlap > 150) {
        dlg.style.bottom = `${overlap}px`
        dlg.style.maxHeight = `${Math.max(200, vv.height - 16)}px`
      } else {
        dlg.style.bottom = ''
        dlg.style.maxHeight = ''
      }
    })
  }
  vv.addEventListener('resize', update)
  vv.addEventListener('scroll', update)   // iOS pans the visual viewport
  window.addEventListener('resize', update)
}
```

Install once at app mount. The load-bearing details: threshold the overlap
(>150px) so URL-bar show/hide does not bounce the sheet; cap `maxHeight` to
the visual viewport while the keyboard is up, or the lifted sheet's top runs
off-screen; clear both inline styles when the keyboard closes so the CSS
docking takes over. `vh`/`dvh` units alone do NOT fix this — they track the
layout viewport, and on iOS `dvh` never includes the keyboard.

### Close targets: 44px circle on desktop, FAB on a full-screen dialog

**Symptom:** the "×" that closes a reader/dialog is a bare font-sized glyph in
the corner — too small to tap and easy to miss visually.

- Desktop: give the close button a real 44px circular hit target with a hairline
  border (`border-radius: 50%`, flex-centred glyph), not a bare glyph.
- Under the breakpoint where the dialog goes full-screen (~640px), turn it into
  a fixed FAB bottom-right: 56px circle, ink fill, light glyph, z-index above
  the dialog content. `position: fixed` inside a native `<dialog>` is
  viewport-relative and works fine.
- Offset the FAB's `bottom` by the dialog's own footer bar height (plus safe
  area) so it never covers the "read at source" link — a FAB pinned to the
  bottom edge overlaps an in-dialog footer.
- Verify by measurement at emulated phone metrics, not by eye: rect size (56px),
  right-edge and bottom-edge offsets, background fill, and a tap that closes.

## 7. Related mobile-fit patterns

- Viewport height / 100vh overflow (full-screen tools, keyboards): see the
  `mobile-viewport-fit` skill — `100dvh`, `flex-shrink: 0` on fixed chrome,
  `min-height: 0` on flexible content.
- Accessible nav/disclosure semantics (aria-current, landmarks, focus):
  see the `web-accessibility` skill.
- Modern platform patterns for mobile UI (scroll-snap carousels, top-layer
  drawers/popovers, pull-to-reveal, scroll affordances, container queries):
  check the `modern-web-guidance` skill first
  (`DISABLE_TELEMETRY=1 npx -y modern-web-guidance@latest search "<pattern>"`);
  guides carry per-browser Baseline data and fallbacks (e.g.
  `navigation-drawer`, `pull-to-reveal`, `scrollability-affordance-hints`).

## Verification methodology (screenshot, not hoping)

1. Render the REAL page HTML (test client with auth, not a mockup) to files.
2. Headless Chrome screenshots at **390px** (bug width), **320px** (worst
   case), **1280px** (regression guard) — before and after.
3. For hover/click-only states (open menus, popovers), force the attribute in
   a small harness (`<details open>`), because headless screenshots can't
   click.
4. Pin the CSS contract with tests (assert the mobile rules exist), red-checked
   against the pre-fix tree (stash fixes, run, unstash).
5. Cache-busted assets: bump the `?v=N` on ANY asset change and prove the
   live page serves the new version (`curl ... | grep -o 'style.css?v=[0-9]*'`)
   — stale CSS is the #1 "I deployed but still looks old" cause.
6. **Measure overflow, never eyeball it.** Per route, in-page:
   `document.scrollingElement.scrollWidth > clientWidth` and report the px
   delta. A screenshot hides a 4px overflow; the number does not. Sweep EVERY
   route at 390px and 320px — the view that looks fine is the one that bleeds.
7. **Measure clearance under fixed bottom chrome.**
   `window.scrollTo(0, scrollingElement.scrollHeight)`, then compare the last
   row's `getBoundingClientRect().bottom` against the tab bar's `.top`; expect
   a real gap, not equality. Include any floating action button in the same
   `getBoundingClientRect()` pass — its bottom gap must equal bar height + its
   offset, and a tap must open its sheet (a FAB wired to nothing removes the
   only compose affordance at phone width, and no route- or screenshot-level
   check catches that).
8. **CDP device emulation: pass explicit dimensions.**
   `Emulation.setDeviceMetricsOverride` with `mobile=True` and no width/height
   falls back to Chrome's legacy 980px mobile viewport — `innerWidth` reports
   980 and the whole audit is fiction. Supply width+height (plus
   `screenWidth`/`screenHeight`), or emulate a narrow *desktop* window
   (`mobile=False, width=390, deviceScaleFactor=2`); for a page whose viewport
   meta is `width=device-width, initial-scale=1` the layout result is
   identical. Apply the override AFTER the document loads, re-apply/verify
   `innerWidth` after every navigation, and assert the viewport before
   trusting any measurement — an emulation override does not survive a
   reload.
9. **Simulate the keyboard to verify a bottom sheet lifts.** A desktop browser
   has no keyboard, so `visualViewport` never changes on its own — override it
   in-page and dispatch the event the fix listens for:
   `Object.defineProperty(visualViewport, 'height', { value: 380, configurable: true });
   visualViewport.dispatchEvent(new Event('resize'))`. Assert the sheet's
   `style.bottom` equals the overlap exactly (844 − 380 = 464) and
   `dlg.getBoundingClientRect().bottom <= 380`. Only a real phone confirms the
   feel, but this proves the math and the wiring before shipping it.
