---
name: nanogpt-tiktok
description: Scrape TikTok hashtags, profiles, searches, video URLs, comments, and media metadata through NanoGPT's API. Uses your existing NanoGPT API key.
---

# NanoGPT TikTok Scraper

Scrape TikTok content via NanoGPT's managed TikTok scraper (`POST /api/v1/tiktok`). Supports four source modes: hashtags, profiles, keyword search, and direct video URLs.

## Prerequisites

- NanoGPT API key in `~/.config/nanogpt/.env` (`NANOGPT_API_KEY=sk-nano-...`) or `NANOGPT_API_KEY` env var
- `curl` or `requests` Python library

## Script

A convenience CLI is at `scripts/scrape_tiktok.py` — handles API key loading, payload building, and formatted output.

```bash
# Scrape by video URL with transcript
./scripts/scrape_tiktok.py --urls "https://www.tiktok.com/t/ZTkngGoyg/" --max-charge 0.60

# Scrape with transcript fetch
./scripts/scrape_tiktok.py --urls "https://www.tiktok.com/t/ZTkngGoyg/" --show-transcript

# Search by hashtag
./scripts/scrape_tiktok.py --hashtags ai,python --results 20 --comments 3

# Keyword search with filters
./scripts/scrape_tiktok.py --search "machine learning" --min-hearts 1000 --after 2026-01-01

# Profile lookup
./scripts/scrape_tiktok.py --profiles nba --results 10

# With transcription (needs --max-charge $0.60+)
./scripts/scrape_tiktok.py --urls "https://www.tiktok.com/@user/video/123" --transcribe all --max-charge 0.60

# Save raw JSON
./scripts/scrape_tiktok.py --hashtags ai --output results.json
```

## API Endpoint

```
POST https://nano-gpt.com/api/v1/tiktok
Authorization: Bearer $NANOGPT_API_KEY
Content-Type: application/json
```

## Source Modes

| Source | Key | Example |
|--------|-----|--------|
| `Hashtags` | `hashtags` | `["ai", "python"]` |
| `Profiles` | `profiles` | `["jack", "nba"]` |
| `Search` | `searchQueries` | `["machine learning tutorial"]` |
| `Video URLs` | `postURLs` | `["https://www.tiktok.com/t/ZTkngGoyg/"]` |

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `source` | string | `"Hashtags"` | Source mode |
| `hashtags` | string[] | — | Hashtag names (no #). When source=Hashtags |
| `profiles` | string[] | — | Usernames (no @). When source=Profiles |
| `searchQueries` | string[] | — | Search keywords. When source=Search |
| `postURLs` | string[] | — | TikTok video URLs. When source=Video URLs |
| `scrapeRelatedVideos` | boolean | false | Also scrape related videos (with `postURLs`) |
| `resultsPerPage` | integer | 10 | Videos per source (1-50) |
| `resultLimit` | integer | 10 | Max total results |
| `publishedAfter` | string | — | ISO date filter (e.g. `2026-01-01`) |
| `publishedBefore` | string | — | ISO date filter |
| `minHearts` | integer | — | Minimum like count |
| `maxHearts` | integer | — | Maximum like count |
| `commentsPerPost` | integer | 0 | Comments to fetch per video |
| `proxyCountryCode` | string | `"None"` | Proxy country for region-locked content |
| `downloadVideos` | boolean | false | Download video files |
| `downloadCovers` | boolean | false | Download cover images |
| `downloadAvatars` | boolean | false | Download author avatars |
| `downloadSubtitlesOptions` | string | `"NEVER_DOWNLOAD_SUBTITLES"` | See subtitles section below |
| `maxTotalChargeUsd` | float | — | Max cost in USD (required when transcription enabled, min $0.60) |
| `waitForFinishSecs` | integer | 180 | How long to wait for scraping |
| `additionalJson` | object | — | Extra JSON passed through to the scraper |

## Subtitles & Transcription

The `downloadSubtitlesOptions` parameter controls subtitle handling:

| Value | Behavior | Cost Impact |
|-------|----------|-------------|
| `NEVER_DOWNLOAD_SUBTITLES` | Don't fetch subtitles | Cheapest |
| `DOWNLOAD_SUBTITLES` | Download existing ASR subtitles via TikTok CDN | Low |
| `DOWNLOAD_AND_TRANSCRIBE_MISSING_SUBTITLES` | Download existing + transcribe any missing | Medium |
| `TRANSCRIBE_ALL_VIDEOS` | Transcribe all videos from scratch | Most expensive |

**How subtitles work:** The Apify actor (`clockworks/tiktok-scraper`) extracts ASR subtitles from TikTok's own speech recognition system. These are stored in two places:

1. **TikTok CDN** (`subtitleLinks[].tiktokLink`) — **This works!** The URL looks like a video CDN endpoint, but a GET request returns the full **WebVTT file** with timestamps and spoken text. This is the preferred method — no auth needed, fast, and free.

2. **Apify KVS** (`subtitleLinks[].downloadLink`) — Requires Apify API auth to access (NanoGPT's internal account). Not directly usable with your NanoGPT API key.

**Priority for fetching:** Always try `tiktokLink` first (it's the full VTT), fall back to `downloadLink` if needed.

**What `--show-transcript` does:** The CLI's `--show-transcript` flag:
1. Extracts `subtitleLinks[].tiktokLink` from the response
2. Downloads the WebVTT content
3. Strips timestamps and headers
4. Returns clean plain text

### Usage Examples with Subtitles

```bash
# Get video metadata + subtitles (tiktokLink is the VTT file)
curl -s -X POST https://nano-gpt.com/api/v1/tiktok \
  -H "Authorization: Bearer $NANOGPT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "postURLs": ["https://www.tiktok.com/t/ZTkngGoyg/"],
    "downloadSubtitlesOptions": "DOWNLOAD_SUBTITLES",
    "maxTotalChargeUsd": 0.60,
    "waitForFinishSecs": 60
  }' | python3 -c "
import json,sys,urllib.request
d=json.load(sys.stdin)
sl=d['items'][0]['videoMeta']['subtitleLinks'][0]
vtt=urllib.request.urlopen(sl['tiktokLink']).read().decode()
lines=[l for l in vtt.split('\n') if l.strip() and not l.startswith('WEBVTT') and '-->' not in l and not l[0].isdigit()]
print(' '.join(lines)[:1000])
"

# Or use the CLI
./scripts/scrape_tiktok.py --urls "https://www.tiktok.com/t/ZTkngGoyg/" --show-transcript
```

## Pricing

Charged through NanoGPT billing. Per-event pricing:

| Event | Cost (USD) |
|-------|-----------|
| Result (video metadata) | $0.00360 |
| Video download | $0.00120 |
| Comment | $0.00120 |
| Transcription minute | $0.04920 |
| Actor start | $0.00120 |
| Filter/popularity applied | $0.00120 each |

**Estimates:** ~$0.0048 for a single video URL with no transcription. ~$0.06-0.15 with transcription. ~$0.60 for 10 hashtag results with no extras.

## Response Format

The API returns `items` (not `data`) for the video array. Each video object uses `authorMeta`, `videoMeta`, `musicMeta` (not flat author/video/music keys). Engagement metrics are top-level integers (`diggCount`, `playCount`, etc.) not nested under a `stats` key.

**Key `authorMeta` fields** (the CLI display may use friendlier labels — always check raw field names when parsing JSON):

| JSON field | CLI display label | Notes |
|-----------|-------------------|-------|
| `name` | Creator handle | Without @ |
| `fans` | followers | **Not** `followers` — that key doesn't exist |
| `nickName` | Display name | May differ from `name` |
| `verified` | Verified badge | Boolean |

**Key top-level fields:**
- `text` — video caption/description
- `webVideoUrl` — canonical URL (use this, not the short t/t link)
- `createTime` — Unix timestamp (seconds)
- `hashtags` — array of {id, name} objects

## Pitfalls

- **Prefer the CLI script over the direct `nanogpt_tiktok_scraper` tool call.** The tool call can return 400 errors on valid URLs where the CLI script (`scripts/scrape_tiktok.py`) succeeds. The CLI handles API key loading, retries, and error formatting more robustly. If the tool call fails, fall back to the CLI before reporting the URL as un-scrapeable.
- Scraping runs on NanoGPT's infrastructure — wait time depends on job queue
- Increase `waitForFinishSecs` for large result sets or when downloading media
- `TRANSCRIBE_ALL_VIDEOS` requires `maxTotalChargeUsd` to be set (minimum $0.60)
- Subtitle files are served via two URLs: `subtitleLinks[].tiktokLink` (TikTok CDN — WORKS, returns VTT directly) and `subtitleLinks[].downloadLink` (Apify KVS — requires Apify API auth). Always try `tiktokLink` first
- The `tiktokLink` URL looks like a video CDN endpoint (`Content-Type: video/mp4`) but actually returns WebVTT subtitle content. Trust the content, not the Content-Type header
- The `text` field contains the video caption/description — use this as your primary text content
- Fetch the VTT from `tiktokLink` immediately after scraping — CDN URLs may expire
- Results may be limited by TikTok's anti-scraping measures
- The API key lives at `~/.config/nanogpt/.env` — source it before running curl
- **Don't `source` the .env in a persistent shell.** The script prefers the `NANOGPT_API_KEY` env var over the file. Sourcing the file overwrites a working env key, and every later call then returns HTTP 401 `invalid_api_key`. If you hit 401, check `env | grep -c NANOGPT` first and compare against the key in a running process's environ (`/proc/<pid>/environ`) before blaming the key.
- `scripts/scrape_tiktok.py` is not executable in this checkout. Run it as `python3 scripts/scrape_tiktok.py ...`.
- For the full transcript, don't trust the CLI's inline display. On 2026-10-16 it cut a 776-char transcript short and printed `... (776 chars total)`. Save the raw JSON with `--output`, load it in Python, and fetch `items[0]['videoMeta']['subtitleLinks'][0]['tiktokLink']` with plain urllib (no auth). Skip `WEBVTT` lines, `-->` timing lines, digit-only cue numbers, and consecutive duplicate lines (ASR cues repeat text). That reproduced the CLI's own 776-char total exactly.
- `--raw` and `--show-transcript` are incompatible flags — `--raw` outputs only the raw JSON response and suppresses the formatted transcript display. Use `--show-transcript` without `--raw` to see the transcript inline, or use `--raw` alone and manually fetch the VTT from `subtitleLinks[].tiktokLink` afterwards
- `tiktokLink` and `downloadLink` may be the *identical URL* pointing to TikTok's video CDN (mime_type: video_mp4) — the response still returns WebVTT subtitle content despite the video CDN URL. Trust the content, not the URL pattern
- Some videos have `transcriptionLink: null` but still have ASR subtitles via `subtitleLinks[].tiktokLink` — always check `subtitleLinks` first, not `transcriptionLink`
- **Do NOT use browser_navigate to read TikTok pages.** The browser loads the target video but also shows recommended/fed videos on the same page. It's easy to grab the description or content from a recommended video instead of the actual linked video. Always use the CLI script (`scrape_tiktok.py`) to get the correct video metadata. The scraper resolves short links (`/t/Zxxx/`) to their canonical URLs and returns the right data.
- Cheapest path to a transcript: scrape with default `downloadSubtitlesOptions` ($0.0048 for a single video), then manually curl the VTT from `tiktokLink`. Avoid `TRANSCRIBE_ALL_VIDEOS` ($0.0492/min) unless ASR subtitles are genuinely missing
