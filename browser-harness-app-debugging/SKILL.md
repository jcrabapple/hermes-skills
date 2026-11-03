---
name: browser-harness-app-debugging
description: Use when a harness-tested web app looks frozen or empty.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [browser, debugging, web, hmr, visibility]
    related_skills: [browser-tool-failures, omp-assistant-harness]
---

# Debugging Web Apps Through the Headless Browser Harness

## When to Use

Load this when reproducing or debugging a live web app through the headless browser
harness and the app appears frozen, empty, or half-loaded — especially when store state
looks right but the DOM does not update, or the symptom only appears under the harness.

## Before believing any "frozen" reproduction

1. **Check `document.hidden` first.** Harness tabs are hidden, and apps commonly defer
   polling, stream retries, and visibility-gated work while hidden — a healthy app looks
   like an empty store and a frozen DOM. Spoof visibility before diagnosing:
   `Object.defineProperty(document,'hidden',{value:false})` plus dispatch a
   `visibilitychange` event, and force-run the deferred path if the app cached its
   hidden state at boot (a fresh reload after the spoof beats a live flip).
2. **Restart the dev server and retest from a clean boot before module theories.**
   Repeated edits against one dev server corrupt its HMR module graph: the same file
   gets evaluated multiple times under different ids, so the console runs one instance
   while the UI renders another — store state is correct, the DOM never updates, and it
   masquerades as "two module copies / a bundler duplication bug".
3. **Tail the dev server log, not just the browser console mirror.** A crashing render
   helper (e.g. `.trim()` on a null field) freezes everything that renders it while the
   console shows only a scattered error; the server log catches the full stack with the
   source line.
4. **Verify DOM liveness directly, not through the app's own probes.** Probes imported
   via HMR can be polluted by earlier state. Mark a component's own read of the suspect
   value into the DOM (e.g. render `loaded` as text) — if that value is stale while the
   console sees it fresh, you have two module instances; if both are fresh but the DOM
   does not change, mutations are the problem.
5. **Prove pollution vs truth with a count of module evaluations keyed by URL** injected
   at the module's top level. >1 evaluation of one URL in a clean boot = real duplication;
   >1 only after a session of edits = HMR pollution.
6. **Instrument state transitions at the source** (`open()`/`close()`/phase setters) and
   log the exact execution path before reading UI symptoms — a generation guard or
   visibility gate eating a callback shows up there first.

## When the store is right but the view is wrong

- State machines that complete in the console while the UI stays stale mean the rendered
  component holds a different module instance — see rule 2.
- `cdp Input.insertText` delivers real input, but synthetic `dispatchEvent` does not
  trigger Svelte bindings reliably; set values through real input events when the test
  depends on framework reactivity.

## Verifying JS edits and embedded iframes
- Force a real reload (`cdp('Page.reload', ignoreCache=True)`) after editing ES-module code before asserting behavior — hash-URL navigation (`goto_url('...#/route')`) does not re-import modules, so the page keeps running the pre-edit code and a passing check proves nothing.
- Basic-auth pages can be tested without touching the login UI: `cdp('Network.enable')` then `cdp('Network.setExtraHTTPHeaders', headers={'Authorization': 'Basic ...'})` before navigation, and clear the header + sessionStorage afterwards so credentials don't leak into the next page.
- Cross-origin iframes (OAuth/Link popups like Plaid) are invisible to same-tab `Runtime.evaluate`: find them with `cdp('Target.getTargets')`, then `cdp('Target.attachToTarget', targetId=..., flatten=True)` and evaluate with that `session_id`. When the iframe only needs to be confirmed openable, close it at the first screen — completing a real flow can consume a scarce resource (see paydown-budget).

## Bisecting client-vs-server regressions

- Test each phase's deployed bundle against the current gateway, and the current client
  against an older gateway, before assuming the newest phase broke it — server-side data
  shapes (e.g. a new null field) break old clients.
- When a crash depends on data, query the data source for the trigger records (e.g.
  sessions created by probe/test scripts) and null-guard every formatting helper AND
  normalize the field at the gateway layer, so old and new clients are both safe.
- Hard reloads after HMR edits give dirty observations; a fresh tab + clean server boot
  is the only trustworthy reproduction.
