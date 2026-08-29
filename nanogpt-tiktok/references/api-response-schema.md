# TikTok Scraper API Response Schema

Annotated reference for the actual response structure returned by `POST /api/v1/tiktok`. Reverse-engineered from live API calls.

## Top-Level Structure

```json
{
  "object": "tiktok.scrape",
  "actor": "clockworks/tiktok-scraper",
  "name": "TikTok Scraper",
  "model": "tiktok-scraper",
  "status": "SUCCEEDED",
  "runId": "q1RGbQ6tSMAT3Cdw0",
  "defaultDatasetId": "9NCC7XM6vXRxmyFye",
  "items": [
    { "video object" }
  ],
  "usage": {},
  "metadata": {}
}
```

**Key:** The video array key is `items`, NOT `data`.

## Video Object (`items[]`)

| Field | Type | Notes |
|-------|------|-------|
| `id` | string | TikTok video ID |
| `text` | string | Video caption (hashtags inline) |
| `textLanguage` | string | e.g. `"en"` |
| `createTime` | int | Unix timestamp |
| `createTimeISO` | string | ISO 8601 |
| `locationCreated` | string | Country code e.g. `"US"` |
| `isAd` / `isPinned` / `isSlideshow` / `isSponsored` | boolean | Flags |
| `authorMeta` | object | Creator info (see below) |
| `musicMeta` | object | Soundtrack info |
| `videoMeta` | object | Video metadata + subtitleLinks |
| `webVideoUrl` | string | Canonical URL |
| `submittedVideoUrl` | string | URL that was submitted |
| `diggCount` | int | Likes (TOP-LEVEL, not `stats.diggCount`) |
| `playCount` | int | Views |
| `commentCount` | int | Comments |
| `shareCount` | int | Shares |
| `collectCount` | int | Bookmarks |
| `hashtags` | array | `[{id, name, title, cover}]` |
| `mentions` | array | @mentions |
| `effectStickers` | array | `[{name, ID}]` |
| `mediaUrls` | array | Downloaded media (when downloadVideos enabled) |
| `commentsDatasetUrl` | string\|null | Apify dataset for comments |

### `authorMeta`

`name` (username), `nickName` (display), `verified`, `signature` (bio), `fans` (followers), `following`, `heart` (total likes), `video` (post count), `avatar`, `profileUrl`, `privateAccount`, `createTime`.

### `videoMeta`

`height`, `width`, `duration` (seconds), `definition`, `format`, `coverUrl`, `originalCoverUrl`, `subtitleLinks` (array), `transcriptionLink` (often null).

### `subtitleLinks[]`

Each entry: `language` (e.g. `"eng-US"`), `source` (`"ASR"`), `downloadLink` (Apify KVS, needs auth), `tiktokLink` (**TikTok CDN — serves VTT content directly!**), `version`.

## Pricing Events

| Event | Cost |
|-------|------|
| `result` | $0.00360 |
| `actor-start` | $0.00120 |
| `video-download` | $0.00120 |
| `comment-dataset-item` | $0.00120 |
| `transcription-minute` | $0.04920 |
| `filter-applied` | $0.00120 |

## Common Mistakes

- **Array key is `items`, not `data`** — most common bug
- **Engagement is flat**: `diggCount` at top level, NOT `stats.diggCount`
- **Author is `authorMeta`**, not `author`
- **Subtitle source is `tiktokLink`**, not `downloadLink` (which needs Apify auth)
- **No results still costs $0.0012** (actor-start fee)
