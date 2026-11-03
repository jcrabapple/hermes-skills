# GPT-5.6 Terra Pro Code Review Findings — FeedEcho v1.1.0

Summary of key security, concurrency, and architecture findings from the automated code review of FeedEcho (FastAPI + SQLite + APScheduler syndication service).

## 1. SSRF & Network Security

### Redirect Bypass (Critical)
- **Vulnerability**: Initial feed URL is validated via `validate_feed_url(url)`, but `httpx.Client(follow_redirects=True)` follows redirects automatically.
- **Exploit**: Host a public feed endpoint that returns `302 Found` with `Location: http://169.254.169.254/latest/meta-data/`.
- **Fix**: Disable automatic redirects (`follow_redirects=False`). Validate scheme, hostname, and IP resolution on every redirect hop before making the next request.

### Unauthenticated OAuth SSRF Primitive (Critical)
- **Vulnerability**: `/oauth/connect` accepted an arbitrary `instance` parameter and was included in `_AUTH_EXEMPT_PATHS`.
- **Exploit**: Unauthenticated requests to `/oauth/connect?instance=http://127.0.0.1:8000` induce server-side POST requests (`POST /api/v1/apps`) to internal services.
- **Fix**: Remove `/oauth/connect` from auth-exempt paths. Only `/oauth/callback` needs public reachability for Mastodon redirects.

## 2. OAuth & Session Security (High)

### Replayable, Unbound OAuth State (High)
- **Vulnerability**: HMAC state tokens were generated with `hexdigest()[:16]` (truncated to 64 bits), had no expiration, were not stored server-side, and were not bound to the browser session.
- **Exploit**: Attacker captures a valid `state` parameter or pre-generates one and uses it in a CSRF attack to trick a user into linking an attacker-controlled account.
- **Fix**: Store state nonces server-side in `oauth_states` table with 10-minute TTL, single-use `consumed_at` flag, and session-binding hash. Set a browser session cookie (`feedecho_oauth_session`) during `/oauth/connect` and verify it in `/oauth/callback`.

## 3. Concurrency & Race Conditions (High)

### Duplicate-Post Race Condition (High)
- **Vulnerability**: Multiple workers or overlapping cron ticks checking the same feed simultaneously could process and post the same feed item multiple times.
- **Fix**: Enforce atomic pending-row claims using `INSERT INTO posted_items ... ON CONFLICT DO UPDATE` with conditional `WHERE` status checks, and acquire an atomic per-feed lease lock (`feeds.lease_token`) with a short expiration before processing any feed.

## 4. Cursor Advancement & Retry Logic

### Failed Item Cursor Leak (High)
- **Vulnerability**: In `scheduler.py`, `cursor_id` was updated for each successful item in a loop over `new_items`. If item A failed but item B succeeded, `cursor_id` was set to B, permanently skipping A on subsequent polls.
- **Fix**: Break processing or halt cursor advancement at the first failed item:
  ```python
  for item in new_items:
      all_succeeded = all(process_echo(echo, item) for echo in echoes)
      if not all_succeeded:
          break  # Do not advance cursor past a failed item
      cursor_id = item["id"]
  ```

## 5. SQLite & Async Patterns

### `INSERT OR REPLACE` Foreign Key Breakdown (Medium)
- **Vulnerability**: `INSERT OR REPLACE INTO accounts` in SQLite executes a `DELETE` followed by an `INSERT`. This generates a new autoincrementing `id`, breaking polymorphic references in `echoes.destination_id`.
- **Fix**: Use `ON CONFLICT (instance, username) DO UPDATE SET access_token = excluded.access_token` on a unique index.

### `sqlite3.connect` Context Manager Connection Leaks (Medium)
- **Vulnerability**: `with sqlite3.connect(...) as conn:` manages *transactions* (commit/rollback), NOT the connection lifecycle. Connections remain open until GC.
- **Fix**: Wrap in an explicit generator/context manager with `finally: conn.close()`.

### Async Event Loop Blocking (Medium)
- **Vulnerability**: Declaring FastAPI routes as `async def` while invoking blocking synchronous functions (`httpx.Client`, `sqlite3`, `smtplib`) blocks the asyncio event loop.
- **Fix**: Use standard synchronous `def` route handlers (FastAPI automatically runs them in a threadpool) or wrap synchronous calls in `anyio.to_thread.run_sync()`.

