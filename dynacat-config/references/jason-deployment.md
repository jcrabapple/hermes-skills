# Jason's Dynacat deployment (Aurora)

Built 2026-10-11 (upgrade 2.2.0 -> 3.0.1 + sidecar). Verify current state before trusting details.

## Files

| Path | Role |
|---|---|
| `~/dynacat/config/dynacat.yml` | server (proxied, trusted-proxies, editor for jason), auth, theme (+ `custom-css-file: /assets/custom.css`), `$include` of pages |
| `~/dynacat/config/pages/{home,ops,media,feeds}.yml` | one page each, file starts with `- name: ...`. The Health page was deleted 2026-10-11 (Jason doesn't want to set up the Google Health API); don't re-add it. |
| `~/dynacat/assets/custom.css` | `df-*` utility classes used by the custom-api templates |
| `~/dynacat/assets/dynacat.db` | server-side to-do storage (gitignored) |
| `~/dynacat/.env` | `FEEDS_TOKEN`, `DYNACAT_AUTH_SECRET`, `DYNACAT_PASSWORD_HASH`, `SONARR_URL/API_KEY`, `RADARR_URL/API_KEY` (600, gitignored; Sonarr/Radarr also in `~/.hermes/.env`) |
| `~/.config/systemd/user/container-dynacat.service` | podman run unit: `--env-file ~/dynacat/.env`, `-e TZ`, `/etc/os-release:/host/etc/os-release:ro` (server-stats shows Fedora) |
| `~/projects/dynacat-feeds/feeds.py` | sidecar, port 8098, unit `dynacat-feeds.service` (symlinked) |

## Pages

- **Home** (`d h`): clock (local + Maui + UTC), weather, calendar (Sonarr+Radarr hosts, `show-release-state`) | search (kagi, bangs !gh !yt !lfm !dg !ov !ai !w, bookmark+monitor search), bookmarks, split Solar + House | Pulse, Self-hosted bookmarks (icons), to-do (server), server-stats.
- **Ops** (`d o`): LLM spend + OpenRouter balance, your-instance.example | public-services monitor (show-history), Cron, Services on Aurora | Containers, speedtest (12h), releases.
- **Media** (`d m`): Last.fm now/recent, top artists 7d | albums on repeat 30d, Overseerr requests | media bookmarks.
- **Feeds** (`d f`): markets, mead RSS | HN/Lobsters, Reddit via sidecar, YouTube via sidecar | Hawaii RSS.

## Adding a sidecar-backed widget

1. Add `build_<name>()` returning template-ready JSON (preformatted strings, percentages, booleans) and register it in `ROUTES` with a TTL.
2. Test the builder directly: `cd ~/projects/dynacat-feeds && python3 -c "import feeds,json;print(json.dumps(feeds.build_<name>())[:800])"`.
3. `systemctl --user restart dynacat-feeds` (YouTube/Reddit schedules resume from disk; restarts are cheap).
4. Widget: `type: custom-api`, `url: http://host.containers.internal:8098/<name>`, `headers: {X-Feeds-Token: ${FEEDS_TOKEN}}`. Subrequests need their own `headers` (YAML anchor `&feeds_auth` / `*feeds_auth` within one file).
5. Verify: `curl -s localhost:8081/api/pages/<slug>/content/ | grep -c widget-error-header` must be 0, and `podman logs --since 5m dynacat`.

## Template facts (Dynacat 3.0.1)

- Dot paths work: `.JSON.String "spend.day"`, `.JSON.Bool "openrouter.low"`.
- Arrays of strings: `{{ range .JSON.Array "down" }}{{ .String "" }}{{ end }}`.
- Nested arrays on elements: `{{ range .Array "items" }}`.
- Utility classes available: `color-highlight/subdue/positive/negative/primary`, `size-h1..h6`, `flex`, `items-center`, `justify-between`, `gap-5..55`, `list list-gap-N`, `text-truncate(-2-lines)`, `min-width-0`, `shrink-0`, `margin-top-N`, `collapsible-container` + `data-collapse-after`.
- CSP allows external `img-src https:` and inline styles.

## Calendar releases (client-side)

The calendar widget's server HTML is an empty `<div class="calendar" data-calendar-releases="true">`; releases load via JS `POST /api/widgets/<widget-id>/action/releases/<year>/<month>` (plain curl gets 403; call it with `fetch` from a logged-in browser page). Counting sources there is the way to verify Sonarr/Radarr wiring.

## Retired services

Mattermost and AudioMuse are retired (Jason, 2026-10-11): never add them to the monitor or bookmarks. `cloudflared-audiomuse.service` is disabled; the Cloudflare-side tunnels/DNS for both may still exist.

## HA backups

Automatic backups configured 2026-10-11 via HA WebSocket `backup/config/update`: daily 04:45, keep 7, agent `backup.local` only, encrypted. Key in `~/.config/home-assistant-backup.env` (600). Files: `~/home-assistant/config/backups/*.tar` (~24 MB each). No offsite copy. House widget shows the age from `sensor.backup_last_successful_automatic_backup` and turns red at 3 days.
