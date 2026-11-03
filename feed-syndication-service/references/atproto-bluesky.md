# Bluesky / AT Protocol Integration Notes

Session detail from adding Bluesky as a third destination type to FeedEcho
(~/projects/feedecho, a feed-syndication-service app). All 197 tests passed
(36 new) and the live systemd service was verified end-to-end. Mirrors the
Mastodon OAuth section of the umbrella SKILL.md.

## Why app passwords instead of AT Protocol OAuth

Bluesky supports a full OAuth flow (DPoP + PAR + client metadata), but for a
server-side cross-poster a single app password is simpler and matches the
threat model: the password only authorizes app-level actions, is revocable
individually in Bluesky settings, and never exposes the account password.
Connect flow:

1. User creates an app password in Bluesky settings.
2. POST `/xrpc/com.atproto.server.createSession` with
   `{"identifier": handle, "password": app_password}`.
3. Returns `accessJwt`, `refreshJwt`, `did`, `handle`, `didDoc`.

## Identity resolution

- `normalize_handle`: strip leading `@`, lowercase, ensure a `.` is present.
- `resolveHandle`: GET
  `https://public.api.bsky.app/xrpc/com.atproto.identity.resolveHandle?handle=<h>`
  → `{"did": "did:plc:..."}`. The same XRPC works against `https://bsky.social`.
- PDS discovery: GET `https://plc.directory/<did>` →
  `{"service": [{"id": "#atproto_pds", "type": "AtprotoPersonalDataServer",
  "endpoint": "https://..."}]}`. Fall back to `https://bsky.social` when the
  DID doc lacks a service entry.
- **SSRF**: run the same private-IP/scheme validation used for feed URLs on
  the resolved PDS endpoint before any post — custom PDS endpoints are
  attacker-influenced.

## Sessions

- Cache `access_jwt`, `refresh_jwt`, `session_expires_at` on the account row.
- On an `ExpiredToken` error response: POST `/xrpc/com.atproto.server.refreshSession`
  with `Authorization: Bearer <refreshJwt>` → new pair; retry the
  createRecord once. Do not fail the echo on a stale token — re-auth
  transparently.
- Live check: resolveHandle + PLC discovery for `bsky.app` →
  `did:plc:z72i7hdynmk6r22z27h6tvur`, PDS
  `https://puffball.us-east.host.bsky.network`.

## Posting with link facets

- POST `/xrpc/com.atproto.repo.createRecord`:
  ```json
  {"repo": "<did>", "collection": "app.bsky.feed.post",
   "record": {"$type": "app.bsky.feed.post", "text": "...",
              "createdAt": "ISO-8601-UTC",
              "facets": [{"index": {"byteStart": 9, "byteEnd": 25},
                          "features": [{"$type": "app.bsky.richtext.facet#link",
                                        "uri": "https://..."}]}]}}
  ```
- **Byte offsets**: `index.byteStart/byteEnd` are byte offsets into the
  UTF-8 encoding of `text`, NOT character indices. Verified example:
  `"👍 see https://bsky.app"` → byteStart 9 = 4 (👍) + 5 (" see ").
  Character indexing would give 7 — wrong. Scan with
  `len(segment.encode('utf-8'))`.
- Truncation must not split a URL mid-string, or the facet index points
  outside the text and the post fails validation.

## Grapheme truncation (300 grapheme limit)

- The post limit is 300 graphemes (what a user perceives), not 300 code points.
- First attempt used a per-code-point splitter and broke ZWJ sequences,
  producing broken emoji. The working splitter iterates combining marks +
  ZWJ + regional-indicator runs as a single grapheme (UAX #29 subset).
- Verified: `truncate_graphemes("👍" * 400, 300)` returns exactly 300
  graphemes.

## Image embeds

- POST `/xrpc/com.atproto.repo.uploadBlob` (multipart field `image`) →
  `{"blob": {"$type": "blob", "ref": {"$link": "..."}, "mimeType": "...", "size": N}}`.
- Record embed:
  `"embed": {"$type": "app.bsky.embed.images",
  "images": [{"image": {"blob": ...}, "alt": "..."}]}`.
- Cap 1 MB; allowlist jpeg/png/webp/gif. Bluesky REJECTS avif — skip avif
  gracefully. The allowlist differs from Mastodon, which accepts avif.

## Platform-only fields

CW / visibility (`spoiler_text`, `sensitive`, `visibility`) are Mastodon-only.
When dispatching an echo that has a CW to Bluesky, post the plain text and
ignore the CW — do not error.

## Expanding a multi-destination cross-poster (test-side pitfalls hit this session)

- `_get_all_accounts()` grew from 2-tuple to 3-tuple (mastodon, email,
  bluesky); every unpacking site
  (`mastodon_accounts, email_accounts, bluesky_accounts = _get_all_accounts()`)
  must be updated — grep the helper name to find all sites (routes,
  dashboard, echoes, history).
- Dispatch tests hit the real network when `create_session` is not stubbed —
  mock the session/API client at the boundary in every dispatch test.
- Session-cache tests must INSERT the account row before exercising session
  logic; skipping setup fails with missing-row errors that look like logic
  bugs.
- `sqlite3.Row` raises `IndexError` (not KeyError) for columns absent from
  the query's SELECT list — select every column the test asserts on.
- Referential-integrity test sequencing: create the echo, then DELETE the
  account, so the echo references a missing account. Deleting then
  re-inserting the account never exercises the missing-account path.
- Static asset version bump in base.html is required whenever app.js changes
  (existing skill rule) — new UI functions silently fail with a stale
  browser cache.

## Live verification recipe (no real account needed)

```bash
# identity resolution + PDS discovery against the real API
curl -s 'https://public.api.bsky.app/xrpc/com.atproto.identity.resolveHandle?handle=bsky.app'
curl -s 'https://plc.directory/did:plc:z72i7hdynmk6r22z27h6tvur' | \
  python3 -c 'import json,sys; d=json.load(sys.stdin); print([s["endpoint"] for s in d.get("service",[])])'

# API error paths via the app routes (expect "Could not resolve handle" alert)
curl -s -H "X-Auth-Token: $TOKEN" -X POST http://localhost:8453/api/bluesky-accounts \
  -d "name=Test&handle=definitely-not-a-real-handle-zzz.bsky.social&app_password=abcd-efgh-ijkl-mnop"
# malformed handle → validation error banner
```

`bsky.app` is a known-good live handle; `definitely-not-a-real-handle-zzz.bsky.social`
is a reliable negative.
