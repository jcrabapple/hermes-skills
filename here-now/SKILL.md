---
name: here-now
description: >
  Publish files and folders to the web instantly. Static hosting for HTML sites,
  images, PDFs, and any file type. Use when asked to "publish this", "host this",
  "deploy this", "share this on the web", "make a website", "put this online",
  "upload to the web", "create a webpage", "share a link", "serve this site",
  or "generate a URL". Outputs a live, shareable URL at {slug}.here.now.
---

# here.now

**Skill version: 1.9.0**

Create a live URL from any file or folder. Static hosting only.

To install or update (recommended): `npx skills add heredotnow/skill --skill here-now -g`

For repo-pinned/project-local installs, run the same command without `-g`.

## Requirements

- Required binaries: `curl`, `file`, `jq`
- Optional environment variable: `$HERENOW_API_KEY`
- Optional credentials file: `~/.herenow/credentials`

## Create a site

```bash
./scripts/publish.sh {file-or-dir}
```

Outputs the live URL (e.g. `https://bright-canvas-a7k2.here.now/`).

Under the hood this is a three-step flow: create/update -> upload files -> finalize. A site is not live until finalize succeeds.

Without an API key this creates an **anonymous site** that expires in 24 hours.
With a saved API key, the site is permanent.

**File structure:** For HTML sites, place `index.html` at the root of the directory you publish, not inside a subdirectory. The directory's contents become the site root. For example, publish `my-site/` where `my-site/index.html` exists — don't publish a parent folder that contains `my-site/`.

You can also publish raw files without any HTML. Single files get a rich auto-viewer (images, PDF, video, audio). Multiple files get an auto-generated directory listing with folder navigation and an image gallery.

## Verifying a deploy

After publishing, verify the site boots in a real browser (module scripts and MIME are the
classic failure), but do it on a FRESH navigation: a browser-harness tab recycled mid-navigation
makes a working site appear unbooted (`window.__app` absent, zero errors). Before declaring a
fresh deploy broken, re-check on a cache-busting URL (`?v=2`) and confirm with
`performance.getEntriesByType('resource')` (all assets status 200) plus a dynamic `import('./module.js')` probe from the page context — imports succeeding means the app runs and
the earlier read was a stale tab, not the site. here.now itself serves JS byte-identical with
correct MIME; it only injects OG meta tags into the HTML head, so a diff between served and
local HTML is expected and harmless. Cross-origin assets (Google Fonts, favicons) report
`responseStatus: 0` in `performance.getEntriesByType('resource')` — that means no
Timing-Allow-Origin header, not a failed request; confirm them via `document.fonts.status`
and the loaded faces in `document.fonts` instead.

## Single-page content sites (study guides, one-pagers)

For a self-contained content page (a study guide, explainer, or one-pager converted from a chat answer):

1. Write `index.html` into its own scratch subdir (the subdir becomes the site root).
2. Lint locally before publishing — parse with Python's `html.parser.HTMLParser` and assert the things the page promises: every in-page anchor has a matching `id`, counts of repeated components (e.g. quiz `details` cards) match the content, `<title>` is present. This catches broken section links and truncation that a visual check misses.
3. Publish with `publish.sh {dir} --client hermes`.
4. Verify in the browser on a cache-busting URL (`?v=2`): structural counts (sections, cards, links) AND exercise any interactive JS (click toggle buttons, confirm all `<details>` open/close and the button label flips). A page can load fine with dead buttons.
5. Report only the `siteUrl` plus one line on permanence (from `publish_result.auth_mode`).

### Playlist / tracklist pages (mixtapes, shareable lists)

When the page presents a tracklist or artist list, follow the content-page steps above plus:

1. **Keep the curated JSON on disk** (title, artist, cover URL, track link, duration per track) so
   the page build is a pure render pass and later edits don't require re-querying the API.
2. **Cover art via the Deezer CDN size swap** — cover URLs look like
   `.../images/.../1000x1000-000000-80-0-0.jpg`; string-replace the leading size token
   (`1000x1000-` → `350x350-` for band art, `500x500-` for the OG image) to get any dimension
   from the same URL. Use one real cover as the `og:image` so link unfurls carry artwork.
3. **Hero mosaic**: a 24-tile grid of covers (`aspect-ratio: 1/1`, grid columns 6→4 on mobile)
   reads as artwork without generating any images. `loading="lazy"` on everything below the fold;
   never on the first row.
4. **For non-streamer audiences**, add a line explaining each track link opens as a free
   30-second browser preview with no account, and point band names at Bandcamp search.

**Slug pitfall — one slug function, used everywhere:** compute section ids with a single
`slug()` helper and use it for BOTH the table of contents and the `<section id>`s in the same
generation pass. Never inject ids into already-rendered HTML with a regex postpass: it duplicates
the first id and mangles characters like `@` and `&`, breaking TOC anchors in ways a visual
check misses. Lint must assert: anchor hrefs ⊆ section ids AND ids unique AND repeat-component
counts (sections, list items) match the source data.

## Update an existing site

```bash
./scripts/publish.sh {file-or-dir} --slug {slug}
```

The script auto-loads the `claimToken` from `.herenow/state.json` when updating anonymous sites. Pass `--claim-token {token}` to override.

Authenticated updates require a saved API key.

## Client attribution

For this user's publishes, always pass `--client hermes` — the reliability tracking wants the agent name, not the fallback value. Generic example:

Pass `--client` so here.now can track reliability by agent:

```bash
./scripts/publish.sh {file-or-dir} --client cursor
```

This sends `X-HereNow-Client: cursor/publish-sh` on publish API calls.
If omitted, the script sends a fallback value.

## API key storage

The publish script reads the API key from these sources (first match wins):

1. `--api-key {key}` flag (CI/scripting only — avoid in interactive use)
2. `$HERENOW_API_KEY` environment variable
3. `~/.herenow/credentials` file (recommended for agents)

To store a key, write it to the credentials file:

```bash
mkdir -p ~/.herenow && echo "{API_KEY}" > ~/.herenow/credentials && chmod 600 ~/.herenow/credentials
```

**IMPORTANT**: After receiving an API key, save it immediately — run the command above yourself. Do not ask the user to run it manually. Avoid passing the key via CLI flags (e.g. `--api-key`) in interactive sessions; the credentials file is the preferred storage method.

Never commit credentials or local state files (`~/.herenow/credentials`, `.herenow/state.json`) to source control.

## State file

After every site create/update, the script writes to `.herenow/state.json` in the working directory:

```json
{
  "publishes": {
    "bright-canvas-a7k2": {
      "siteUrl": "https://bright-canvas-a7k2.here.now/",
      "claimToken": "abc123",
      "claimUrl": "https://here.now/claim?slug=bright-canvas-a7k2&token=abc123",
      "expiresAt": "2026-02-18T01:00:00.000Z"
    }
  }
}
```

Before creating or updating sites, you may check this file to find prior slugs.
Treat `.herenow/state.json` as internal cache only.
Never present this local file path as a URL, and never use it as source of truth for auth mode, expiry, or claim URL.

## What to tell the user

- Always share the `siteUrl` from the current script run.
- Read and follow `publish_result.*` lines from script stderr to determine auth mode.
- When `publish_result.auth_mode=authenticated`: tell the user the site is **permanent** and saved to their account. No claim URL is needed.
- When `publish_result.auth_mode=anonymous`: tell the user the site **expires in 24 hours**. Share the claim URL (if `publish_result.claim_url` is non-empty and starts with `https://`) so they can keep it permanently. Warn that claim tokens are only returned once and cannot be recovered.
- Never tell the user to inspect `.herenow/state.json` for claim URLs or auth status.

## Limits

|                | Anonymous          | Authenticated                |
| -------------- | ------------------ | ---------------------------- |
| Max file size  | 250 MB             | 5 GB                         |
| Expiry         | 24 hours           | Permanent (or custom TTL)    |
| Rate limit     | 5 / hour / IP      | 60 / hour free, 200 / hour hobby |
| Account needed | No                 | Yes (get key at here.now)    |

## Getting an API key

To upgrade from anonymous (24h) to permanent sites:

1. Ask the user for their email address.
2. Request a one-time sign-in code:

```bash
curl -sS https://here.now/api/auth/agent/request-code \
  -H "content-type: application/json" \
  -d '{"email": "user@example.com"}'
```

3. Tell the user: "Check your inbox for a sign-in code from here.now and paste it here."
4. Verify the code and get the API key:

```bash
curl -sS https://here.now/api/auth/agent/verify-code \
  -H "content-type: application/json" \
  -d '{"email":"user@example.com","code":"ABCD-2345"}'
```

5. Save the returned `apiKey` yourself (do not ask the user to do this):

```bash
mkdir -p ~/.herenow && echo "{API_KEY}" > ~/.herenow/credentials && chmod 600 ~/.herenow/credentials
```

## Script options

| Flag                   | Description                                  |
| ---------------------- | -------------------------------------------- |
| `--slug {slug}`        | Update an existing site instead of creating |
| `--claim-token {token}`| Override claim token for anonymous updates    |
| `--title {text}`       | Viewer title (non-HTML sites)             |
| `--description {text}` | Viewer description                            |
| `--ttl {seconds}`      | Set expiry (authenticated only)               |
| `--client {name}`      | Agent name for attribution (e.g. `cursor`)    |
| `--base-url {url}`     | API base URL (default: `https://here.now`)    |
| `--allow-nonherenow-base-url` | Allow sending auth to non-default `--base-url` |
| `--api-key {key}`      | API key override (prefer credentials file)    |

## Duplicate a site

```bash
curl -sS -X POST https://here.now/api/v1/publish/{slug}/duplicate \
  -H "Authorization: Bearer {API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{}'
```

Creates a full copy of the site under a new slug. All files are copied server-side — no upload needed. The new site is immediately live. Requires authentication and ownership of the source site.

Optionally override viewer metadata (shallow-merged with the source):

```bash
curl -sS -X POST https://here.now/api/v1/publish/{slug}/duplicate \
  -H "Authorization: Bearer {API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"viewer": {"title": "My Copy"}}'
```

## Automated page maintenance (cron pattern)

For pages that display live system state (skill counts, cron jobs, service status), set up a cron job with a pre-run script that detects drift and republishes.

**Architecture:**
1. Pre-run script fetches the live page, extracts displayed metrics, compares to actual system state
2. Script outputs JSON: `{"needs_update": bool, "discrepancies": [...]}`
3. Cron agent reads the diff — if `needs_update` is false, reports "up to date" and stops
4. If stale, agent regenerates the HTML and republishes with `--slug {slug}`

**Pre-run script checklist:**
- Use `urllib.request` to fetch the page HTML (not web_extract — script runs before agent tools load)
- Parse metrics from HTML with regex (hero stats, table rows, category counts)
- Get live data via `hermes skills list` (card format output) and `hermes cron list` (card format, not table — parse `    Name: ...` lines)
- For comparing display names vs registry names (e.g. "Weekly Job Digest" vs "Weekly Remote Senior Tech Support Jobs Digest"), use fuzzy matching: normalize + `SequenceMatcher` ratio > 0.55 + word-level overlap >= 60%
- Output JSON to stdout — the cron agent receives it as context

**Cron job setup:**
```
cronjob(action="create", schedule="0 10 * * 6", script="page_check.py",
  prompt="Check page accuracy. Script output has needs_update + discrepancies.
  If false, report up to date. If true, regenerate HTML and republish with --slug.")
```

**Pitfalls:**
- `hermes skills list` doesn't support `--json` — parse the table output or the summary line ("N hub-installed, N builtin, N local")
- `hermes cron list` outputs card format (`Name: ...`), not a table
- Don't count skills via filesystem walk — it picks up backups and unregistered skills. Use the CLI.
- The publish script needs `~/.herenow/credentials` to exist in the cron environment

## Friendly domains: handles are frozen, workspaces are the path

Random slugs are assigned at creation; there is NO way to choose a custom slug (`--slug` only updates an existing site). For a friendly `{name}.here.now` URL:

- **Handles** (`POST /api/v1/handle`) are **frozen** — returns `410 handle_claims_frozen`. Don't try them.
- **Workspaces** (`POST /api/v1/accounts` with `{"displayName": ..., "subdomain": "rss-toolbox"}`) claim `{subdomain}.here.now`. Requires a paid plan (Hobby+). Check availability first: `GET /api/v1/accounts/subdomain-availability?subdomain=...`.
- After creation, `provisioningStatus` is `degraded` (wildcard SSL `pending_validation`). Retry `POST /api/v1/accounts/{accountId}/provisioning` each poll (GET alone never flips it); it goes `active` in ~30-60s. **Workspace publish writes return `409 workspace_not_ready` until it's active.** `POST /api/v1/accounts` nests the account under an `"account"` key in the response — top-level `accountId` is absent, so naive parsing fails AFTER the workspace was created (find-by-subdomain before ever creating, or you orphan workspaces).
- `GET /api/v1/accounts` response shape: `{"accounts": [{accountId, subdomain, plan, role, provisioningStatus, ...}], "currentAccountId"}` — the id field is **`accountId`**, not `id`. Workspace accounts have `type: "org"`; the personal account has `subdomain: null`.
- `GET /api/v1/publishes` list entries do NOT include a `manifest` — call `GET /api/v1/publish/{slug}` per site to see files. To find which site is "the one" in a workspace, check each slug's detail for an `index.html` entry.
- The here.now API intermittently hangs (read timeout, 0 bytes) on publish routes for minutes at a time, then recovers — retry with backoff (30-60s pauses) instead of concluding the API is down. Public site routes stay fast throughout; a fast 401/200 on other routes means the API is up and the specific route is having a moment. Transient `socket.gaierror: Name or service not known` can also hit mid-flow (observed on finalize right after R2 uploads) while `getaddrinfo` in the same process resolves fine — retry, or shell out to curl, which worked every time. Persist the slug to local state IMMEDIATELY after create so a later crash doesn't orphan-create a duplicate site (recover orphans via `GET /api/v1/publishes` with the workspace header).
- Publish into the workspace by adding header `X-HereNow-Account: {accountId}` to every API call (create/upload/finalize/access/metadata). `publish.sh` does NOT support this header — use the direct API flow (create → PUT presigned → finalize) from `references/REFERENCE.md`.
- New workspace sites default to access mode `account_members` — the label URL returns `401 access_restricted` publicly. Open it with `PATCH /api/v1/publish/{slug}/access {"mode": "anyone_with_link"}` (with the workspace header).
- The published site gets a label URL like `{label}.{subdomain}.here.now` (e.g. `rss-universe.rss-toolbox.here.now`), renamable via `PATCH /api/v1/accounts/:accountId/site-labels/:label` (old label 307-redirects). The bare `{subdomain}.here.now` root is the workspace dashboard — it cannot serve a site.
- Labels auto-assign from the viewer `title` (so `"title": "The RSS Universe"` → label `rss-universe`) — also on direct-API creates into a workspace. `GET /api/v1/accounts/:id/site-labels` lists them (each has `labelId`, `hostname`, `slug`); rename with `PATCH /api/v1/accounts/:id/site-labels/:currentLabel` body `{"label": "newlabel"}`; a site can hold only ONE active label, so POST /api/v1/accounts/:id/site-labels returns `conflict` if one exists — PATCH instead. Old label 307-redirects. The bare `{subdomain}.here.now` root is the workspace dashboard — it cannot serve a site.

## Beyond the script

For delete, metadata patch (including password protection and payment gating), duplicate, claim, list, and other operations, see [references/REFERENCE.md](references/REFERENCE.md).

## Proxy routes (server-side API calls)

Sites can proxy requests to external services by shipping a `.herenow/proxy.json` manifest. The browser calls a same-origin relative path; here.now forwards it server-side, injecting headers from account variables.

**Manifest format:**

```json
{
  "proxies": {
    "/api/chat": {
      "upstream": "https://openrouter.ai/api/v1/chat/completions",
      "method": "POST",
      "headers": { "Authorization": "Bearer ${OPENROUTER_API_KEY}" }
    },
    "/cache/*": {
      "upstream": "https://rss-cache.example.com",
      "headers": { "X-Cache-Token": "${RSS_CACHE_TOKEN}" }
    }
  }
}
```

- Keys are site-local paths. Exact paths match that path only; prefix patterns (`/path/*`) append the remainder to the upstream URL. Query params are forwarded automatically.
- `method` (optional) restricts the HTTP method. `headers` (optional) are added upstream; `${VAR_NAME}` refs resolve from account variables at request time.
- **Browser headers are stripped** — only Content-Type/Accept/Accept-Encoding/Accept-Language/Range forward. To make upstreams accept requests, inject User-Agent/auth in the manifest itself (e.g. Reddit 403s without a browser UA).
- Same-origin only: cross-origin requests to proxy routes are rejected. Authenticated sites only (anonymous → 403). Default rate limit 100 req/hour/IP per route; override with `"rateLimit"`.
- The manifest file is never served to visitors, but it IS in the site manifest. **On `PUT /api/v1/publish/:slug` updates the file list replaces the old one — always include `.herenow/proxy.json` in the deploy or the routes disappear.**

**Account variables API:**

```
GET    /api/v1/me/variables
PUT    /api/v1/me/variables/{name}   body: {"value": "..."}
DELETE /api/v1/me/variables/{name}
```

## Customization Tips

* Add a "Copy" button to code blocks on your HTML pages: [references/add-copy-button-to-code-blocks.md](references/add-copy-button-to-code-blocks.md)
* For standing personal sites (source repo + permanent slug + custom domain), follow the edit cycle and the user's copy-voice rules: [references/personal-site-edit-workflow.md](references/personal-site-edit-workflow.md)
## Payment gating

Sites can require stablecoin payment on the Tempo network before granting access. Payments go directly from the visitor's wallet to the publisher's wallet.

To receive payments you need a Tempo wallet address. Get one at [wallet.tempo.xyz](https://wallet.tempo.xyz/) or by running `npx mppx account create`.

**CLI commands:**

```bash
# Set your Tempo wallet address (once)
herenow wallet set 0xYOUR_ADDRESS --api-key $HERENOW_API_KEY

# Require payment on a site (or change an existing price)
herenow price set <slug> 0.50 --api-key $HERENOW_API_KEY

# Use a different wallet for a specific site
herenow price set <slug> 1.00 --wallet 0xOTHER_ADDRESS --api-key $HERENOW_API_KEY

# Remove payment requirement
herenow price remove <slug> --api-key $HERENOW_API_KEY

# Check your wallet address
herenow wallet --api-key $HERENOW_API_KEY
```

Payment gating and password protection are mutually exclusive. You can also manage payments from the dashboard (Wallet tab for address, site menu for pricing).

## Accessing a paid site

If you fetch a here.now URL and get a `402 Payment Required` response, the site requires payment.

**If you have Tempo wallet + mppx installed:** payment is handled automatically. No action needed.

**If you have the Tempo CLI:** run `tempo request <url>` to pay and retrieve the content.

**If you don't have Tempo:** use the payment session flow. The 402 response body includes `paymentSession` URLs:

```json
{
  "price": { "amount": "0.10", "currency": "USD" },
  "paymentSession": {
    "createUrl": "https://here.now/api/pay/<slug>/session",
    "pollUrl": "https://here.now/api/pay/<slug>/poll",
    "grantUrl": "https://here.now/api/pay/<slug>/grant"
  },
  "walletUrl": "https://wallet.tempo.xyz/"
}
```

Steps:

1. `POST <createUrl>` to get a unique deposit address and session ID
2. Show the user the amount, deposit address, and wallet link (`https://wallet.tempo.xyz/`)
3. Poll `POST <pollUrl>` with `{"sessionId": "<id>"}` every 3 seconds
4. When the response has `"found": true`, call `POST <grantUrl>` with `{"sessionId": "<id>", "txHash": "<hash>"}`
5. The response contains a `token`. Fetch the original URL with `?__hn_grant=<token>` to get the content.

Example message to the user:

> This site requires payment of $0.10 (USD) on the Tempo network.
> Send $0.10 to: 0xBd46...DbB6
> If you need a Tempo wallet: https://wallet.tempo.xyz/

The agent should poll silently and present the content once payment is detected.

## Handle

Handles are user-owned subdomain namespaces on `here.now` (for example, `yourname.here.now`) that route paths to your sites. Claiming a handle requires a paid plan (Hobby or above).

- Handle endpoints: `/api/v1/handle`
- Handle format: lowercase letters/numbers/hyphens, 2-30 chars, no leading/trailing hyphens

## Custom domains

Bring your own domain (e.g. `example.com`) and serve sites from it. Custom domains: 1 on Free, up to 5 on Hobby.

- Domain endpoints: `/api/v1/domains` and `/api/v1/domains/:domain`

### Add a custom domain

```bash
curl -sS https://here.now/api/v1/domains \
  -H "Authorization: Bearer {API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"domain": "example.com"}'
```

The response includes `is_apex`, DNS instructions, and (for apex domains) an `ownership_verification` object with TXT record details.

**DNS setup by domain type:**

- **Subdomains** (e.g. `docs.example.com`): Add a **CNAME** record pointing to `fallback.here.now`.
- **Apex domains** (e.g. `example.com`):
  1. Add an **ALIAS** record pointing to `fallback.here.now`. (Your DNS provider may call this ANAME or CNAME flattening.)
  2. Add a **TXT** record using the `name` and `value` from the `ownership_verification` field in the response.

SSL is provisioned automatically once DNS is verified.

### Connect a domain to a site (the step people forget)

Registering the domain and getting DNS right is NOT enough — a custom domain with no link serves a bare placeholder (white page with the domain name on it). The full sequence:

1. `POST /api/v1/domains` with the domain; add the DNS records it returns (CNAME → `fallback.here.now` for subdomains; ALIAS/ANAME + TXT ownership record for apexes).
2. Poll `GET /api/v1/domains/:domain` until `status` is `active` (DNS verified + SSL issued).
3. **Mount the site**: `POST /api/v1/links` with `{"location": "", "slug": "<site-slug>", "domain": "<domain>"}`. Empty location = homepage. Without this link the domain shows the placeholder forever.
4. Verify `GET /api/v1/links` includes the new link, then check the live domain in a browser.

Edge propagation after the link POST can exceed the documented 60s — a fresh page load may still serve the placeholder (or 403) for several minutes. Poll with curl every ~10s instead of concluding the mount failed, and confirm content by checking for a string unique to the real page in the served HTML.

### Check domain status

```bash
curl -sS https://here.now/api/v1/domains/example.com \
  -H "Authorization: Bearer {API_KEY}"
```

Status is `pending` until DNS is verified and SSL is active, then becomes `active`. For apex domains, the response includes `ownership_verification` with the TXT record details and may include `verification_errors` if there are issues.

### List custom domains

```bash
curl -sS https://here.now/api/v1/domains \
  -H "Authorization: Bearer {API_KEY}"
```

### Remove a custom domain

```bash
curl -sS -X DELETE https://here.now/api/v1/domains/example.com \
  -H "Authorization: Bearer {API_KEY}"
```

Removes the domain and all links under it.

## Links

Links connect a site to a location on your handle or a custom domain. The same endpoints work for both — omit the `domain` parameter to target your handle, or include it to target a custom domain.

- Link endpoints: `/api/v1/links` and `/api/v1/links/:location`
- Root location sentinel for path params: `__root__`
- Changes propagate globally in up to 60 seconds (Cloudflare KV)

Link to your handle:

```bash
curl -sS https://here.now/api/v1/links \
  -H "Authorization: Bearer {API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"location": "docs", "slug": "bright-canvas-a7k2"}'
```

Link to a custom domain:

```bash
curl -sS https://here.now/api/v1/links \
  -H "Authorization: Bearer {API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"location": "", "slug": "bright-canvas-a7k2", "domain": "example.com"}'
```

An empty `location` makes it the homepage (e.g. `https://example.com/`). Use `"location": "docs"` for `https://example.com/docs/`.

Full docs: https://here.now/docs
