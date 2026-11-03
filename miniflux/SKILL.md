---
name: miniflux
description: "Interact with a self-hosted Miniflux RSS reader instance via REST API. Use when you need to query RSS feeds, fetch entries, manage categories, or build RSS-driven cron workflows."
---

# Miniflux RSS Reader Integration

Miniflux is a minimalist RSS reader with a clean REST API. Used for centralizing RSS feed aggregation so Hermes cron jobs can query a single source instead of scraping individual sites.

## Credentials

Credentials are stored in Hermes memory. Look for the entry starting with "Miniflux RSS on PikaPods" which contains:
- Base URL (e.g., `https://your-instance.pikapod.net`)
- API endpoint path (e.g., `/v1/`)
- Auth token
- Username

## API Authentication — CRITICAL

**Miniflux uses the `X-Auth-Token` HTTP header, NOT basic auth.**

```bash
# CORRECT
curl -s -H 'X-Auth-Token: TOKEN' 'BASE_URL/v1/feeds'

# WRONG — returns {"error_message":"access unauthorized"}
curl -s -u 'username:token' 'BASE_URL/v1/feeds'
```

The token is an API key generated in Miniflux's Settings → API Keys. It is NOT the user's password.

## Core Endpoints

### List all feeds

```bash
curl -s -H 'X-Auth-Token: TOKEN' 'BASE_URL/v1/feeds'
```

Returns a JSON array of feed objects. Each feed has:
- `id` — numeric feed ID
- `title` — feed name
- `feed_url` — RSS source URL
- `site_url` — website URL
- `category` — object with `id` and `title`
- `checked_at` — last poll timestamp
- `next_check_at` — next scheduled poll

### List categories

```bash
curl -s -H 'X-Auth-Token: TOKEN' 'BASE_URL/v1/categories'
```

### Get entries (articles)

```bash
# Recent entries (paginated)
curl -s -H 'X-Auth-Token: TOKEN' 'BASE_URL/v1/entries?limit=50&order=published_at&direction=desc'

# Entries for a specific feed
curl -s -H 'X-Auth-Token: TOKEN' 'BASE_URL/v1/feeds/FEED_ID/entries?limit=20'

# Search entries
curl -s -H 'X-Auth-Token: TOKEN' 'BASE_URL/v1/entries?search=keyword'

# Entries in a category
curl -s -H 'X-Auth-Token: TOKEN' 'BASE_URL/v1/categories/CAT_ID/entries?limit=20'
```

Entry response includes `total`, `entries` array. Each entry has:
- `id`, `title`, `url`, `content`, `author`
- `feed_id`, `category_id`
- `published_at`, `created_at`
- `status` — "unread", "read", "removed"

### Create a feed

```bash
curl -s -X POST -H 'X-Auth-Token: TOKEN' -H 'Content-Type: application/json' \
  -d '{"feed_url": "https://example.com/rss", "category_id": 1}' \
  'BASE_URL/v1/feeds'
```

### Mark entries as read

```bash
# Mark specific entries
curl -s -X PUT -H 'X-Auth-Token: TOKEN' -H 'Content-Type: application/json' \
  -d '{"entry_ids": [1, 2, 3], "status": "read"}' \
  'BASE_URL/v1/entries'

# Mark all entries in a feed as read
curl -s -X PUT -H 'X-Auth-Token: TOKEN' \
  'BASE_URL/v1/feeds/FEED_ID/mark-all-as-read'
```

## Query Parameters for Entries

- `status` — "unread", "read", "removed"
- `offset` — pagination offset
- `limit` — max entries (default 100)
- `order` — "published_at", "created_at", "id"
- `direction` — "desc" (newest first) or "asc"
- `search` — full-text search
- `category_id` — filter by category
- `feed_id` — filter by feed (use /feeds/FEED_ID/entries endpoint instead)

## Using in Cron Jobs

Miniflux is most useful as a centralized feed source for Hermes cron jobs:

1. **Job search** — Query entries from job board feeds (WWR, Remotive, Jobicy) instead of scraping each site
2. **News digests** — Pull recent entries from tech/AI news feeds
3. **Stock research** — Query finance RSS feeds
4. **Topic monitoring** — Search across all feeds for keywords

### Example: Pull recent unread entries for a digest

```python
import urllib.request, json

base = "https://your-instance.pikapod.net/v1"
token = "TOKEN"

req = urllib.request.Request(
    f"{base}/entries?status=unread&limit=25&order=published_at&direction=desc",
    headers={"X-Auth-Token": token}
)
data = json.loads(urllib.request.urlopen(req).read())
entries = data.get("entries", [])
```

### Handling large feed lists

With 500+ feeds, the `/feeds` response is very large and may contain control characters in feed descriptions. Use Python's `urllib.request` directly rather than piping curl output through shell to avoid JSON parsing issues:

```python
# GOOD — handles large responses and control chars
import urllib.request, json
req = urllib.request.Request(url, headers={"X-Auth-Token": token})
data = json.loads(urllib.request.urlopen(req).read())

# BAD — large response with control chars breaks json.loads in shell pipe
# curl -s ... | python3 -c "import json,sys; json.loads(sys.stdin.read())"
```

## Pitfalls

- **Auth is header-based, not basic auth.** Using `-u user:token` will return `{"error_message":"access unauthorized"}`. Must use `X-Auth-Token` header.
- **Large feed lists (500+) produce huge JSON responses** that can break shell JSON parsing due to control characters in feed descriptions. Use Python `urllib.request` directly.
- **Categories are flat** — no nesting. A feed belongs to exactly one category.
- **PikaPods instances** may have cold-start delays if idle; first API call might be slow.
- The `content` field in entries contains full HTML — strip tags if you need plain text for summaries.
