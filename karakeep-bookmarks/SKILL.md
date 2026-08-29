---
name: karakeep-bookmarks
category: productivity
description: Interact with Karakeep (Hoarder) self-hosted bookmarks via REST API - search, list, add, and manage bookmarks when MCP tools are unavailable
version: 1.0.0
---

# Karakeep Bookmarks Skill

Interact with your self-hosted Karakeep (Hoarder) bookmark service via the REST API. Use this when MCP tools are unavailable or for direct API access.

## When to Use

- MCP server tools not working or not discovered
- Need direct API access for scripting
- Debugging Karakeep connectivity issues
- Batch operations on bookmarks

## API Endpoint Pattern

Base URL: `https://<YOUR_KARAKEEP_SERVER>/api/v1`

All endpoints require Bearer token authentication:
```
Authorization: Bearer <API_KEY>
```

## Common Operations

### List All Bookmarks

```bash
curl -s "https://<SERVER>/api/v1/bookmarks" \
  -H "Authorization: Bearer <API_KEY>"
```

Returns paginated results with `nextCursor` for pagination.

### Search Bookmarks

```bash
curl -s -X POST "https://<SERVER>/api/v1/bookmarks/search" \
  -H "Authorization: Bearer <API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{"query": "search term"}'
```

Full-text search across titles, content, descriptions, and notes.

### Get Single Bookmark

```bash
curl -s "https://<SERVER>/api/v1/bookmarks/<BOOKMARK_ID>" \
  -H "Authorization: Bearer <API_KEY>"
```

### Add URL Bookmark

```bash
curl -s -X POST "https://<SERVER>/api/v1/bookmarks" \
  -H "Authorization: Bearer <API_KEY>" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

### Delete Bookmark

```bash
curl -s -X DELETE "https://<SERVER>/api/v1/bookmarks/<BOOKMARK_ID>" \
  -H "Authorization: Bearer <API_KEY>"
```

### List Tags

```bash
curl -s "https://<SERVER>/api/v1/tags" \
  -H "Authorization: Bearer <API_KEY>"
```

## Python Function Pattern

```python
from hermes_tools import terminal
import json

def karakeep_list_bookmarks(server_url, api_key, limit=20):
    result = terminal(
        f'curl -s "{server_url}/api/v1/bookmarks?limit={limit}" '
        f'-H "Authorization: Bearer {api_key}"'
    )
    return json.loads(result['output'])

def karakeep_search(server_url, api_key, query):
    result = terminal(
        f'curl -s -X POST "{server_url}/api/v1/bookmarks/search" '
        f'-H "Authorization: Bearer {api_key}" '
        f'-H "Content-Type: application/json" '
        f'-d \'{{"query": "{query}"}}\''
    )
    return json.loads(result['output'])
```

## Response Format

Bookmarks response includes:
- `id` - unique bookmark identifier
- `createdAt`, `modifiedAt` - timestamps
- `title` - bookmark title (may be null)
- `archived`, `favourited` - boolean flags
- `taggingStatus`, `summarizationStatus` - AI processing status
- `summary` - AI-generated summary
- `tags` - array of tag objects with `id`, `name`, `attachedBy`
- `content` - object with `type`, `url`, `title`, `description`, `imageUrl`
- `assets` - screenshots, archives, etc.

## Authentication

Get your API key from Karakeep web UI:
1. Log in to your Karakeep instance
2. Navigate to Settings then API Keys
3. Create new key
4. Copy the key (starts with `ak2_`)

## Troubleshooting

### 404 Not Found
- Verify API endpoint path (should be `/api/v1/bookmarks`)
- Check server URL is correct (no trailing slash before /api)

### 401 Unauthorized
- API key is invalid or expired
- Regenerate API key in settings

### MCP Tools Not Available
- Check configuration file has mcp_servers configured
- Restart Hermes Agent after config changes
- Verify mcp package is installed
- Check server is reachable with curl head request

## Tips

- Use jq to format output
- Bookmarks are paginated - use nextCursor for large collections
- AI tagging and summarization runs async - check status for completion
- Search is full-text across all content fields