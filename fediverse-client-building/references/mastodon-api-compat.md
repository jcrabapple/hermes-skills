# Mastodon-API compatibility notes (client author's view)

Condensed from building a client against GoToSocial v0.22.x. Everything here is about
CONSUMING the API; instance operations live in the `gotosocial-admin` skill.

## Auth

- **No `password` grant on GTS** — returns `unsupported_grant_type`. Clients must do
  `authorization_code` with dynamic app registration at runtime (`POST /api/v1/apps`),
  then send the user to the instance's own `/oauth/authorize` page. The instance renders
  consent; the client only ever receives a token.
- `POST /api/v1/apps` with `redirect_uris` as a **string** on GTS (an array is rejected).
- Store app credentials + token + instance host in `localStorage`, one record per host, so
  one build serves any instance and multiple accounts can coexist.
- Tokens don't expire by default. On 401, re-run the flow instead of stranding the user in
  a shell with no way forward.
- There is no `DELETE /api/v1/apps/{id}` the client can call; test registrations persist.

## IDs and paging

- **GTS IDs are ULIDs** (26-char base32, e.g. `01J8Z4K9…`). Mastodon IDs are numeric
  strings. Treat every `id` as opaque: string-or-number, non-empty, never parsed.
- Paging uses `max_id` (older) and `min_id` (newer) with `limit`; `Link` headers are
  `rel="next"` / `rel="prev"`. A numeric-only parse of that header is the classic silent
  paging break.
- Paging state belongs in the store, not the view, so "load older" works on every timeline
  (home, local, federated, tag, list) without per-view code.

## Query params

- Array params are repeated keys: `?id[]=a&id[]=b` (relationships, `exclude_types[]`,
  `media_ids[]`). Comma-joining silently yields empty results.
- Booleans go as `true` / `false` strings; omitted params must be omitted, not sent empty.
- Encode every user-supplied value (`q`, tag names, `type`) — hashtag queries break on `#`
  and on punctuation-heavy names.

## Capabilities — read, never hardcode

From `GET /api/v1/instance`: `configuration.statuses.max_characters`,
`max_media_attachments`, `characters_reserved_per_url`, `polls.max_options`,
`polls.max_characters_per_option`, `media_attachments.supported_mime_types`. Drive the
composer entirely from these values; a hardcoded character cap is wrong the moment instance
config changes.

## Mutation responses: wrappers vs originals

Status actions do not all return the status you acted on. Verified shapes on GTS v0.22.x:

| Call | Response |
|------|----------|
| `POST /api/v1/statuses/{id}/reblog` | **Boost wrapper**: `account` = booster (the authenticated user), `content` empty, `reblog` = the original status with `reblogged: true` |
| `POST /api/v1/statuses/{id}/unreblog` | The original status, unwrapped, `reblogged: false` |
| `POST /api/v1/statuses/{id}/favourite` / `unfavourite` / `bookmark` / `unbookmark` | The status itself |

The wrapper is returned for **local and remote targets alike**, and the nested `reblog` is
populated — but a client must not depend on that: unwrap defensively as `res.reblog ?? res`
and fall back to flipping `reblogged` / `reblogs_count` on the status you already hold.

Why it matters visually: a timeline card renders one level — `outer` for the boost-by line,
`outer.reblog ?? outer` for the body. If a wrapper lands in the *inner* slot (which happens
whenever you boost a post inside someone else's boost — i.e. most of a home timeline), the
booster's identity renders where the post was and the body goes blank. The post appears to
be deleted and replaced by the acting account's name and avatar, with no error anywhere in
the console.

Normalize inside the action functions (`toggleBoost`, `toggleFav`, …) so they always hand
`onUpdated` an original-shaped status. Views then never branch on response shape, and the
timeline update stays a pure in-place merge (`boosted ? { ...outer, reblog: fresh } : fresh`).

Live probe before trusting any assumption here:

```js
const s = JSON.parse(localStorage.getItem('<app>.sessions'))[0];
const H = { Authorization: 'Bearer ' + s.token };
const res = await fetch(`${s.base}/api/v1/statuses/${id}/reblog`, { method: 'POST', headers: H });
const body = await res.json();
console.log(body.account.acct, JSON.stringify(body.content), !!body.reblog);
await fetch(`${s.base}/api/v1/statuses/${id}/unreblog`, { method: 'POST', headers: H }); // undo
```

## Custom emoji

- `GET /api/v1/custom_emojis` **requires an Authorization header on GTS** (Mastodon serves
  it publicly); unauthenticated calls 401 rather than degrading.
- It returns `[]` when the instance has uploaded no custom emoji. That is a valid answer,
  not an error — every post's own `emojis` array is what actually tells you which shortcodes
  need rendering.
- Consequence for the composer: an emoji picker built only on this endpoint is empty on a
  fresh instance. Ship a built-in unicode set (categories + name search, inserting the
  literal character) and add the server's custom emoji as an extra section when the array is
  non-empty.
- Custom emoji render as `<img>` from their `url`; unicode ones render as text. The button
  template has to carry both.

## Search

`GET /api/v2/search?q=<encoded>&resolve=false&type=` returns
`{ accounts: [], statuses: [], hashtags: [] }`.

- **Status search is interaction-scoped, not full-text over the network.** It covers the
  statuses the authenticated account authored or interacted with; a common keyword like
  "linux" legitimately comes back with `statuses: []` while `accounts` is full (20 on a small
  instance) and `hashtags` may be empty. Never treat an empty `statuses` array as an error or
  a failed request, and never present Posts as the only result surface — a user searching a
  topic wants People and Hashtags, and those are the arrays that carry data.
- Hashtag matches come back as tag entities, not statuses; render them as a separate tab and
  let a click open the tag timeline.
- URL detection is worth doing client-side: if the query parses as a status or profile URL,
  resolve it (`resolve=true`) and navigate straight to the target view instead of showing a
  result list for a URL.
- Search is a cold-warm endpoint (below): first query after idle ~19s, warm ~2.7s. Give it
  its own timeout budget, well above the client's default leash.

## Server-side performance characteristics

- **Cold federated public timeline:** with a large known-instances table (thousands of
  domains), the first query has taken ~85s–2m while every subsequent query is ~0.1s. That is
  query warm-up, not a client bug and not a CORS problem. Give the request its own long
  timeout and surface an honest loading hint.
- **Cold search:** first `/api/v2/search` after an idle period has taken ~19s on the same
  instance where the next query returns in ~2.7s — the same warm-up class as the federated
  timeline, and the usual explanation for a user reporting that search "failed" or "aborted"
  while it worked fine minutes earlier. Budget for it per-endpoint rather than assuming the
  timeline holds the only slow query on the instance.
- Slow requests can outlive a naive client abort, so a "failed" fetch may still appear in
  the instance logs as a 200 written tens of seconds later — check the logs before debugging
  the client.
- Media and avatar URLs come back absolute; drive them from the payload rather than
  building host paths.

## Verify CORS before choosing an architecture

```bash
curl -sI https://<instance>/api/v1/instance | grep -i access-control
```

`Access-Control-Allow-Origin: *` means a standalone SPA on its own subdomain can talk to
the instance directly — no proxy, no server component, instance upgrade path untouched.
