---
name: debugging-frozen-ui
version: 1.0.0
description: Use when a web UI freezes on skeletons with a clean console.
license: MIT
---

# Debugging a Frozen UI (silent render-loop death)

## When to use

The app shows skeletons or stale content forever, a reconnect indicator spins, but every
network request succeeds, every store is populated, and there are ZERO console errors. The
UI never hears about data it demonstrably has. Also covers headless-browser reproductions
that behave differently from a real user's visible tab.

## Root cause class

An unhandled exception inside a reactive framework's update chain (Svelte 5 `$derived`/
effects, React render, Vue computed) kills the render scheduler for the WHOLE app, not
just the component that threw. One bad row in a list is enough to freeze every component.
Typical trigger: a formatting helper calling `.trim()`/`.split()`/indexing on a
possibly-null or possibly-undefined API field.

## Diagnostic order (in the order that pays)

1. **Read the dev server's terminal log, not just the browser console.** Unhandled errors
   in the reactive chain often surface only in the bundler/dev-server stderr; browser
   console hooks (window.onerror, CDP console mirrors) can miss them entirely.
2. **Check `document.hidden` first in any headless reproduction.** Many apps defer polling,
   refreshes, and stream retries while hidden, so a headless harness tab produces false
   "UI is dead" evidence in every direction. Spoof visibility before concluding anything:
   inject at document start `Object.defineProperty(document,'hidden',{get:()=>false})` plus
   the same for `visibilityState`, and dispatch a synthetic `visibilitychange`. Any repro
   done without this is suspect.
3. **Prove render-death vs data-death before reading code:**
   - MutationObserver on the app root: 0 mutations over several seconds = render dead.
   - `performance.getEntriesByType('resource')`: requests completing = data path fine.
   - Renderer CPU profile: pegged CPU = infinite reactive loop; idle CPU = swallowed
     exception. (If a CDP session to the tab times out on `Runtime.evaluate`, the main
     thread is jammed — fresh tab and profile from birth.)
4. **Render store state directly in the DOM** (a debug binding) to compare what the view
   layer sees against what the store holds. If a component's own read of a flag disagrees
   with the store, suspect module duplication.
5. **Count module copies in the bundle:** grep the built asset for a unique string literal
   from the suspect module and count occurrences. Multiple copies = two module instances,
   each with its own state — the console talks to one, the UI renders another.
6. **Bisect bundles, not theories:** run the old build against the current backend (and
   vice versa) to split client-vs-server blame before reading source.
7. **Restart the dev server after heavy HMR editing** — repeated hot edits can duplicate
   module evaluations (same file loaded multiple times under different ids) and fabricate
   bugs that do not exist in a clean build.

## Prevention

- Null-safe every possibly-null API field at the boundary where it enters a reactive
  computation — defensive formatting helpers, not scattered guards.
- Normalize server payloads server-side (titles, names, counts are always strings/numbers,
  never null) so no client inherits the landmine.
- Add a regression test for the exact payload shape that broke (e.g. a list containing one
  null-title row renders without throwing).
