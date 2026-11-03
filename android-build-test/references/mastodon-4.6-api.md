# Mastodon 4.6 API Quirks (Collections / FEP-7aa9)

Reference for integrating with the Mastodon 4.6 Collections API. Discovered
during Android client development against DMV.community (Mastodon 4.6.0).

## Endpoint Routes

| Operation | Method | Route | Notes |
|-----------|--------|-------|-------|
| List account collections | GET | `/api/v1/accounts/:id/collections` | Index is nested under accounts, NOT `/api/v1/collections` |
| Get single collection | GET | `/api/v1/collections/:id` | Returns wrapped response |
| Create collection | POST | `/api/v1/collections` | |
| Update collection | PATCH | `/api/v1/collections/:id` | |
| Delete collection | DELETE | `/api/v1/collections/:id` | |
| Add items | POST | `/api/v1/collections/:id/items` | |
| Remove item | DELETE | `/api/v1/collections/:id/items/:item_id` | |
| Revoke membership | POST | `/api/v1/collections/:id/items/:item_id/revoke` | |
| Account in collections | GET | `/api/v1/accounts/:id/in_collections` | |

**Critical:** There is NO `GET /api/v1/collections` (top-level index). The
index route is `GET /api/v1/accounts/:account_id/collections`. See
`config/routes/api.rb` lines 227-228 and 337-338 in the Mastodon source.

## Response Wrapping (adapter: :json)

The Collections controller uses `adapter: :json` which wraps responses:

```
# Index: GET /api/v1/accounts/:id/collections
{"collections": [{...}, {...}]}

# Show: GET /api/v1/collections/:id
{"collection": {...}, "accounts": [...]}

# Create/Update: POST/PATCH /api/v1/collections
{"collection": {...}}  (single object, no accounts key)
```

This is different from most other Mastodon API endpoints (followers, following,
lists) which return bare JSON arrays. Your deserialization code needs wrapper
classes, not `TypeToken<List<T>>`.

## Field Name Mapping

The Collection serializer (`REST::CollectionSerializer`) uses these names:

| API field (JSON) | Model field (Java) | Type | Notes |
|------------------|-------------------|------|-------|
| `id` | `id` | String | |
| `uri` | `uri` | String | ActivityPub URI |
| `name` | `name` | String | **NOT `title`** |
| `description` | `description` | String | |
| `language` | `language` | String | ISO 639-1 |
| `account_id` | `accountId` | String | Owner's account ID |
| `local` | `local` | boolean | |
| `sensitive` | `sensitive` | boolean | |
| `discoverable` | `discoverable` | boolean | |
| `url` | `url` | String | Public shareable URL |
| `item_count` | `itemCount` | int | **NOT `accountsCount`** |
| `created_at` | `createdAt` | Instant | |
| `updated_at` | `updatedAt` | Instant | |
| `tag` | `tag` | Hashtag | nullable |
| `items` | (not in list model) | CollectionItem[] | Only in list response |

## Request Body Fields

Create/Update use these field names (with Gson `LOWER_CASE_WITH_UNDERSCORES`):

```json
{
  "name": "Collection name",
  "description": "optional description",
  "language": "en",
  "tag_name": "hashtag-without-hash"
}
```

**NOT** `title` or `tag`. The `tag_name` field is a string (hashtag name
without leading #), not an object.

## Show vs List Response

- **List** (`GET /api/v1/accounts/:id/collections`): Returns `{"collections": [...]}`
  with `items` array (CollectionItem objects with `id`, `state`, `created_at`,
  `account_id`). No `accounts` array.

- **Show** (`GET /api/v1/collections/:id`): Returns `{"collection": {...}, "accounts": [...]}`
  where `accounts` is the full Account objects for all members. The `collection`
  object itself does NOT contain `accounts` — they're at the top level.

## Session ID vs Account ID

In Mastodon Android client fragments, `accountID` is commonly a **session ID**
like `109423669136029020@your-instance.example`. The API endpoints need the raw
**Mastodon account ID** like `109423669136029020`.

Get the raw ID via:
```java
AccountSessionManager.get(accountID).self.id
```

## OAuth App Registration

`POST /api/v1/apps` is idempotent by `client_name`. If an app with the same
name already exists, the server returns the existing registration WITHOUT
updating `redirect_uris`. To change the redirect URI:
1. Change the `client_name` (e.g. "Client" → "Client-Debug")
2. The server creates a new app with the new redirect URI

## Verification

Always verify the actual API response format with curl before writing
deserialization code:
```bash
curl -s "https://instance/api/v1/accounts/:id/collections" \
  -H "Accept: application/json" | python3 -m json.tool
```

## Source

- Mastodon 4.6.0 source: `config/routes/api.rb`, `app/controllers/api/v1/collections_controller.rb`
- Serializers: `app/serializers/rest/collection_serializer.rb`, `app/serializers/rest/collection_with_accounts_serializer.rb`
- Tests: `spec/requests/api/v1/collections_spec.rb`
