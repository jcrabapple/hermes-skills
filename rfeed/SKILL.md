---
name: rfeed
description: Use when editing r/Feed, Jason's subreddit RSS reader.
version: 1.0.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [rfeed, reddit, rss, here-now, self-hosted]
    related_skills: [here-now, expose-local-service, podman-helper]
---

# r/Feed — Subreddit RSS Reader

## When to Use

- Editing, deploying, or troubleshooting r/Feed at jovial-cosmos-amj3.here.now
- Managing the rss-cacher / caddy gate / cloudflared tunnel stack behind it
- Registering new subreddit feeds in the cache

## Quick reference

- **Live:** `https://jovial-cosmos-amj3.here.now/` (authenticated here.now site, owned by ~/.herenow/credentials account)
- **Public repo:** `https://github.com/jcrabapple/rfeed` (MIT, branch `main` — safe to share; secrets are gitignored, keep it that way)
- **Project dir:** `~/projects/rfeed/` (git repo)
- **Files:** `index.html`, `style.css`, `app.js`, `.herenow/proxy.json`, `deploy.py`, `setup-cacher.py`
- **Stack:** no build, no deps. Client-side JS + localStorage state (`rf.*` keys). Reddit Atom feeds only.

## Feed architecture (cache-first)

```
app.js fetchFeed → 1. /cache/rss/{subLower}-{sort}  → here.now proxy → rss-cache.snakepit.us (caddy header gate) → rss-cacher container
                   2. /rss/{sub}/{sort}/.rss        → here.now proxy → www.reddit.com        (fallback)
                   3. /old-rss/...                  → here.now proxy → old.reddit.com         (last resort)
```

- Sort keys: hot, new, rising, top, top-week, top-month, top-year, controversial. `t=day|week|month|year` for top variants, `limit=100` everywhere.
- `.herenow/proxy.json` defines all three routes. `/cache/*` injects `X-Cache-Token: ${RSS_CACHE_TOKEN}` (here.now account variable, also in Infisical `af3b8a09` env dev, and `~/rss-cache/cache-token.env`).
- **Real upstream config lives in `.herenow/proxy.local.json`** (gitignored). The tracked proxy.json is a placeholder template for the public repo. `deploy.py` publishes the local override when present — never commit the real one.
- **Never redeploy without `.herenow/proxy.json`** — the file list replaces the manifest and the routes vanish.
- here.now proxy: same-origin requests only, query params forwarded, browser headers stripped — inject UA/auth headers in the manifest itself. Proxy config propagates ~10s.

## Home-side services (Aurora box)

| Service | systemd unit | Port | Notes |
|---|---|---|---|
| rss-cacher (podman) | `container-rss-cacher.service` | 127.0.0.1:8082 | ghcr.io/cksidharthan/rss-cacher, volume `rss-cacher-data`, FETCH_INTERVAL=60m, FETCH_JITTER=20m, FETCH_MAX_RETRIES=0, FETCH_USER_AGENT=`linux:rfeed-cache:v1.0 (personal RSS cache; by /u/jcrabapple)` (set 2026-10-11, see Reddit budget pitfall) |
| caddy gate | `rss-cache-caddy.service` | 127.0.0.1:8470 | config `~/rss-cache/Caddyfile`, token env `~/rss-cache/cache-token.env` (600) |
| tunnel | `cloudflared-rss-cache.service` | — | tunnel `rss-cache` (local-managed), hostname rss-cache.snakepit.us |

- Caddy allows ONLY `/healthz` and token-gated `/rss/*`; everything else 403 — the cacher's open-registration admin API is never public. Admin via `http://127.0.0.1:8082` (creds in `~/projects/rfeed/cacher.env`, username is an email, password min 8 chars).
- Add feeds: append sub to `SUBS` in `setup-cacher.py` and re-run (idempotent, registers all 8 sorts). Feed names must be lowercase `^[a-z0-9]([a-z0-9-]*[a-z0-9])?$` — `{subLower}-{sort}`.
- `GET /rss/{name}` serves last good copy byte-for-byte; 503 when never fetched yet (app then falls back to the proxy routes — by design).
- Restart the cacher container with systemctl only (`container-rss-cacher.service`); the volume preserves feeds + cache.

## Deploy

```bash
cd ~/projects/rfeed
python3 deploy.py                  # update prod (slug from gitignored .deploy.local.json)
python3 deploy.py --create         # scratch site for testing (has own proxy.json copy)
python3 deploy.py --slug <s> --delete
```

- **Live URL must NOT appear in the repo** (Jason's rule). The deploy slug lives in `.deploy.local.json` (`{"slug": "jovial-cosmos-amj3"}`), the real proxy upstream in `.herenow/proxy.local.json` — both gitignored. Keep README/index.html/deploy.py free of the live URL and snakepit.us hostnames; the live URL may only live in this skill.

- **Bump the `?v=N` query** on app.js/style.css in index.html for EVERY JS/CSS change — browsers cache aggressively. Forgetting this = "the fix didn't work" ghost-chasing.
- After prod deploy, verify: `curl -sI https://jovial-cosmos-amj3.here.now/` (200), `/cache/rss/programming-hot` (200 atom+xml), `/rss/programming/hot/.rss?limit=5` (200).

## Review history

- 2026-08-18 (evening): feature batch — article `↗ domain` badges (Reddit Atom embeds the article URL in the content `[link]` anchor; extract with DOMParser, skip reddit.com hosts), unread count in `document.title`, dark/light/system theme cycle (system follows `prefers-color-scheme` via matchMedia listener + inline pre-paint script), `x` toggles read on the focused card, search matches preview text too, `prefers-reduced-motion` honored. Fixed: "updated" timestamp always showed "just now" (was `relTime(new Date())`, now `lastRefreshAt`), auto-refresh firing immediately after a manual refresh (self-rescheduling `setTimeout` reset by `refreshAll`), linkless cards jumping to top on click. No `media:thumbnail` in Reddit Atom → thumbnails impossible without the JSON API.
- Kimi K3 (OpenRouter) full-repo review 2026-08-18: 23 findings, 2 HIGH (stored XSS via innerHTML re-parsing of feed titles/previews; secrets-in-webroot in the shipped Caddy example) + 1 HIGH port contract break (quadlet 8080 vs setup-cacher 8082 vs Caddy site :8080). All fixed and shipped in one commit. XSS rule going forward: never parse feed-derived strings with innerHTML — use textarea (RCDATA) for entity decoding and DOMParser text/html for preview extraction. app.js link hrefs must pass /^https?:\/\//i.
- Kimi on this box: long reviews can stall on non-streamed responses (curl timed out at 580s with partial bytes); use stream:true and parse SSE. Key via Infisical eval.

## Pitfalls

- **Keep the rss-cacher credit intact.** The README Credits section and the site footer ("cached by rss-cacher") credit cksidharthan/rss-cacher — don't remove them in edits.

- **Reddit budget for Aurora's IP is ~1 anonymous request/min, shared** by rss-cacher, the Dynacat dashboard sidecar (`dynacat-feeds`, 2/hr) and the reddit-reading skill. The old 15m interval with 3 retries put 32 feeds at ~8 attempts/min, 88% 429s (2026-10-11), and starved everything else. Current: 32 feeds/hour, one attempt each. Adding subs adds 8 req/hr each; past ~6 subs, raise FETCH_INTERVAL, don't re-add retries. `FETCH_MAX_RETRIES=0` = exactly one attempt (scheduler loop is `attempt <= max`).
- **The cache is the ONLY working path.** Both fallbacks (`/rss/...` via here.now proxy, `/old-rss/...`) return 403 from Reddit (here.now's IPs are blocked too), so any sort that isn't registered in rss-cacher is broken in the app. Never trim sorts to save budget; lengthen the interval instead.
- **Deleting a feed wipes its cached copy.** Re-registering via setup-cacher.py starts empty (503 -> app fallback -> 403) until the scheduler's first successful fetch, which can take a couple of hours at hourly cadence when collisions 429. There's no update/deactivate endpoint, only DELETE.
- Reddit 429s bursts. The home IP gets ~10-min penalties after burst fetches (including registration bursts with validate:true). Register feeds with `validate:false`; let the scheduler fill them.
- rss-cacher API quirks: `/register` + `/login` username must be an EMAIL; `GET /feeds` returns `{"feeds": [...]}` not an array; `POST /feeds` with validate:true returns 400 when the upstream fetch fails (429 etc.).
- Old cache entries in browsers persist through deploys — preview/parse fixes only appear after CACHE_TTL (8 min) or cache clear.
- `importFromHash` (#rf=) runs on load AND hashchange; a same-page fragment nav doesn't reload the script.
- App cards link to the Reddit comments permalink (Atom `link rel=alternate`); link posts also get an `↗ domain` badge in the meta row that opens the article directly (extracted from the content `[link]` anchor, non-reddit.com hosts only).
