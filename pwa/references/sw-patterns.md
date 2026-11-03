# Service worker patterns

## Cache strategies by resource type

| Resource | Strategy | Notes |
|---|---|---|
| App shell (HTML pages, CSS, JS, icons, manifest, offline page) | Precache at install | List every URL explicitly; one 404 blocks install |
| Page navigations | Network-first, cache fallback, then `/offline` | Cached copy keeps visited pages working offline |
| GET API data | Network-first, cache fallback, network timeout → cache | Stale data beats blank screen offline |
| Immutable images (cover art, avatars) | Cache-first | Cap entries (e.g. 400) with LRU eviction |
| Mutations (POST/PUT/DELETE), login, CSRF | Bypass worker entirely | Never answer a write from cache |
| Cross-origin fonts (Google Fonts) | Cache-first, stale-while-revalidate | Cache the opaque responses |

## Versioning without manual bumps

Derive the cache name from a content hash of the static assets + templates at build/start time, and inject it into the worker (`__VERSION__` placeholder replaced by the server when serving `/sw.js`). Every deploy that changes assets rotates the cache automatically; the activate handler deletes caches whose name doesn't match the current version.

Mechanism: compute e.g. `sha256` over sorted file hashes of `static/` and `templates/`, take 8 hex chars. Keep `?v=N` query-string busting consistent with what the templates emit — cache keys include the query string.

## Precache integrity test

Unit test that fetches each URL in the worker's precache list against a live test client and asserts 200. The failure mode this catches: a template reference changes (e.g. `style.css?v=2` → `?v=3`) and the precached query string no longer matches what pages actually request, so the worker serves from an incomplete cache.
