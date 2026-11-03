# Per-visitor editions: client-side feed engine

Depth for the opt-in mode where a visitor configures their own feeds and the page rebuilds that
edition in their browser. Default (no saved feeds) is always the server-built page.

## Contract with the static build

The engine needs three anchors in the server-rendered template: `id="sections"` (the container it
replaces wholesale), `id="edition-label"` and `id="updated-label"` (so the custom edition can
relabel the masthead instead of claiming a cron build time it did not have). Render the settings
trigger in the dateline bar next to the theme button.

```js
var DEFAULTS = [
  { n: 'World & Canada', u: 'https://bbc-feeds.danq.dev/us_and_canada-no-sports.xml' },
  { n: 'Technology',     u: 'https://bbc-feeds.danq.dev/technology-no-sports.xml' }
];
var active = null;
try {
  var saved = JSON.parse(localStorage.getItem('gazette-feeds') || 'null');
  if (Array.isArray(saved) && saved.length && saved.every(function (f) { return f && f.u; })) active = saved;
} catch (e) {}
if (active) loadEdition();          // otherwise the baked-in static edition stands
```

`DEFAULTS` exists only so the settings panel can show the shipped feeds as read-only rows.
Removing every feed deletes the key and returns the visitor to the static page.

## Fetch: direct, then relay

```js
var RELAY = 'https://api.allorigins.win/raw?url=';
function tryFetchText(url) {
  return fetch(url, { redirect: 'follow' }).then(function (r) {
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.text();
  });
}
function fetchFeedText(url) {
  return tryFetchText(url).catch(function () { return tryFetchText(RELAY + encodeURIComponent(url)); });
}
```

Direct fetch succeeds only for feeds that send `Access-Control-Allow-Origin` (rare). The relay
carries the rest; it is a free public service, so a few hostile-to-bots sites still fail — hence
the per-feed error state. Do not silently swallow a failure: render the section header with an
`error` count badge and a one-line explanation, and tell the reader in the settings copy that
custom feeds route through a relay.

## Parse RSS and Atom in one pass

`doc.querySelectorAll('item, entry')` covers both. Per node:

- **link** — Atom uses `<link href rel="alternate">`, RSS uses `<link>` text. Prefer the first
  entry with `href || textContent` and `!rel || rel === 'alternate'`.
- **date** — first non-empty of `pubDate`, `published`, `updated`; format once, in UTC.
- **summary** — first non-empty of `description`, `summary`, `content`, run through a
  `div.textContent` strip and truncated (~600 chars).
- **image** — `media:thumbnail` / `media:content` `url`, else `enclosure[type^="image"]`. Optional:
  `onerror="this.parentElement.remove()"` on the `<figure>` keeps a dead hotlink from leaving a
  broken frame.
- Cap items per feed (~25) — a 200-item feed in a newspaper layout is unreadable.

Guard the whole parse with `doc.querySelector('parsererror')` and treat it as a feed error, or a
site returning an HTML error page renders as a silent empty section.

## Resolver hooks (one popup, two data sources)

The static reader keeps its `open(idx)` signature and gains two lines:

```js
var a = (typeof window.__gazetteResolve === 'function') ? window.__gazetteResolve(idx) : DATA[idx];
if (!a) return;
if (a.live && typeof window.__gazetteOpen === 'function') { window.__gazetteOpen(idx); return; }
```

The engine then owns `liveData = { idx: item }`, publishes `window.__gazetteResolve` and
`window.__gazetteOpen`. Live items carry `live: true`, `p: []` (paragraphs) and a `tried` flag so
full text is fetched once, lazily, on first open — never for all 30 cards up front. Escaping,
date formatting and card markup are duplicated in the engine; keep them byte-identical to the
static ones so both editions look the same.

Full text in the browser is the generic extractor: `main` → `article` → `body`, every `<p>` over
~40 chars, capped ~40. Weaker than class-anchored build-time extraction, so the popup must open
labelled `Loading full story…`, then settle on `Full story` or `Summary`, and show a note when the
source refused. Apply the scroll-restore rule from SKILL.md here too.

## Settings panel

Reuse the reader dialog's classes for the settings dialog so it inherits the theme.

- Rows: name, URL, and a `Remove` button (index in `data-i`, delegated listener on the list).
- Add: name + URL inputs; validate `/^https?:\/\//i` before accepting.
- `Save & rebuild edition` writes the array to `localStorage` and calls `location.reload()`; the
  engine picks it up on boot. `Reset to BBC defaults` removes the key and reloads.
- The save/reset round-trip is the whole state model — no server call, no account, no cookies.

## Verification (real browser, not the generator's own report)

1. Clear the key, reload, and confirm the static edition is intact (article count matches the
   generator's `full text: N/M` line).
2. `localStorage.setItem('gazette-feeds', JSON.stringify([...]))`, reload, wait for the fetches,
   then count `#sections > section` and `article` elements per section and read each section's
   badge — this is where a relay-blocked or empty feed shows up.
3. Click an `art-link`, wait, then read `#r-kicker`, `#r-body p` count and `#r-src href`: proves
   the resolver hook, the lazy full-text fetch and the popup are wired to live data.
4. Reset and confirm the default edition and label return.
5. Clear `localStorage` when done — the test config must not linger in the user's browser.

Include one feed known to have items (BBC section feeds, `https://hnrss.org/frontpage`) alongside
any feed the user named, so an empty result is attributable to the feed, not the engine.
