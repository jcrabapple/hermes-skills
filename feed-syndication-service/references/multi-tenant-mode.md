# Multi-Tenant Hosted Mode (FEEDCHO_MODE=multi)

Session learnings from the FeedEcho hosted-mode port (Tasks 6-10, v1.12.0).
The single-tenant codebase was extended with accounts, sessions, Postgres,
and per-user scoping rather than forked. Companion to `ci-test-matrix.md`
(markers + PG dialect layer).

## Data model additions

- `accounts` table: scrypt password hashes, email normalization
  (lowercase/trim), 14-day trial marker on register.
- `oauth_states` gains a `user_id` column via `_add_column_if_missing`
  (idempotent migration).
- settings table gets composite PK `(user_id, key)` — two tenants can hold
  the same key with distinct values.
- Sessions: HMAC-signed 30-day cookies; per-IP login throttling in memory.

## Scoping rules (the core invariant)

- Every read of a user-owned row filters by `user_id`; listings join the
  owner column. Defense-in-depth: joins in listing queries ALSO scope
  (`AND e.user_id = ?`) even when the primary key is tenant-unique, so a
  cross-tenant FK reference can't leak rows.
- Soft-deleted rows excluded with `deleted_at IS NULL` AND owner filter.
- **Settings reads resolve the owner first**: an `_echo_owner(echo_id)`
  helper looks up the echo's user; every settings read site then passes
  `user_id` explicitly. Any code path that reads global settings for a
  feed/echo (scheduler tick, notify, email sender, alt-text generation,
  failure/success recording) must thread `user_id` through — a bare
  `get_setting(key)` call in a multi-tenant path is a cross-tenant config
  bleed bug. Missing echo rows must NOT fall back to a default tenant (e.g.
  tenant 1) — log and skip instead.
- **Config reads are per-request, not import-time**: middleware/guards that
  `from settings import AUTH_TOKEN as _AUTH_TOKEN` freeze the value at
  import; tests that monkeypatch `settings.X` then get unexpected 401s, and
  mid-process env re-exports silently change behavior. Read
  `settings.X` inside the request path (same pattern as `settings.MULTI`).

## Auth specifics

- Login: in-memory per-IP throttling; **dummy-hash timing equalization**
  when the account doesn't exist (same scrypt work as a real verify so
  timing can't leak account existence); clear the failed-attempt counter on
  success.
- Trusted-proxy handling: read X-Forwarded-For only from addresses in
  TRUSTED_PROXIES.
- OAuth binding: state rows get `user_id NOT NULL`; defense-in-depth join
  scoping in the callback.

## Scheduler / notify isolation (Task 9)

- Digest query joins echoes and selects `e.user_id` so per-owner settings
  resolve correctly.
- `max_attempts()`, `_drip_rate`, retry backoff, failure alerts, SMTP,
  alt-text — every global-settings read site resolved the tenant via the
  owner helper. Watch for MULTIPLE call sites of a shared helper: a patch
  with a non-unique old_string fixes only the first match (patch tool
  reports "2 matches" when it refuses; grep the file to catch the rest).
- **Malformed interval fallback**: an unparseable `check_interval` falls
  back to 15 min and logs — it must NOT mark the feed due every scheduler
  cycle (hot loop) nor silently disable the feed.
- SQLite-only expressions swept from the shared query layer:
  `datetime('now', '-60 minutes')` → Python-computed value passed as a
  parameter. `||` and `REPLACE()` are valid on both dialects — leave them.

## UI gating (Task 10)

- `render()` injects a `MULTI` flag into every page; multi-mode chrome
  (account email + logout, trial banner) renders only when set.
- Test endpoints (e.g. test email / alt-text) read the session user and
  pass it through instead of using a global.

## OAuth flow test wiring (starlette + httpx)

- starlette percent-encodes the `|` separator when building the `Location`
  redirect header for `/oauth/authorize`. Tests must
  `urllib.parse.unquote()` the Location value before asserting on the state
  roundtrip — production Mastodon echoes the state back through a decoded
  query string, so the test must model that.
- Pass `follow_redirects=False` on httpx test clients: the default follows
  the 303 to the account-list page and assertions run against the wrong
  page.
- Mock the remote Mastodon instance for e2e tests; the first OAuth test
  should not hit the real network.

## Regression tests that earned their keep

- Cross-tenant 404 on direct id access (tenant A fetches tenant B's feed).
- Settings isolation: two tenants, same key, distinct values survive.
- Stale-echo owner fallback: missing echo row must not resolve to tenant 1.
- Per-user scheduler config isolation (Task 9 proof).
- Login timing equalization smoke test (dummy hash path runs).
