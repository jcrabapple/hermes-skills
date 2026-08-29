# Mastodon OAuth2 + Collections API Reference

Condensed from docs.joinmastodon.org for the Mastodon Collections Directory project.

## OAuth2 Flow (with PKCE)

### 1. Register App (once per instance, cache the credentials)
```
POST https://{instance}/api/v1/apps
Content-Type: application/json

{
  "client_name": "Your App Name",
  "redirect_uris": "https://yourapp.com/auth/callback",
  "scopes": "read:accounts read:collections",
  "website": "https://yourapp.com"
}
```
Returns: `client_id`, `client_secret`, `redirect_uri`, `vapid_key`

### 2. Authorize (redirect user's browser)
```
GET https://{instance}/oauth/authorize?
  response_type=code
  &client_id={client_id}
  &redirect_uri={redirect_uri}
  &scope=read:accounts read:collections
  &state={random_hex}
  &code_challenge={sha256(code_verifier)_base64url}
  &code_challenge_method=S256
```
User authorizes -> redirected back with `?code={auth_code}&state={state}`

### 3. Exchange Code for Token
```
POST https://{instance}/oauth/token
Content-Type: application/json

{
  "grant_type": "authorization_code",
  "code": "{auth_code}",
  "client_id": "{client_id}",
  "client_secret": "{client_secret}",
  "redirect_uri": "{redirect_uri}",
  "code_verifier": "{code_verifier}",
  "scope": "read:accounts read:collections"
}
```
Returns: `access_token`, `token_type: "Bearer"`, `scope`, `created_at`

### 4. Verify Credentials (get user profile)
```
GET https://{instance}/api/v1/accounts/verify_credentials
Authorization: Bearer {access_token}
```
Returns: Account entity with `id`, `username`, `acct`, `display_name`, `avatar`, `url`

### 5. Revoke Token (logout)
```
POST https://{instance}/oauth/revoke
Content-Type: application/json

{
  "client_id": "{client_id}",
  "client_secret": "{client_secret}",
  "token": "{access_token}"
}
```

## Collections API (Mastodon 4.6+)

### Get a single collection
```
GET https://{instance}/api/v1/collections/{id}
```
Returns: `{ collection: {...}, accounts: [...] }`

Collection object: `id`, `account_id`, `uri`, `url`, `name`, `description`, `language`, `local`, `sensitive`, `discoverable`, `tag.name`, `item_count`, `items`, `created_at`, `updated_at`

### Get all collections from an account
```
GET https://{instance}/api/v1/accounts/{account_id}/collections?limit=80
Authorization: Bearer {access_token}   (required to see own non-discoverable collections)
```
Returns: `{ collections: [...] }` (WITHOUT account objects — just collections)
Pagination: `limit` (default 40, max 80), `offset` (default 0)

### Get collections an account is featured in
```
GET https://{instance}/api/v1/accounts/{account_id}/in_collections
Authorization: Bearer {access_token}   (no public access)
```

## OAuth Scopes

| Scope | Grants |
|-------|--------|
| `profile` (4.3+) | Only `verify_credentials` + `userinfo` |
| `read` | All read scopes (read:accounts, read:collections, etc.) |
| `read:accounts` | Read accounts |
| `read:collections` | Read collections |
| `write:collections` | Create/update/delete collections, add/remove items |

Granular scopes preferred. `read` is hierarchical (includes all sub-scopes).

## Key Notes

- `scope` (OAuth params) vs `scopes` (API params) — standard OAuth uses `scope`, Mastodon's own API uses `scopes`
- App registration `scopes` must include all scopes you'll request during authorization
- PKCE: `code_challenge = base64url(sha256(code_verifier))`, method must be `S256`
- Collection URLs follow pattern: `https://{domain}/collections/{id}` (user-facing) or `https://{domain}/ap/users/{id}/collections/{id}` (ActivityPub URI)
- `discoverable: false` collections only visible to the owner when authenticated
