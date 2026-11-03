# NanoGPT Social Scraper API Format — verified 2026-07-06

The `nanogpt_reddit_scraper` and `nanogpt_tiktok_scraper` tools wrap Apify actors
exposed through the NanoGPT API. The two scrapers have **different payload formats**
- the Reddit one is broken as shipped in the plugin and needs a workaround.

## Authentication

Both use Bearer auth:
```
Authorization: Bearer <NANOGPT_API_KEY>
Content-Type: application/json
```

## Reddit Scraper (`POST /api/v1/reddit`)

### BROKEN: `searchTerms` payload (what the plugin sends)

The plugin code at `nanogpt-tools/__init__.py:429` sends:
```json
{
  "searchTerms": ["Raspberry Pi 5"],
  "maxItems": 3,
  "maxPostCount": 3,
  "maxComments": 0,
  "sort": "relevance",
  "waitForFinishSecs": 180,
  "resultLimit": 3
}
```

Response: `400 {"error":{"message":"Provide at least one Reddit URL or search term.","code":"invalid_request"}}`

Every field name variant was tested (`searchTerms`, `search_terms`, `q`, `query`,
`search`, `terms`, `keywords`, `redditUrls`) - all return 400 when the value is a
plain string/array of strings.

### WORKING: `startUrls` payload (Apify format)

The API expects Apify-style `startUrls` with Reddit search URLs:

```json
{
  "startUrls": [
    {"url": "https://www.reddit.com/search/?q=Raspberry+Pi+5+projects&sort=relevance&t=month"}
  ],
  "maxItems": 5,
  "maxPostCount": 5,
  "maxComments": 0,
  "waitForFinishSecs": 180
}
```

For subreddit-scoped search:
```
https://www.reddit.com/r/{subreddit}/search/?q={query}&restrict_sr=on&sort=relevance&t=month
```

URL-encode the query. Use `+` for spaces.

### Response shape

```json
{
  "object": "reddit.scrape",
  "name": "Reddit Scraper",
  "model": "reddit-scraper",
  "status": "SUCCEEDED",
  "runId": "...",
  "defaultDatasetId": "...",
  "items": [
    {
      "id": "t3_1ulldsq",
      "parsedId": "1ulldsq",
      "url": "https://www.reddit.com/r/cyberDeck/comments/1ulldsq/...",
      "username": "Screasebeasi",
      "title": "PiDeck V2 - updated 7 Inch handheld with Raspberry Pi 5",
      "communityName": "r/cyberDeck",
      "parsedCommunityName": "cyberDeck",
      "body": "...",
      "html": "...",
      "dataType": "post",
      "createdAt": "2026-07-02T15:27:04.000Z"
    }
  ]
}
```

### Key field mapping (NanoGPT -> normalized)

| NanoGPT field | Normalized field | Notes |
|---------------|-----------------|-------|
| `url` | `url` | Full Reddit permalink |
| `dataType` | - | "post", "community", or "user". Only "post" has content |
| `title` | `title` | Post title |
| `body` | `selftext` | Post body (truncate to 500 chars for snippets) |
| `communityName` | `subreddit` | Format: "r/subreddit". Strip "r/" prefix |
| `parsedCommunityName` | (alternative) | Already stripped: "cyberDeck" |
| `createdAt` | `date` / `created_utc` | ISO 8601 string (parse with datetime.fromisoformat) |
| `username` | `author` | Reddit username (may be "[deleted]") |
| `id` | `id` | Reddit thing ID: "t3_xxxxx" |
| (missing) | `score` | Not in NanoGPT response. Use `upVotes` or default to 0 |
| (missing) | `num_comments` | Not in NanoGPT response. Default to 0 |

### Timing

- Takes 60-120 seconds per search (Apify is slow)
- Occasionally returns HTTP 504 Gateway Timeout for complex queries
- Retry once on 504

### Cost

~$0.11 per search (deducted from NanoGPT balance)

## TikTok Scraper (`POST /api/v1/tiktok`)

### WORKING: `searchQueries` payload

The TikTok scraper correctly uses `searchQueries` (unlike Reddit):

```json
{
  "searchQueries": ["Raspberry Pi 5"],
  "resultsPerPage": 5,
  "resultLimit": 5,
  "waitForFinishSecs": 120
}
```

Other source types:
- `hashtags` — `["ai", "python"]` (without #)
- `profiles` — `["nba", "cnn"]` (without @)
- `postURLs` — `["https://www.tiktok.com/@user/video/123"]`

### Response shape

Returns a dict with `items` array. Each item has:
- `id`, `createTime`, `createTimeISO`
- `authorMeta` (dict: name, profileId, etc.)
- `diggCount` (likes), `commentCount`, `collectCount`, `shareCount`
- `hashtags` (array of objects)
- `mediaUrls` (array of video URLs)
- `text` or `title` (caption text)

### Key field mapping (NanoGPT -> last30days normalized)

| NanoGPT field | Normalized field | Notes |
|---------------|-----------------|-------|
| `id` | `video_id` | TikTok video ID |
| `createTimeISO` | `date` | ISO date string |
| `diggCount` | `engagement.likes` | Like count |
| `commentCount` | `engagement.comments` | Comment count |
| `shareCount` | `engagement.shares` | Share count |
| `text` / `title` | `caption` | Video caption (may need separate transcript fetch) |
| `authorMeta.name` | `author` | Creator handle |
| `hashtags` | `hashtags` | Array of hashtag objects |

### Cost

~$0.60 per search (deducted from NanoGPT balance)

## Using Reddit/TikTok scrapers from other skills

When integrating NanoGPT Reddit/TikTok scrapers into other skills (e.g.
last30days bridging):

1. Always check for `NANOGPT_API_KEY` in env or `~/.config/nanogpt/.env`
2. Use Bearer auth (not x-api-key - that's only for balance check)
3. For Reddit: use `startUrls` format, NOT `searchTerms`
4. For TikTok: use `searchQueries` format
5. Set `waitForFinishSecs` to 120+ (Apify is slow)
6. Parse the `items` array from the response (not the top-level dict)
7. Handle 504 Gateway Timeout with one retry

## Plugin fix needed

The `nanogpt_reddit_scraper` tool in `nanogpt-tools/__init__.py` needs its
payload builder fixed to use `startUrls` instead of `searchTerms`. The fix:

```python
# Before (broken):
if search_terms:
    payload["searchTerms"] = search_terms

# After (working):
if search_terms:
    import urllib.parse
    encoded = urllib.parse.quote_plus(search_terms[0])
    payload["startUrls"] = [
        {"url": f"https://www.reddit.com/search/?q={encoded}&sort={sort}&t=month&limit={max_items}"}
    ]
```

Until the plugin is fixed, use the API directly via `terminal` + `requests`
or `curl` with the `startUrls` format documented above.
