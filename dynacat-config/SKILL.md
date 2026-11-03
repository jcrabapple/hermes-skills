---
name: dynacat-config
description: Use when editing or debugging the Dynacat dashboard (aurora:8081). Covers v3.0.1 config, widgets, themes, podman unit, and the dynacat-feeds sidecar.
references:
  - configuration.md
  - installation.md
  - docker-options.md
  - themes.md
  - custom-api.md
  - extensions.md
  - preconfigured-pages.md
  - faq.md
  - available-widgets.md
  - default_rates.md
  - container-networking.md

  - template-patterns.md
---

# Dynacat Configuration Skill

Use this skill when Jason needs help with his Dynacat dashboard — troubleshooting widget errors, adding/modifying widgets, changing themes, fixing config syntax, Docker deployment, or customizing pages.

## Jason's deployment (read first)

Layout, sidecar, and verification steps live in `references/jason-deployment.md`. Short version:
- Dynacat 3.0.1 at `http://aurora:8081`, unit `container-dynacat.service` (hand-maintained podman-run unit; tag also in `~/dynacat/docker-compose.yml`). `~/dynacat` is a git repo: commit after edits.
- Config: `~/dynacat/config/dynacat.yml` only holds server/theme + `$include: pages/<page>.yml` (home, ops, media, feeds). `pages/health.yml.parked` = dead :8099 health API page.
- Live widgets (House, Solar, Pulse, LLM spend, Cron, Services, Containers, your-instance.example, Last.fm, Overseerr, YouTube, Reddit) are `custom-api`/`rss` widgets reading the **dynacat-feeds** sidecar at `http://host.containers.internal:8098` with header `X-Feeds-Token: ${FEEDS_TOKEN}` (`~/dynacat/.env`, passed via `--env-file`). Source + README: `~/projects/dynacat-feeds`. Put aggregation/secrets in the sidecar, keep templates dumb.
- Custom CSS `/assets/custom.css` defines `df-*` classes (stats, bars, chips, dots, covers, posters, videos, meters).
- Public at **https://your-instance.example** via tunnel `dynacat` (UUID b06e4b64-d040-419a-af64-d68b7b2ca795, `~/.cloudflared/dynacat.yml`, unit `cloudflared-dynacat.service`) -> 127.0.0.1:8081. LAN: http://192.168.1.67:8081.
- Native Dynacat login (user `jason`): `auth.secret-key: ${DYNACAT_AUTH_SECRET}`, `password-hash: ${DYNACAT_PASSWORD_HASH}` from `~/dynacat/.env`; plaintext for Jason in `~/.config/dynacat.env` (600). Never print it. Session cookie lasts 14 days and auto-renews when <7 days remain (AUTH_TOKEN_VALID_PERIOD / REGEN_BEFORE in auth.go), stateless so it survives restarts. Changing env values needs a container restart, not just a config reload. Rotating DYNACAT_AUTH_SECRET logs everyone out.
- `server.proxied: true` + `trusted-proxies: [192.168.1.67, 169.254.1.2]`. Under rootless pasta, cloudflared's loopback connections appear in the container as the host's LAN IP (192.168.1.67) and host->LAN-IP connections as 169.254.1.2; other LAN devices keep their real IPs. Verify by checking a failed-login log line shows the WAN IP and the login `Set-Cookie` has `Secure`. If Aurora's DHCP IP changes, update the list.
- UI editor enabled for `jason` only (`editing-users`).

## Quick Reference

### Config File Location
- Single config file: `config/dynacat.yml` (not `glance.yml` or `config.yml`)
- Docker mount: `./config:/app/config`
- Local dev: `./dynacat.yml` in working directory
- Validate config with: `dynacat --config /path/to/dynacat.yml config:print | less -N`

### Core Structure
```yaml
# Minimal dynacat.yml
pages:
  - name: Home
    columns:
      - size: full          # or "small" (300px fixed)
        widgets:
          - type: rss
            feeds:
              - url: https://example.com/feed
```

### Key Files
- Documentation: `~/.hermes/skills/dynacat-config/references/`
- Full config reference: `references/configuration.md` (104KB, all widget schemas)
- Themes: `references/themes.md`
- Installation: `references/installation.md`
- Docker options: `references/docker-options.md`

---

## Common Tasks

### 1. Add a New Widget

Find the widget type in `references/configuration.md`, then add it to the appropriate column:

```yaml
pages:
  - name: Home
    columns:
      - size: small          # 300px fixed width
        widgets:
          - type: clock
            hour-format: 24h
            timezones:
              - timezone: America/New_York
                label: Home
              - timezone: Europe/Paris
                label: Paris
      - size: full           # fills remaining width
        widgets:
          - type: rss
            title: News
            style: horizontal-cards
            feeds:
              - url: https://feeds.bloomberg.com/markets/news.rss
```

### 2. Change the Theme

Themes are defined with HSL values (hue saturation lightness, no `%` suffix). Copy a preset from `references/themes.md`:

```yaml
theme:
  background-color: 229 19 23
  contrast-multiplier: 1.2
  primary-color: 222 74 74
  positive-color: 96 44 68
  negative-color: 359 68 71
```

Available presets: Teal City, Midnight Navy, Camouflage, Catppuccin Frappe/Macchiato/Mocha, Gruvbox Dark, Kanagawa Dark, Tucan, Dracula, Shades of Purple, Neon Pink (dark); Catppuccin Latte, Peachy, Zebra, Morning Paper, Heather Mist (light).

Custom theme example:
```yaml
theme:
  background-color: 240 21 15
  primary-color: 217 92 83
  contrast-multiplier: 1.2
  presets:
    my-dark:
      background-color: 229 19 23
      primary-color: 222 74 74
    my-light:
      light: true
      background-color: 220 23 95
```

### 3. Use Environment Variables

Insert env vars anywhere with `${VAR_NAME}` syntax:

```yaml
server:
  port: ${PORT}            # simple substitution
  host: ${HOST:-0.0.0.0}   # with default value

- type: custom-api
  url: https://${IMMICH_URL}/api/server/statistics
  headers:
    x-api-key: ${IMMICH_API_KEY}
```

To escape literal `${NAME}`, prefix with backslash: `\${NOT_AN_ENV_VAR}`

### 4. Docker Secrets for Tokens/Passwords

```yaml
# docker-compose.yml
services:
  dynacat:
    image: panonim/dynacat
    secrets:
      - github_token

secrets:
  github_token:
    file: ./secrets/github_token
```

```yaml
# dynacat.yml
- type: releases
  token: ${secret:github_token}
```

Alternative: read from a file whose path is in an env var:
```yaml
token: ${readFileFromEnv:TOKEN_FILE}
```

### 5. Split Config Across Files ($include)

```yaml
# dynacat.yml
pages:
  - name: Home
    columns:
      - size: full
        widgets:
          - $include: widgets/rss.yml
          - $include: widgets/monitor.yml
```

```yaml
# widgets/rss.yml (no extra indentation needed)
- type: rss
  title: News
  feeds:
    - url: https://example.com/feed
```

The `$include` directive must be on its own line. Included files have no extra indentation — the parent context indentation is applied automatically. Changes to included files trigger auto-reload.

### 6. Add Authentication

```yaml
auth:
  secret-key: ${AUTH_SECRET}   # generate with: dynacat secret:make
  users:
    admin:
      password-hash: $2a$10$...   # generate with: dynacat password:hash mypassword
```

CLI commands inside Docker:
```bash
docker run --rm panonim/dynacat secret:make
docker run --rm panonim/dynacat password:hash mypassword
```

Brute-force protection (5 failed attempts in 5 minutes → IP blocked). Enable reverse proxy mode if behind nginx/Traefik:
```yaml
server:
  proxied: true
```

### 7. Update the Container Image

If using plain Docker Compose:
```bash
cd /path/to/dynacat
docker compose pull
docker compose up -d
```

If the container is managed by a **Podman-generated systemd user service** (common on Fedora/Aurora), the image tag is hardcoded in the service file. Update **both** files:

```bash
# 1. Update docker-compose.yml
sed -i 's|image: panonim/dynacat:.*|image: panonim/dynacat:2.2.0|' docker-compose.yml

# 2. Update the systemd service file
sed -i 's|docker.io/panonim/dynacat:.*|docker.io/panonim/dynacat:2.2.0|' ~/.config/systemd/user/container-dynacat.service

# 3. Pull the new image
podman pull docker.io/panonim/dynacat:2.2.0

# 4. Reload systemd and restart
systemctl --user daemon-reload
systemctl --user restart container-dynacat.service
```

Verify:
```bash
podman ps --format "{{.Names}} {{.Image}} {{.Status}}" --filter name=dynacat
```

### 8. Docker Deployment

Recommended docker-compose:
```yaml
services:
  dynacat:
    image: panonim/dynacat
    restart: unless-stopped
    volumes:
      - ./config:/app/config
      - ./assets:/app/assets
    ports:
      - 8080:8080
    env_file: .env
```

Switching from Glance: replace `glanceapp/glance:latest` with `panonim/dynacat:latest`.

Disable dynamic updates (Glance compatibility):
```yaml
environment:
  - ENABLE_DYNAMIC_UPDATE=false
```

### 8. Icon References

Icons use prefix:library:name format:
```yaml
icon: si:immich    # Simple icons (https://simpleicons.org/)
icon: sh:jellyfin  # selfh.st icons
icon: di:traefik   # Dashboard icons (homarr-labs)
icon: mdi:camera   # Material Design icons
icon: /assets/my-icon.png  # local asset
```

Auto-invert for dark themes (black icons on dark bg):
```yaml
icon: auto-invert /assets/my-icon.png
icon: auto-invert sh:dynacat-dark
```

Icons load from cdn.jsdelivr.net. Self-host by placing icons in assets-path and referencing locally.

### 9. Add a Custom API Widget

Fetch JSON from any API and render with Go templates:
```yaml
- type: custom-api
  title: Steam Specials
  cache: 12h
  url: https://store.steampowered.com/api/featuredcategories?cc=us
  headers:
    Accept: application/json
  template: |
    <ul class="list list-gap-10 collapsible-container" data-collapse-after="5">
    {{ range .JSON.Array "specials.items" }}
      <li>
        <a class="size-h4 color-highlight block text-truncate"
           href="https://store.steampowered.com/app/{{ .Int "id" }}/">
           {{ .String "name" }}
        </a>
        <ul class="list-horizontal-text">
          <li>{{ div (.Int "final_price" | toFloat) 100 | printf "$%.2f" }}</li>
        </ul>
      </li>
    {{ end }}
    </ul>
```

Update interval (client-side polling):
```yaml
update-interval: 5s   # only s, m, h supported
```

Subrequests (two API calls, chained):
```yaml
- type: custom-api
  url: https://api.example.com/get-id
  subrequests:
    details:
      url: https://api.example.com/something/${id}
  template: |
    {{ $id := .JSON.String "id" }}
    {{ $details := .Subrequest "details" }}
    <p>{{ $details.JSON.String "title" }}</p>
```

Functions available: `.JSON.String/Int/Float/Bool/Array/Exists(key)`, `toFloat`, `toInt`, `formatNumber`, `formatApproxNumber`, `parseTime`, `formatTime`, `toRelativeTime`, `replaceAll`, `replaceMatches`, `sortByString`, `add`, `sub`, `mul`, `div`, `mod`, `trimPrefix`, `trimSuffix`, etc.

See `references/custom-api.md` for full function list and NDJSON examples.
See `references/template-patterns.md` for reusable template snippets (time formatting, duration display, etc.).

### 10. Formatting Durations (minutes → HHhMMm)

Health/fitness APIs often return durations in raw minutes. Convert to `04h05m` format:

```
{{ printf "%02dh%02dm" (div (.Int "minutes") 60) (mod (.Int "minutes") 60) }}
```

Works with `.Int`, `.JSON.Int`, and values inside `range` loops. For floats, wrap with `toInt`:
```
{{ printf "%02dh%02dm" (div (toInt (.Float "minutes")) 60) (mod (toInt (.Float "minutes")) 60) }}
```

### 11. Server Statistics Widget

```yaml
- type: server-stats
  servers:
    - type: local
      name: My Server
      mountpoints:
        "/":
          name: Root
        "/mnt/data":
          hide: false
```

Remote servers require Dynacat Agent (separate binary, see GitHub).

---

### YouTube Feeds Breaking (404/500) — Migration Required

YouTube deprecated their legacy XML feed API (`/feed/channel?id=UCxxxx` and `/feeds/videos.xml?playlist_id=...`). Dynacat's RSS widget hitting these endpoints will get HTTP 404 or 500 errors every refresh cycle.

**Symptoms:**
- `Failed to fetch youtube feed channel=... status code 404` in Dynacat logs
- `Failed to fetch youtube feed channel=... status code 500` in Dynacat logs
- Multiple channels failing simultaneously (not just one)

**Fix: Migrate to the `videos` widget (requires YouTube Data API v3 key)**

1. Get a YouTube Data API v3 key from [Google Cloud Console](https://console.cloud.google.com/) (YouTube Data API v3, enable the API, create credentials).
2. Store it in your Dynacat environment or dynacat.yml:
   ```yaml
   environment:
     - YOUTUBE_API_KEY=your_api_key_here
   ```
3. Replace RSS-based YouTube widgets with the `videos` widget:
   ```yaml
   - type: videos
     title: Tech Channels
     cache: 1h
     channels:
       - UCXXXXXXXXXX          # channel ID, not feed URL
       - https://youtube.com/channel/UCXXXXXXX
     limit: 10
     include-shorts: false
   ```
4. The `videos` widget uses the official YouTube API under the hood — no RSS parsing, no deprecation risk.

**Why this matters:** A broken RSS widget triggers a failed refresh every 15-25 minutes, filling logs with noise and making real Dynacat errors harder to spot in the nightly log review.

## Pitfalls

### Monitor shows a wall of ERROR (2-3 ms) that clears a minute later
Cause: brief DNS failures inside the rootless container (pasta resolver path). The host resolver was fine; container probes caught `wget: bad address` about 1 in 120, and one burst hit 15 of 19 Cloudflare-proxied sites at once. Dynacat's monitor fails a site on one attempt and keeps the red tick in `show-history` for an hour. Fix in place: every monitor site uses `check-url: http://host.containers.internal:8098/probe?token=${FEEDS_TOKEN}&url=<urlencoded>` plus `timeout: 15s`, so checks run from the host with one retry and the real status passes through (`alt-status-codes` still apply). New monitor sites must follow the same pattern, and the host must be in `PROBE_ALLOWED_SUFFIXES` in feeds.py. Diagnose with `journalctl --user -u dynacat-feeds | grep probe` (retries are logged). Restarting Dynacat clears the in-memory history strip.

### Never bind-mount the LIVE config dir with `:Z` into a second container
`podman run -v ~/dynacat/config:/app/config:Z ... config:print` relabels the directory with a new private SELinux MCS category, and the running dynacat container instantly loses read access (`open /app/config/dynacat.yml: permission denied` in logs, new pages 404). Fix: `systemctl --user restart container-dynacat`. To validate config, copy it to scratch first, or just let auto-reload pick it up and read `podman logs --since 2m dynacat`.

### YouTube `videos` widget is dead (channel XML feeds 404 since 2026)
Logs show `YouTube channel or playlist not found` for every channel. Don't chase API keys: the sidecar's `/youtube` endpoint scrapes channels with `yt-dlp --flat-playlist` every 2h (channel list = `YOUTUBE_CHANNELS` in feeds.py) and a custom-api grid renders it.

### Reddit RSS 429s from Aurora's IP
Anonymous Reddit allows ~1 req/min/IP and Dynacat refetches every feed on each config reload/restart, which got the IP throttled (429 even on the first request of a window). Never point an `rss` widget straight at reddit.com; use the sidecar `/rss/reddit` (one combined `r/a+b` Atom fetch per 30 min, 15 min backoff persisted to disk, placeholder entry while blocked). Real fix if it stays blocked: a Reddit script-app OAuth client.

### Don't use `loading="lazy"` on images in custom-api templates
Dynacat CSS hides `img[loading=lazy]` until its JS adds `.loaded`; images inside custom-api HTML can stay invisible/faded. Plain `<img>` is fine.

### GoToSocial releases live on Codeberg
`superseriousbusiness/gotosocial` 404s on GitHub; use `codeberg:superseriousbusiness/gotosocial` in `releases`.

### Container can't reach host services (custom-api to local API)

When Dynacat runs in a Podman/Docker container and a `custom-api` widget needs to reach a service on the host

1. **The host service must bind to `0.0.0.0`, not `127.0.0.1`.** Loopback is per-namespace — the container has its own. A service on `127.0.0.1:8099` is invisible to the container.

2. **The URL must use `host.containers.internal`**, not `localhost` or `127.0.0.1`. This DNS name resolves to the host from inside the container (works with both pasta and slirp4netns networking).

```yaml
# ✅ Correct — host service on 0.0.0.0, URL uses host.containers.internal
- type: custom-api
  url: http://host.containers.internal:8099/health/summary
  template: |
    <div>{{ .JSON.Int "steps" }}</div>
```

To verify reachability from inside the container (no curl available in minimal images):
```bash
podman exec dynacat /bin/sh -c \
  'printf "GET / HTTP/1.1\r\nHost: host.containers.internal\r\n\r\n" | nc -w 3 host.containers.internal 8099'
```

See `references/container-networking.md` for details on pasta vs slirp4netns and troubleshooting.


## Extended Reference

Load `references/extended-reference.md` when the task requires any of these advanced or less-common topics:

- Troubleshooting
- Widget Quick Reference
- Docker Environment Variables

Keep the common operational path in this file; use the reference for the detailed continuation.
