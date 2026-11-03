---
name: chrome-extensions
description: Build Chrome/Chromium Manifest V3 extensions — omnibox, content scripts, service workers, host_permissions patterns, and proxy patterns for integrating API-only services (AI search, custom backends) as browser default search engines.
category: web
---

# Chrome Extension Development

Building Chrome (Manifest V3) extensions — omnibox integrations, service workers, content scripts, and working with API-only services.

## Architecture

```
manifest.json          — MV3 declarations, permissions, host_permissions
background.js          — Service worker (persistent event handler, NOT a page)
options.html/js        — Extension settings page (chrome.runtime.sendMessage)
content-script.js      — Injected into pages (if needed, match_content_scripts)
popup.html/js          — Extension popup on icon click
results.html/js        — Full-page results views
```

## Key Patterns

### 1. Omnibox Keyword (no proxy needed)

Chrome does NOT let extensions override the default search engine. The only extension-native path is `chrome.omnibox` with a keyword:

```json
// manifest.json
{
  "omnibox": { "keyword": "ai" },
  "permissions": ["omnibox", "storage", "tabs"],
  "host_permissions": ["https://api.provider.com/*"]
}
```

```js
// background.js
chrome.omnibox.onInputStarted.addListener(() => {
  chrome.omnibox.setDefaultSuggestion({ description: "Search with AI: <match>%s" });
});

chrome.omnibox.onInputChanged.addListener((text, suggest) => {
  suggest([{ content: text, description: `Search "${text}" → ⏎ open` }]);
});

chrome.omnibox.onInputEntered.addListener((text, disposition) => {
  const url = chrome.runtime.getURL(`results.html?q=${encodeURIComponent(text)}`);
  disposition === "currentTab" ? chrome.tabs.update({ url }) : chrome.tabs.create({ url });
});
```

### 2. Direct API Calls from Service Worker

Service workers can `fetch()` to any domain in `host_permissions` — no proxy, no CORS issues:

```js
// background.js
const resp = await fetch("https://api.provider.com/search", {
  method: "POST",
  headers: { "Content-Type": "application/json", "Authorization": `Bearer ${key}` },
  body: JSON.stringify({ query: q }),
  signal: AbortSignal.timeout(15000),
});
```

API keys and credentials MUST go in `chrome.storage.local` (not `sync`, which uploads unencrypted secrets to Google's sync servers across devices). `chrome.storage.sync` is only for non-sensitive user preferences (e.g. server URL, theme).

### 3. Extension → Background Message Pattern

Content pages (results.html, options.html, popup.html) can't hold API keys. They message the service worker:

```js
// In results.html:
const result = await chrome.runtime.sendMessage({ action: "search", query });

// In background.js:
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === "search") { doSearch(msg.query).then(sendResponse); return true; }
  if (msg.action === "get-config") { loadConfig().then(sendResponse); return true; }
});
// return true = keep channel open for async sendResponse
```

### 4. Config Storage

```js
// Save sensitive credentials to local storage (never sync)
chrome.storage.local.set({ credentials: { username: "user", password: "pwd" } });

// Save non-sensitive preferences to sync storage (syncs across devices)
chrome.storage.sync.set({ serverUrl: "https://example.com" });

// Load
chrome.storage.local.get(["credentials"], (local) => { ... });
chrome.storage.sync.get(["serverUrl"], (sync) => { ... });
```

## Pitfalls

- **No default search override**: Chrome deliberately blocks extensions from replacing the default search engine URL. Omnibox keyword (`ai` + Tab) is the only way without a proxy.
- **Always `return true`** in `onMessage` when `sendResponse` is called async — otherwise the channel closes before the response.
- **`host_permissions` must cover the exact API URL** — wildcards like `https://api.provider.com/*` are needed, not `http://localhost`.
- **Service worker is not a browser page**: no `window`, no `document`, no DOM APIs. Use `fetch()`, `chrome.*` APIs only.
- **`chrome.storage.sync` has a 100KB quota per item** — don't store large payloads there.
- **Extension reload kills service worker state**: don't keep in-memory config. Always read from storage.
- **Cross-browser single-manifest MV3 works**: declaring BOTH `background.service_worker` and `background.scripts` at the same time loads fine in Chrome 156 (verified) while Firefox uses the event page. web-ext lint flags `service_worker` as an unsupported FIELD warning for Firefox (expected, harmless). Firefox MV3 additionally requires `browser_specific_settings.gecko.id`, and `gecko.data_collection_permissions: { required: ["none"] }` clears the AMO data-collection notice.
- **Browsers can't rely on site cookies from the service worker**: session cookies are SameSite=lax; cross-origin extension fetches never carry them. Either mint a per-account Bearer token on the site's settings page and store it in `chrome.storage.local`, or loosen the cookie (almost always wrong).
- **Simulated popup active-tab gotcha**: in a test harness a popup opened as a normal tab IS the active tab, so `tabs.query({active,currentWindow})` returns the popup itself. Do NOT "fix" this by filtering extension URLs and falling back to another tab: in real use that silently acts on a page the user isn't looking at (shipped once as a bug). Accept a `popup.html?tab=<id>` override that only harnesses use, and with no override use the active tab or refuse.
- **No silent early-return before auth handling**: a `if (!res.ok && silent) return null` placed above the 401 branch meant background polls never showed the revoked-token badge. Handle 401 first, then decide what's quiet.
- **Alarms aren't durable**: Firefox drops them across restarts and Chrome doesn't promise to keep them. Call `alarms.get` and recreate at top level of the background script on every start, not only in `onInstalled`.
- **A configurable server URL needs matching permissions**: with fixed `host_permissions` and an API that sends no CORS headers, any other URL just fails. Either fix the URL or use `optional_host_permissions` + `permissions.request`.
- **Firefox self-distribution ("unlisted") signing**: `web-ext sign --channel=unlisted` with AMO API keys returns a Mozilla-signed xpi in minutes that regular Firefox installs permanently, with no public listing. Pass keys as `WEB_EXT_API_KEY`/`WEB_EXT_API_SECRET` env, not argv. Self-hosted builds may carry `gecko.update_url` but `web-ext lint` rejects it unless run with `--self-hosted`. Serve the xpi as `application/x-xpinstall` or Firefox just downloads it (GitHub release assets are octet-stream). AMO never re-signs a version number, so get the manifest right first.
- **Firefox `data_collection_permissions`**: `none` is only correct if NOTHING leaves the browser; sending a page URL to your own server counts (`browsingActivity`). Declaring any data type needs `strict_min_version` 140 (built-in consent UI) or a custom consent flow.
- **Firefox temporary add-ons (about:debugging) lose `storage.local` on every restart**, so a temporary install is useless for anything holding a credential.
- **Firefox MV3 host permissions** weren't granted at install before ~Fx127; call `permissions.request({origins})` as the FIRST await in a user-gesture handler (a no-op where already granted). web-ext then warns ANDROID_INCOMPATIBLE_API, harmless if Android isn't a target.
- **Playwright extension recipe** (works, headful): `chromium.launchPersistentContext(profileDir, { headless: false, args: ['--disable-extensions-except=DIR', '--load-extension=DIR'] })`; the MV3 service worker arrives as `ctx.serviceWorkers()` / `waitForEvent('serviceworker')`; read the extension id from `new URL(sw.url()).host`; open the popup as `chrome-extension://<id>/popup.html`; badge text via `sw.evaluate(() => chrome.action.getBadgeText({}))`. Headless chrome-headless-shell does NOT run extension service workers, so use headless:false (throwing a --window-position off-screen hides the window).

## Default Search Engine Proxy Pattern

Chrome does NOT let extensions override the default search engine URL. The only way to make an API-only service (Tavily, Exa, Perplexity, custom LLM search) work as the browser's default search engine is a **local HTTP proxy** — a lightweight server that accepts `GET /search?q=query` from the browser and calls the real API server-side.

### Architecture

```
Chrome address bar → http://localhost:3100/search?q=user+query
    │
    ▼
┌─────────────────────┐
│  Local HTTP server   │  Python http.server (stdlib, no pip installs)
│  - GET /search?q=    │  - reads config for provider + API key
│  - calls real API    │  - returns HTML page with embedded results JSON
└─────────┬───────────┘
          │
    Real API (Tavily, Exa, etc.)
```

**Key decisions:**
1. Results page embeds JSON directly — the Python server calls the API during the request, renders HTML with results as inline `<script>const DATA = {...}`. No second fetch needed.
2. API keys stay in local config — never in the extension, never in the browser.
3. Python stdlib only — `http.server`, `urllib.request`, `json`. No Flask, no pip installs.
4. Extension is optional UI — `chrome.omnibox` keyword search (e.g., `ai <query>`) is a fallback, not the primary solution. Only a real URL template can set the default search engine.

### Chrome Setup

1. `chrome://settings/searchEngines` → Add
2. Search engine: `AI Search`, Shortcut: `ai`, URL: `http://localhost:3100/search?q=%s`
3. ⋮ menu → Make default

### Persistence

Create a systemd user service so the proxy survives reboots:
```ini
[Unit]
Description=AI Search Proxy
After=network.target
[Service]
Type=simple
ExecStart=/usr/bin/python3 /path/to/ai-search-proxy.py
Restart=on-failure
RestartSec=5
[Install]
WantedBy=default.target
```
Then: `systemctl --user daemon-reload && systemctl --user enable --now ai-search-proxy.service`

### Provider API Notes

| Provider | Endpoint | Auth Header | Response shape |
|----------|----------|-------------|----------------|
| Tavily   | POST `https://api.tavily.com/search` | `Authorization: Bearer {key}` | `{"results": [{"title","url","content","score"}]}` |
| Exa      | POST `https://api.exa.ai/search` | `x-api-key: {key}` | `{"results": [{"title","url","text","score"}]}` |
| Linkup   | POST `https://api.linkup.so/v1/search` | `Authorization: Bearer {key}` | `{"results": [{"name","url","content"}]}` |

### Proxy Pitfalls

- **Don't put API keys or credentials in `chrome.storage.sync`** — `chrome.storage.sync` syncs to Google's servers. Secrets and credentials belong in `chrome.storage.local` (or local config files for proxies). Non-sensitive options (like server URLs or UI preferences) can safely stay in `sync`.
- **`{{` escaping in Python f-strings in HTML** — CSS uses `{ }` which collides with f-string syntax. Use `.format()` for templates, or double the braces `{{ }}` for CSS.
- **Browser won't hit localhost if proxy isn't running** — the error page should be clear ("proxy not running, check config"). systemd with `Restart=on-failure` handles crashes.
- **CORS is irrelevant here** — the browser requests your own localhost server, so same-origin policy doesn't apply. The proxy makes server-to-server calls.
- **`urllib.request` is synchronous** — fine for this pattern since each browser search is a single request.

See `templates/ai-search-proxy.py` for a drop-in minimal proxy script.

## Google's Chrome Extensions Guidance Pack

The Chrome team maintains a companion guidance pack (Apache-2.0) with
hard-won MV3 pitfalls and a Chrome Web Store publishing workflow, separate
from the search-indexed Modern Web Guidance CLI guides. Fetch the main file:

```bash
curl -s https://raw.githubusercontent.com/GoogleChrome/modern-web-guidance/main/skills/chrome-extensions/SKILL.md -o /tmp/cext-skill.md
```

Its 23 reference files live under `references/extensions/` (service-worker,
message-passing, storage, omnibox, permissions, popup-ui, side-panel,
prompt-api, content-scripts, csp-sandbox, etc.) and `references/webstore/`
(review-checklist, store-listing, privacy-policy, chromewebstore-template):

```bash
curl -s https://raw.githubusercontent.com/GoogleChrome/modern-web-guidance/main/skills/chrome-extensions/references/extensions/service-worker.md
```

For extension-adjacent web platform behavior (popovers, dialogs, keyboard
handling in extension pages), the `modern-web-guidance` skill applies.

## Verification

1. `chrome://extensions` → Developer mode → Load unpacked
2. Click "Errors" to see manifest/service worker issues
3. Service worker logs go to the extension's "Inspect views" → "Service Worker" DevTools
4. Test omnibox: type keyword in address bar, press Tab, type query, Enter
5. For proxy pattern: start the proxy (`python3 ai-search-proxy.py`), set browser default search URL, verify queries return results
