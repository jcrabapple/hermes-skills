---
name: overseerr
description: Search, request, and manage media through Overseerr (movies/TV shows via Radarr/Sonarr). Use when someone asks to find, request, or check the status of a movie or TV show on your Plex server.
trigger: "overseerr, request a movie, request a show, find a movie, Plex media request, what's on plex"
tools: [overseerr_search, overseerr_request, overseerr_requests, overseerr_delete_request, overseerr_status]
tags: [media, plex, radarr, sonarr, automation]
---

# Overseerr Media Request Workflow

## Sonarr / Radarr (direct API)

- `SONARR_URL`/`SONARR_API_KEY`, `RADARR_URL`/`RADARR_API_KEY` in `~/.hermes/.env` (also `~/dynacat/.env` for the dashboard calendar). API v3, header `X-Api-Key`. Sonarr 4.0.x, Radarr 6.3.x, both on the media server (51.81.84.54, no SSH from Aurora). Library is a cloud mount (root folders `/plex-media/tv`, `/movies` report ~72,000 TB free).
- **Jason's rule (2026-10-11): never re-download anything already in the library.** All quality profiles have `upgradeAllowed: false` and media management `downloadPropersAndRepacks: doNotUpgrade` in both apps. The default profiles (Sonarr 'WEB-1080p', Radarr 'HD Bluray + WEB', id 7, TRaSH-style) had `cutoffFormatScore: 10000`, which is unreachable, so with upgrades on they re-grabbed endlessly (30 days: 233 Sonarr + 52 Radarr files replaced as 'Upgrade'). Don't re-enable upgrades without asking. A bad release on disk gets fixed with a manual search in the UI.
- Verify the rule with a live search: `GET /api/v3/release?episodeId=<id with file>`; rejections must include "does not allow upgrades". `wanted/cutoff` counts do NOT change when upgrades are off; it's only a report.
- Sabnzbd at `https://sabnzbd.totallylegit.video` (v5.1.x): `SABNZBD_URL`/`SABNZBD_API_KEY` in `~/.hermes/.env` (the key is masked in the *arr download-client config). Paths: incomplete `/incomplete-downloads`, complete `/downloads` (same mount in Sabnzbd and the *arr containers; subfolders `auto_import`, `failed_imports`, `incomplete`). Leftover check: `mode=history`, `mode=status&skip_dashboard=1` (`folders` = orphaned jobs), `mode=browse&name=<path>`, plus *arr `GET /api/v3/filesystem?path=/downloads/...&includeFiles=true`. *arr download clients have removeCompleted/removeFailed and autoRedownloadFailed on, so Sabnzbd history normally stays empty. As of 2026-10-11 Sabnzbd was paused indefinitely (`pause_int` 0, no warnings, apparently manual), with a 10 MB/s speed limit; don't resume without asking.

Overseerr is a self-hosted media request manager that routes requests to Radarr (movies) and Sonarr (TV) for automated download management.

**Credentials:** Requires OVERSEERR_URL and OVERSEERR_API_KEY in env.

---

## Workflows

### 1. Search for media

Use overseerr_search first to find the correct tmdb_id or tvdb_id before requesting.

```
overseerr_search(query="movie title or show name")
```

Look for the id field in results. Note whether the result is a movie (mediaType: "movie") or TV show (mediaType: "tv").

### 2. Request a movie

```
overseerr_request(media_type="movie", tmdb_id=<tmdbId from search>)
```

### 3. Request a TV show

For the full series:
```
overseerr_request(media_type="tv", tmdb_id=<tmdbId from search>)
```

For specific seasons only:
```
overseerr_request(media_type="tv", tmdb_id=<tmdbId>, seasons=[1, 2, 3])
```

Returns JSON with `results` array. Each result has `id` (TMDB ID), `mediaType` (\"movie\" or \"tv\"), `name`/`title`, `overview`, etc.

**CRITICAL: The `/api/v1/request` endpoint does NOT include `title` or `name` in the `media` object.** Each media object only contains metadata like `tmdbId`, `mediaType`, and `ratingKey`. To get actual titles, you must fetch media details individually via `/api/v1/movie/{tmdbId}` or `/api/v1/tv/{tmdbId}`. See the Direct API Usage section below for the full workflow.

### 5. Cancel a request

```
overseerr_delete_request(request_id=<id from overseerr_requests>)
```

### 6. Check Overseerr health

```
overseerr_status()
```

---

## Common error handling

| Error | Cause | Fix |
|-------|-------|-----|
| API key not configured | Missing env vars | Set OVERSEERR_URL and OVERSEERR_API_KEY |
| 404 on search | Query too vague | Try alternate titles, actor names |
| 400 on request | Media already requested | Check overseerr_requests first |
| "Parameter 'query' must be url encoded" | Raw spaces/special chars in query URL | `curl --data-urlencode` is NOT reliable — use Python `urllib.parse.quote` or manual `%20` |
| 401/403 on request | Wrong or expired API key | Regenerate in Overseerr settings |

---

## Direct API Usage (when MCP tools unavailable)

If the overseerr MCP tools aren't loaded, use curl against the Overseerr API directly. Requires `OVERSEERR_URL` and `OVERSEERR_API_KEY` in env.

### Search
```bash
set -a; source ~/.hermes/.env; set +a
curl -s -G "$OVERSEERR_URL/api/v1/search" \
  --data-urlencode "query=TITLE" \
  -H "X-Api-Key: $OVERSEERR_API_KEY"
```

**Pitfall (verified 2026-08): `curl --data-urlencode` does NOT URL-encode spaces correctly against Overseerr — a multi-word query still returns `"Parameter 'query' must be url encoded"`.** Encode with Python instead:
```bash
ENC=$(python3 -c "import urllib.parse; print(urllib.parse.quote('TITLE'))")
curl -s "$OVERSEERR_URL/api/v1/search?query=$ENC" -H "X-Api-Key: $OVERSEERR_API_KEY"
```
Manual `%20` also works. A ready helper (search + request) lives at `~/.hermes/profiles/voice/scripts/overseerr.py`.

Returns JSON with `results` array. Each result has `id` (TMDB ID), `mediaType` ("movie" or "tv"), `name`/`title`, `overview`, etc.

### Get TV show details (to find available seasons)
```bash
curl -s "$OVERSEERR_URL/api/v1/tv/TMDB_ID" \
  -H "X-Api-Key: $OVERSEERR_API_KEY"
```
Returns `seasons` array with `seasonNumber` for each season.

### Request a TV show
**Important:** The request body requires `mediaId` (not `tmdbId`), plus `tvdbId` and an explicit `seasons` array.
```bash
curl -s -X POST "$OVERSEERR_URL/api/v1/request" \
  -H "X-Api-Key: $OVERSEERR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"mediaType":"tv","mediaId":TMDB_ID,"tvdbId":TMDB_ID,"seasons":[1]}'
```
- `mediaId` = TMDB ID from search results (required, not optional)
- `tvdbId` = same TMDB ID works
- `seasons` = array of season numbers to request (required)
- Missing `mediaId` → `"request.body should have required property 'mediaId'"` error
- Missing `seasons` → `"Cannot read properties of undefined (reading 'filter')"` error

### Request a movie
```bash
curl -s -X POST "$OVERSEERR_URL/api/v1/request" \
  -H "X-Api-Key: $OVERSEERR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"mediaType":"movie","mediaId":TMDB_ID}'
```

## Tips

- Search terms: Use full movie/show titles. Year helps for disambiguation. Actor names also work.
- TV shows: If you only want specific seasons, pass the seasons parameter (list of season numbers).
- Request lifecycle: pending > approved > available. Someone with admin access in Overseerr needs to approve before downloading starts.
- Already requested: Overseerr returns a 400 if the media is already in your request list. Always check overseerr_requests first.
- No results: If a title returns zero results, it likely doesn't exist in TMDB yet. Could be an unreleased/upcoming show or a made-up title. Try shortened or alternate names.

## Example: Full Request Round-Trip

```
overseerr_search(query="Dune Part Two")
→ id=693134, mediaType="movie", title="Dune: Part Two"

overseerr_request(media_type="movie", tmdb_id=693134)
→ 201 Created

overseerr_requests(status="pending")
→ Shows the request waiting for approval
```
