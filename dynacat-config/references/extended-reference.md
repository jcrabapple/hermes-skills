# Extended Reference: Troubleshooting

This file contains detailed material moved from `SKILL.md` for progressive disclosure. Load it when the task needs one of the sections listed below.

## Troubleshooting

### Widget shows stale or missing data
When a custom-api widget appears to have missing data (e.g., recent dates absent from a table), verify what Dynacat is actually rendering before blaming the backend:

```bash
# Fetch the server-rendered widget HTML for a page
curl -s "http://localhost:8081/api/pages/health/content/" | grep -A 30 "Widget Title"
```

This hits Dynacat's internal API at `/api/pages/{slug}/content/` and returns the fully rendered HTML (templates already evaluated against the API response). If the data is correct here but missing in the browser, it's a browser cache issue — tell the user to hard-refresh (Ctrl+Shift+R). If the data is wrong here, the problem is in the backend API or the template.

Also check the backend API directly:
```bash
curl -s http://host.containers.internal:8099/health/trends | python3 -m json.tool
```

### Config not reloading
- File edits trigger auto-reload automatically
- Env var changes require manual container restart: `docker compose restart dynacat`
- Config deleted → watch is stopped even if recreated

### YAML parsing errors with $include
Line numbers in the error will be wrong because inclusion happens before YAML parsing. Use:
```bash
dynacat --config /path/to/dynacat.yml config:print | less -N
```
or inside Docker:
```bash
docker run --rm -v ./dynacat.yml:/app/config/dynacat.yml panonim/dynacat config:print | less -N
```

### Rate limiting on APIs
- GitHub: 60 req/hr unauthenticated. Add token: `${GITHUB_TOKEN}`
- Reddit: VPS IPs get 403. Use `app-auth` property or proxy
- Cache results: `cache: 1h` on widgets reduces API calls

### Invalid config on startup
Dynacat exits outright with error. If started successfully then edited to invalid: continues running with old config, error shown in console, reloads when fixed.

### Config reload clears cache
Every config reload refetches all widget data. Can trigger rate limiting if done too frequently.

---

## Widget Quick Reference

| Widget | Required props | Key optional props |
|--------|----------------|-------------------|
| `bookmarks` | `groups` | `icon`, `same-tab`, `hide-arrow` |
| `calendar` | — | `first-day-of-week` |
| `change-detection` | `instance-url` | `token`, `limit`, `watches` |
| `clock` | — | `hour-format`, `timezones` |
| `custom-api` | `template` | `url`, `headers`, `cache`, `update-interval` |
| `dns-stats` | `url` | `service` (adguard/pihole/technitium), `token` |
| `docker-containers` | — | `hide-by-default`, `sock-path`, `category` |
| `docker-controller` | — | `show`, `update-interval` |
| `extension` | `url` | `allow-potentially-dangerous-html` |
| `group` | `widgets` | tabs for grouping widgets |
| `hacker-news` | — | `limit`, `sort-by` (top/new/best) |
| `html` | `source` | raw HTML embed |
| `iframe` | `source` | `height` |
| `latest-media` | `hosts` | `item-count`, `columns`, `libraries` |
| `lobsters` | — | `instance-url`, `sort-by`, `tags` |
| `markets` | `markets` | `sort-by`, `chart-link-template` |
| `monitor` | `sites` | `cache`, `show-failing-only` |
| `playing` | `hosts` | `show-progress-bar`, `episode-title-format` |
| `reddit` | `subreddit` | `style`, `show-thumbnails`, `app-auth` |
| `releases` | `repositories` | `token`, `show-source-icon` |
| `repository` | `repository` | `token`, `pull-requests-limit` |
| `rss` | `feeds` | `style`, `limit`, `collapse-after` |
| `search` | — | `search-engine`, `bangs`, `autofocus` |
| `server-stats` | — | `servers`, `mountpoints` |
| `split-column` | `widgets` | `max-columns` (multi-column layout) |
| `to-do` | — | `id`, `storage` (local/server) |
| `torrenting` | `hosts` | `hide-completed`, `hide-bar` |
| `twitch-channels` | `channels` | `sort-by`, `collapse-after` |
| `twitch-top-games` | — | `exclude`, `limit` |
| `videos` | `channels` | `playlists`, `style`, `include-shorts` |
| `weather` | `location` | `units`, `hour-format` |

---

## Docker Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `LOG_LEVEL` | INFO | ERROR, WARN, INFO, DEBUG. DEBUG shows all API requests/responses. |
| `BIND` | 0.0.0.0 | Address to listen on. Use `127.0.0.1` for localhost only. |
| `ENABLE_DYNAMIC_UPDATE` | true | Set to `false` to disable automatic widget refresh. |

All three require container restart to take effect (not hot-reloaded).
