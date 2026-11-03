---
name: static-startpage-dashboard
description: Use when editing Jason's custom your-instance.example.
---

# Static Startpage Dashboard Maintenance (`your-instance.example`)

Use this skill when modifying, adding links to, or troubleshooting Jason's custom start page dashboard at `https://your-instance.example/`.

## Architecture & Quick Reference

- **Domain:** `https://your-instance.example/`
- **Project Directory:** `~/projects/startpage/`
- **Source File:** `~/projects/startpage/index.html` (single-file HTML/CSS/JS dashboard)
- **Dynamic Data JSON:** `~/projects/startpage/dynamic.json` (generated, do not edit)
- **Fetcher:** `~/projects/startpage/fetch_dynamic.py` (stdlib only) + `fetch-wrapper.sh` (secrets from Infisical)
- **Systemd User Service:** `startpage.service` (runs `python3 -m http.server 8499 --bind 127.0.0.1`)
- **Systemd User Timer:** `startpage-fetch.timer` → `startpage-fetch.service` (runs fetcher every 30 min via `fetch-wrapper.sh`)
- **Cloudflare Tunnel Service:** `cloudflared-startpage.service`
- **Themes:** Catppuccin Mocha (default), Catppuccin Latte, Tokyo Night, Rose Pine Dawn, Nord, Dracula, Gruvbox Dark, Everforest.

> **CRITICAL PITFALL:** `your-instance.example` is **NOT** Dynacat or Glance! Glance was replaced by this custom single-file `startpage` project. Do not look for `dynacat.yml` or `glance.yml` when editing `your-instance.example`.

---

## Layout: Two-Column (Dynamic Left / Bookmarks Right)

`main.layout` is a CSS grid: `340px` sticky sidebar + flexible bookmarks column.
- **Left (`aside.dynamic-col`):** three `panel` sections rendering client-side from `dynamic.json` — Karakeep recent bookmarks, Reddit posts, Last.fm top artists. JS in `loadDynamic()` fetches `/dynamic.json` (`cache: 'no-store'`) and re-fetches every 30 min.
- **Right (`div.bookmarks-col`):** all existing `<section>` cards, restyled smaller (`.bookmarks-col` overrides: minmax(190px) grid, tighter padding/type).
- **Responsive (phones):** `@media (max-width: 900px)` collapses to one column and moves the bookmarks column FIRST (widgets drop below). The track must be `minmax(0, 1fr)` — a plain `1fr` refuses to shrink below the sidebar's `white-space: nowrap` widget text and causes horizontal overflow (~736px) on phones. `@media (max-width: 600px)`: two-row header (clock/date + weather on row 1, edge-to-edge scrollable controls strip on row 2), bookmark grid `minmax(160px, 1fr)` (2-up at ≥~375px, 1-up below), date label shortens to "Wed, Sep 9" via matchMedia, modal form rules live in a second 600px block placed AFTER the base `.modal` rules (cascade order — an earlier block loses). Touch: 28px visuals keep size with `::after` hit-area expansion; `@media (hover: none)` strips sticky hover and reveals card delete buttons.

## Dynamic Data Pipeline

`fetch_dynamic.py` (stdlib urllib only — no deps) fetches:
1. **Karakeep:** `GET {KARAKEEP_SERVER_URL}/api/v1/bookmarks?limit=40` w/ Bearer `KARAKEEP_API_KEY` → newest 12 by `createdAt` (title/url/tags/favourited).
2. **Reddit:** Atom feeds `https://www.reddit.com/r/{hermesagent,selfhosted}/new/.rss` — **RSS works unauthenticated from this box; JSON endpoints (www/old/api.reddit.com) are 403-blocked.** 8 posts per sub, 10s delay between requests.
3. **Last.fm:** `user.gettopartists` period=7day limit=5 (key + username, UA `hermes-agent/1.0 (...)`).

Writes `dynamic.json` atomically (tmp + rename). Per-source failure keeps previous data and sets `{source}Stale` — an empty fetch result never blanks a panel.

**Secrets:** `fetch-wrapper.sh` pulls `KARAKEEP_*`/`LASTFM_*` from Infisical (project `af3b8a09...`, env dev) using the persisted token at `~/.cache/infisical/token` (auto-refreshes if >7 days old; also refreshed weekly by Hermes cron `2766f9d9fcc6`).

## Pitfalls

- **Do NOT hammer Reddit when testing.** Unauth requests get rolling 429 penalties (~5-10 min) that can look like permanent blocks. Steady state is 2 fetches/30 min — totally safe. If the panel shows "partial data", check `journalctl --user -u startpage-fetch.service`.
- Reddit feed titles include the sub prefix already; the widget renders its own `r/` badge from the parsed `sub` field.
- `dynamic.json` is served same-origin by `python http.server` — no CORS issues; keep it that way (do not move it off-host).
- After editing `index.html`: `systemctl --user restart startpage.service` (page) and/or `systemctl --user start startpage-fetch.service` (force data refresh).
- `python3 -m http.server` does NOT serve `.tmp` files consistently if a crash leaves `dynamic.json.tmp` — harmless, but delete strays if spotted.

---

## Modifying & Removing Dashboard Links

All hardcoded links are organized into `<section>` tags inside `<main>` in `~/projects/startpage/index.html`:

```html
<section>
  <div class="section-title">Section Name</div>
  <div class="grid">

    <a href="https://example.com" class="card" target="_blank" rel="noopener">
      <div class="card-name"><span class="icon">🔗</span> Service Title</div>
      <div class="card-url">example.com</div>
      <div class="card-desc">Description of service</div>
      <span class="tag">OptionalTag</span> <!-- Optional badge tag -->
    </a>

  </div>
</section>
```

When adding or removing cards:
- Use `patch` with enough surrounding indentation and sibling card context to keep formatting clean.
- Verify total card count after edits via `grep -c 'class="card"' ~/projects/startpage/index.html`.

### Existing Main Sections (order as of 2026-09-23 reorg)
1. `Daily Drivers` (top: your-instance.example, feedecho.net, Hermes Webchat/Dashboard, HA, Karakeep, Fastmail, Kagi, Calendar, OpenRouter, GitHub)
2. `Self-Hosted` (everything tunneled from this box)
3. `fly.io Apps`
4. `here.now Pages` (Jason's own tools/research pages)
5. `Family Guides` (here.now pages made for Moxie/Clarity/Mom)
6. `External Tools`, `Services`, `Social`, `Media`, `Tools & Admin`, `Google`, `Blogs` (old `Quick` folded into Daily Drivers / Tools & Admin)

Section titles are HTML-escaped in source (`Tools &amp; Admin`); match the escaped form when regex-targeting a section, and escape `&` in new card text.

When adding/renaming a built-in section, also update the add-link modal `<option>` list and the `existingCategories` array in `renderCustomLinks()` so localStorage custom links can inject into it.

### Deliberately excluded (Jason's call)
- PixelMark demo sites (Scott Fisher Electric, Henry Electric, PixelMark Web) and writing character profiles (Anna Ken Skywalker, Sera Veyne): experiments, not daily use.
- Duplicate/older here.now copies (quartz-wreath-q4m5, faint-kettle-ma6y retirement guides; grassy-raven-j3nj = energy dashboard mirror).
- your-instance.example, your-instance.example, your-instance.example, dsh: retired; their tunnels and DNS records are deleted. Never re-add.
- your-instance.example: alias of your-instance.example (same tunnel), don't add twice. hermesapi/your-instance.example: API only (404 at /). agentmail-hook, rss-cache, pebble-index: infra/MCP.
- annoying-petrel.pikapod.net (Miniflux): dead, don't add unless it comes back.
- fly.io: `flyctl` has no auth token on this box; enumerate apps via `find ~/projects -maxdepth 3 -name fly.toml` instead.
- Build the page with a Python script that parses existing cards by href and re-emits sections in the desired order (safer than dozens of patch calls); back up to the scratch dir first and assert card count in == out.

---

## Finding "New Sites" for a Bookmark Update

When asked to add recently created sites, enumerate candidates, verify each is live, then patch. Sources:

1. **here.now publishes (all slugs + dates):** `curl -sS -H "Authorization: Bearer $(cat ~/.herenow/credentials)" https://here.now/api/v1/publishes` — lists every publish with `updatedAt` + `siteUrl`. Per-project records: `find ~ -name state.json -path '*.herenow*'`.
2. **Local services = tunnels:** `ls -lt ~/.cloudflared/*.yml` and `ls -lt ~/.config/systemd/user/*.service` (setup date per service). Include user-facing web UIs only; skip infra (your-instance.example) and MCP endpoints (your-instance.example serves /mcp only, not a website).
3. **Session provenance:** `sqlite3 ~/.hermes/state.db "SELECT datetime(timestamp,'unixepoch','localtime'), substr(content,1,200) FROM messages WHERE content LIKE '%slug%' ORDER BY timestamp ASC LIMIT 3;"` — reveals creation session and audience (e.g. "for Moxie", "for your mom").
3b. **Third-party services he *uses* (not hosts):** grep skills for base URLs: `grep -rhoE 'https?://[a-zA-Z0-9.-]+\.(snakepit\.us|totallylegit\.video|dmv\.community|pikapod\.net|fly\.dev)' ~/.hermes/skills | sort | uniq -c`. Also scan for SaaS consoles (infisical, stripe, nano-gpt, agentmail, deezer, prose.sh). Pikapod instances are anonymous slugs; identify by `<title>`. Latest pass added: Dynacat, Phosphor BBS, Paydown (budget), omp Gateway, ohmypi here.now page, ChangeDetection, DMV wiki, Discord, Deezer, Infisical, Stripe, NanoGPT, AgentMail, hermez.prose.sh. your-instance.example: Basic auth 401 at / is normal.
4. **Scope window:** `stat -c '%y' ~/projects/startpage/index.html` = last dashboard edit date; add sites created/updated since then.
5. **Exclusions:** never link your-instance.example (deprecated, do not reference); skip 404 slugs; auth-gated sites (401/302) are fine (services with logins).

Workflow: `cp index.html /tmp/startpage-backup-$(date +%s).html` → patch cards → `systemctl --user restart startpage.service` → verify card count (`grep -c 'class="card"'`, expect +N), and that the served page (`curl -sk https://your-instance.example/`) contains each new card name.

## Deployment & Verification Workflow

After editing `~/projects/startpage/index.html`:

1. **Restart the systemd user service:**
   ```bash
   systemctl --user restart startpage.service
   ```

2. **Verify local service response:**
   ```bash
   curl -s http://127.0.0.1:8499/ | head -10
   ```

3. **Verify public endpoint:**
   ```bash
   curl -sI https://your-instance.example/ | head -5
   ```

4. **Verify card counts & section titles:**
   ```bash
   grep -c 'class="card"' ~/projects/startpage/index.html
   grep 'section-title' ~/projects/startpage/index.html
   ```

5. **Mobile viewport check (Playwright — works even when the browser tools are down):** drive headless Chromium directly. `python3` has playwright installed; launch it with `executable_path` = the newest `~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome` (a version-mismatched build resolves fine with an explicit path). Use `viewport={'width':390,'height':844}, has_touch=True` (touch media emulation) and assert no horizontal overflow via `document.documentElement.scrollWidth <= innerWidth`, plus spot values (grid track list, header stacking, `#date` text). Do NOT use `is_mobile=True` on this build — it reports innerWidth 728 and lays out wrong. Save screenshots to /tmp and review.
