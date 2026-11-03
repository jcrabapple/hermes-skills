---
name: pwa
author: jason
description: "Use when making a web app installable as a PWA."
license: MIT
category: web
version: 1.0.1
metadata:
  hermes:
    tags: [pwa, service-worker, offline, manifest, installable, web]
    related_skills: [modern-web-guidance, mobile-web-layout, web-app-design-remediation]
---

# PWA: making a web app installable

## When to Use

- A web app should be "installable", "a PWA", or "work offline".
- Before adding an install prompt, home-screen icon, or offline fallback to a served web app.

Workflow for turning an existing served web app (FastAPI/Flask/static host) into an installable PWA: manifest, service worker with offline support, and browser verification before claiming done.

## Order of work

1. **Read the app's routing and static layout first.** The service worker's scope is determined by its URL path; everything downstream depends on where it can be served from.
2. **Generate icons** from the existing favicon/logo (SVG source ideal):
   `magick -background none icon.svg -resize 192x192 static/icons/icon-192.png` (repeat for 512, plus `-resize x256 -gravity center -extent 256x256` variants for maskable). Generate apple-touch-icon (180x180, opaque background — iOS does not respect transparent PNGs).
3. **Manifest** at `/manifest.webmanifest`: `name`, `short_name`, `start_url`, `display: standalone`, `theme_color`/`background_color` matching the app's existing theme, and icons including at least one 512px maskable (`"purpose": "maskable"`). Add `shortcuts` for the app's 2-3 most-used pages.
4. **Service worker.** See `references/sw-patterns.md` for the caching strategy table and versioning scheme. Non-negotiables:
   - Serve the worker from the site root (`/sw.js`) — a worker under `/static/` can only ever control `/static/*` and the app never installs. Route it in the app framework if the file physically lives elsewhere.
   - Never cache anything that mutates state: write/API-mutation endpoints, login, CSRF-fetching routes must bypass the cache entirely.
   - Cap runtime caches (especially images/cover art): opaque and large-image responses eat quota; evict with LRU (`caches.open(...).then(c => c.keys())` + `c.delete`).
5. **Offline fallback page** (`/offline`) rendered by the app so it carries the site's template/theme; worker serves it for uncached navigations on fetch failure.
6. **Tests** must include: every precached URL resolves 200, manifest serves 200 from root, sw.js serves with correct scope, offline fallback exists. A single 404 in the precache list blocks the entire install.
7. **Verify in a real browser, not just unit tests.** Use Playwright headless Chromium (see `references/browser-verification.md`) to confirm: worker installs and controls the page, Chrome reports no real installability errors, and with `context.set_offline(True)` the cached pages render and uncached ones hit the fallback.
8. **Deploy note for the user:** iOS installs only via Share → Add to Home Screen (no install prompt); offline has only what the user has already browsed.

## Web push (when notifications are part of the ask)

1. VAPID public key usually comes from the backend (Mastodon/GTS expose it at `/api/v2/instance` → `configuration.vapid.key`); never generate a client-side key.
2. Flow: `Notification.requestPermission()` → `pushManager.subscribe({ userVisibleOnly: true, applicationServerKey })` → POST the subscription to the backend → PUT to change alert types → DELETE to disable.
3. Alert sets: enumerate the platform's full alert list, not just the common ones. Mastodon-family APIs use dotted field names for admin alerts (`admin.sign_up`, `admin.report`) — if the UI uses underscored keys, map both directions or the server accepts the unknown field and the toggle silently does nothing.
4. Keep the SERVER's alert set authoritative: on load, fetch the stored subscription and reconcile local mirrors to it (prefs changed elsewhere, defaults extended between releases).
5. Show test notifications via the SW registration's `showNotification()`, not `new Notification()` — the SW path still fires when the page is closed, which is the whole point.
6. SW needs `push` (decrypt, showNotification) and `notificationclick` (resolve the notification's API id, then open/focus the right route — notification ids are frequently NOT status ids).

## Audit first

Before scaffolding PWA or push into an app you didn't build, grep for existing wiring (manifest link, SW registration, push state module) and verify it end-to-end (manifest 200, sw.js 200 with scope, icons real dimensions, VAPID live). Features often exist partially; the correct job is usually completing the gaps, not rebuilding.

## Pitfalls

- **SvelteKit 3 removed `$service-worker`.** Use `immutable` + `assets` from `$app/manifest` (arrays of
  `{ path }`, paths RELATIVE like `_app/immutable/...`; prefix `/` before `cache.addAll`), `version`
  from `$app/env`, and the typed scope `self` from `$app/service-worker`. The worker must live at
  `src/service-worker/index.ts` with its own `src/service-worker/tsconfig.json`
  (`{"extends": "$app/tsconfig/service-worker", "include": ["."]}`) and the root tsconfig must
  `"exclude": ["src/service-worker"]`, or `svelte-kit sync` warns `tsconfig_invalid` and svelte-check
  can't resolve the modules. Verify with `npx tsc -p src/service-worker/tsconfig.json --noEmit`.
- **Don't prerender the offline page in an app whose root layout load hits the DB/session.** A
  self-contained `static/offline.html` (inline CSS, no scripts, `prefers-color-scheme` palette) avoids
  build-time DB access and never caches one user's nav/badges into another session.
- **Behind Cloudflare, adapter-node static files carry no Cache-Control**, so the edge caches
  `/service-worker.js` (~2h) and browsers get `max-age=14400`. Browsers re-check SW scripts anyway;
  the edge copy is what delays updates. Purge `/service-worker.js` + manifest in the deploy script
  (token needs Zone > Cache Purge; make the step best-effort) or add a Cache Rule bypass.
- Verify installability with CDP: `Page.getInstallabilityErrors` (expect `[]`) and
  `Page.getAppManifest().errors`; test offline by STOPPING the server and navigating (DevTools
  offline emulation doesn't reliably apply to the worker's own fetches).
- Check `ss -ltnp | grep <port>` BEFORE starting a dev server for testing — another long-lived local service may already own the port and return misleading errors (401s, HTML from a different app) that look like your app is broken.
- `pkill -f <pattern>` kills the invoking shell itself when the pattern matches the shell's own command line — target a narrow pattern (specific user-data-dir or port) or use the PID.
- Test suites that run with auth disabled will pass against a server that actually requires a token for every route — verify against the server the user actually runs, with the same config.
- Chrome's only installability error in headless/incognito test contexts is `in-incognito`, which is benign for real users; don't chase it.
