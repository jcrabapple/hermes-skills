---
name: web-game-build
description: Use when building a playable browser game.
version: 1.0.0
author: Damien (Hermes)
license: MIT
metadata:
  hermes:
    tags: [game, canvas, javascript, testing, publishing]
    related_skills: [html-visual-artifacts, here-now, modern-web-guidance]
---

# Building a browser game that is actually proven to work

## When to Use

Any request to build a web game, arcade toy, browser playable, or canvas mini-game, and any request
to prove such a game works rather than just render.

Deliverable is a playable artifact plus evidence: a rule test suite that passes on Node and a real
browser session where ticks advance, input steers, and the round resolves.

## Architecture: rules module + renderer

Split every game into two files:

- `logic.js` — pure rules, no DOM. Wrap in a UMD shim so both Node and the browser load it:
  ```js
  (function (root, factory) {
    const api = factory();
    if (typeof module === 'object' && module.exports) module.exports = api;
    if (root) root.GameName = api;
  })(typeof globalThis !== 'undefined' ? globalThis : null, function () { /* ... */ });
  ```
- `index.html` — canvas, input, audio, HUD. Timing lives here, not in the rules.

Rules API that survives contact with tests: `createGame(opts)`, `step(state, intents)` returning an
event list, plus any AI as `chooseAiMove(state, id, rng)`. State is plain data and a grid the tests
can mutate directly.

Design notes that paid off:
- Represent the board as `Uint8Array(cols*rows)` with one value per owner. Collision checks, flood
  fill, and AI lookahead all read the same array; no object churn per cell.
- Store direction as an index into a 4-entry vector table so a 180-degree reversal is `(d + 2) % 4`.
- Seed all randomness (`mulberry32`) from `opts.seed` so orb/enemy behaviour is reproducible in tests.
- Add an `endless` flag that suppresses the win condition. Without it, tests that park one combatant
  immediately end the round and every downstream assertion silently reads a frozen state.
- Solo vs 2-player end conditions differ: a solo round is over when the only rider dies, not when
  one rider remains.

## Rule tests (test.js, plain node assert)

Cover, at minimum: movement per tick, illegal reversal ignored, wall death, own-trail death, closing a
loop, head-on draw, every power-up's consumption and cap, flood fill on open and blocked boards,
AI picks the only safe exit, AI avoids a lethal move, AI prefers a reward, AI survives N ticks alone,
seeded determinism, and one full scripted round that terminates.

Run with plain `node test.js` (a tiny `test(name, fn)` helper beats a framework dependency).

## Browser verification

Serve locally, do not open `file://` (module/MIME surprises hide there); port 8765 and 8899 are taken
on Jason's desktop, pick something else.

1. Boot check: `typeof window.__game` plus initial state.
2. Expose `window.__game = { state(), start, reset, push }` from the page for automated driving. Do
   not infer gameplay from screenshots alone.
3. Drive it: dispatch `KeyboardEvent`s (`code: 'ArrowRight'`) and `PointerEvent`s for swipe input.
4. Assert on state deltas: tick advanced, expected head coordinates, pause freezes ticks, restart
   resets tick to 0, round reaches `over` with a winner, HUD text matches state.
5. Pixel proof that rendering ran: `ctx.getImageData` and count non-black pixels.
6. Frame-rate sanity: ticks over a wall-clock wait should match the intended interval. A tab that
   went idle mid-session throttles `requestAnimationFrame` and reports a nonsense rate; re-measure
   after a fresh navigation before believing a timing bug.

## Layout pitfall (universal)

A 16:9-ish board sized only by width overflows the viewport height and forces scrolling. Size it by
both axes with one variable used by every element that must line up:

```css
--board-w: min(96vw, 1120px, calc((100svh - 104px) * 1.64706));
```

Verify with `document.documentElement.scrollHeight <= window.innerHeight` at 1280x720, 390x844
(Emulation.setDeviceMetricsOverride), and a short desktop height.

## Shipping

Publish the folder with the here-now skill, then re-verify the live URL on a cache-busted
navigation (`?v=2`) and confirm `performance.getEntriesByType('resource')` statuses. `test.js` gets
served alongside the site; harmless, and it is proof the rules are tested. Add a data-URI SVG
favicon or the live host requests a missing `/favicon.ico`.

## Feel details worth the code

Glow without the per-frame cost: paint trail cells incrementally into an offscreen canvas, then
composite that canvas twice (once with `ctx.filter = 'blur(9px)'`, once sharp). Screen shake on
collisions, particle bursts, and short WebAudio oscillator blips (wrapped in try/catch) buy more
perceived quality than any amount of extra rendering code.
