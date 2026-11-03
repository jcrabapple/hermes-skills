---
name: feed-syndication-service
description: Build RSS/Atom/JSON feed cross-posting services.
---

# Feed Syndication & Cross-Posting Services

Guidelines, edge cases, and best practices for building self-hosted feed aggregation, syndication, and cross-posting tools (e.g. RSS/Atom/JSON feed to Mastodon, Bluesky, matrix, or webhook targets).

Rendering feed content into a static published page instead of posting it (newspaper layout, digest site, tap-to-read popups) is a different shape with its own pitfalls: see the `rss-to-static-site` skill.

## Feed Parsing & Normalization

1. **Feed Format Quirks**:
   - **RSS 2.0**: Items in `<item>`, published date in `pubDate`, ID in `<guid>`.
   - **Atom 1.0**: Entries in `<entry>`, published date in `published` or `updated`, ID in `<id>`.
   - **JSON Feed 1.1**: Top-level is `title` (not `feed.title`), items in `items` array, ID in `id`. Authors can be an object or array of objects (`authors: [{name: ...}]`).

2. **Date Parsing**:
   - Do NOT rely on raw date string matching due to RFC 822 vs RFC 3339 differences.
   - Use `feedparser`'s `published_parsed` / `updated_parsed` struct_time attributes, converting to UTC timestamps/ISOs via `calendar.timegm()`.

3. **Item Identity & Deduplication**:
   - Primary ID: `item.guid` or `item.id`. Fallback: `item.link`.
   - Fallback Synthesis: If an item lacks both GUID/ID and Link, synthesize a deterministic hash (e.g., `SHA256(title + content + published_date)`). Never leave item ID null or empty.

4. **Body vs Summary Fields (WordPress feeds)**:
   - `<content:encoded>` maps to feedparser's `entry.content`; plain `<description>` maps to `entry.summary`. WordPress feeds WITHOUT a full-text/content plugin ship the ENTIRE article HTML in `<description>` only, so `entry.content` is absent.
   - A pipeline that extracts the article body from `entry.content` alone silently produces empty/blank text for these feeds (symptom: reader renders a flat one-block article with no paragraph/heading/list structure). Fix: `display_html = content_html or summary` before HTML-to-text conversion.
   - `html_to_text(summary)` preserves paragraph/heading/list structure fine — the failure mode is the empty string, not messy output. Pin with a unit test that parses an entry with a summary but no content key.

5. **Formatting & Media for Microblogging**:
   - Feed items frequently contain HTML (`<p>`, `<a>`, `<script>`). Microblogs expect plain text.
   - Safely strip HTML tags (e.g. `BeautifulSoup(html, "html.parser")`), extract links if desired, decode HTML entities (`&amp;` → `&`, `&#8217;` → `’`), and truncate to platform limits (e.g. 500 chars for Mastodon).
   - **Content Warnings (Spoiler Text)**: Support optional per-echo content warning (CW) text. When provided, pass as `spoiler_text` in Mastodon payload and automatically set `sensitive=True`. Strip leading/trailing whitespace in both form handlers and scheduler before dispatch. Include `maxlength="500"` on input fields for defense-in-depth against overly long values.
   - **First Image Extraction & Attachment**:
     - Extraction priority (RSS/Atom): `media_content` (`type="image/*"`) > `media_thumbnail` > image enclosures (`type="image/*"`) > first `<img>` `src` attribute in HTML content/summary.
     - Extraction priority (JSON Feed): `image` > `banner_image` > first `<img>` `src` in `content_html`.
     - Media Fetching & Hardening: Fetch image via SSRF-safe HTTP client with max redirect checks, size cap (e.g. 10MB), and content-type allowlist (`image/jpeg`, `image/png`, `image/gif`, `image/webp`, `image/avif`).
     - Media Upload & Dispatch: Upload via platform media endpoint (e.g. Mastodon `/api/v2/media` multipart upload) to retrieve `media_id`, then pass `media_ids=[id]` when creating status post (`POST /api/v1/statuses`).
     - AI Vision Alt Text Generation:
       - Optional vision API integration: When enabled, base64-encode image bytes (`data:image/<type>;base64,...`) and send to an OpenAI-compatible `/chat/completions` API before uploading media to microblog.
       - Response Parsing: Read `choices[0].message.content` and fall back to `reasoning_content` for models that output text in reasoning fields.
       - Prompt Design: Use concise prompts (e.g. max 50 words) instructing the model to describe visual content directly without meta-commentary, speculation, or prefixes like "Image shows...".
       - Fail-Safe & Non-Blocking Execution: Wrap vision API calls in retries/try-except. If disabled, unconfigured, or failing, proceed with uploading media using empty description rather than failing the echo run.
       - Verification Action & Loading Feedback: Include a "Test Vision API" UI action in settings that sends a minimal 1x1 image payload to verify endpoint URL, model string, and API key before enabling. Disable the button and update text (e.g. "Testing...") during execution to give clear UI feedback.
     - Graceful Degradation: If image fetch or upload fails (timeout, invalid type, size limit, API error), log a warning and proceed with text-only post delivery rather than failing the echo run.

## State Tracking & Cursor Management

1. **First-Run Initialization**:
   - On initial feed check (`last_item_id is None`), record the newest item's ID as `last_item_id` and exit without posting to prevent flooding historical backlog.

2. **Cursor Out-of-Bounds (`found_seen == False`)**:
   - If `last_item_id` is no longer present in the feed (e.g., feed updated rapidly or long downtime), do NOT post all feed items as new. Post only the single newest item to prevent multi-post spam bursts.

3. **Retry Logic & Duplicate Prevention (Pending-Row Pattern)**:
   - Track post status (`pending`, `success`, `failed`).
   - Use a UNIQUE index on `(echo_id, item_id)` in the `posted_items` table.
   - Before attempting dispatch (network I/O), claim the item by executing `INSERT OR IGNORE INTO posted_items (echo_id, item_id, status) VALUES (?, ?, 'pending')`.
   - If `INSERT OR IGNORE` added 0 rows and the existing status is `pending`, another process is currently dispatching (skip). If `success`, skip. If `failed`, proceed with retry.
   - Update the status to `success` or `failed` after dispatch completes.
   - Advance the feed's `last_item_id` cursor ONLY past items where all associated echoes succeeded (or reached terminal state). Items with failed echoes remain eligible for retry on subsequent scheduler runs.

4. **Cursor Advancement Fail-Safe**:
   - When iterating over feed items ordered oldest-to-newest, STOP cursor advancement (`break`) at the first failed item. Do NOT continue updating `cursor_id` for subsequent successful items, or failed older items will be permanently skipped when `last_item_id` moves forward.

5. **Updating `last_fetched` on Skipped Feeds**:
   - Always update `last_fetched` even when a feed check short-circuits (e.g. no active/enabled echoes configured for the feed). Otherwise, the scheduler will re-query the feed every tick (e.g. every 2 mins) and waste database/I/O cycles endlessly.

## History Immutability & Soft-Delete

Cross-post history (posted_items/digest_items) is an audit trail, not garbage.
Never hard-delete a feed or echo: the FK cascade (feeds → echoes →
posted_items/digest_items) silently wipes the entire cross-post record.

1. **Soft-delete pattern**: add `deleted_at TIMESTAMP` (nullable) to feeds and
   echoes. Delete endpoints run `UPDATE ... SET deleted_at = datetime('now')
   WHERE id = ? AND deleted_at IS NULL` — idempotent, no cascade.
2. **Exclude soft-deleted rows from**: management list queries
   (`WHERE deleted_at IS NULL`), scheduler feed selection, digest flush
   (`AND f.deleted_at IS NULL AND e.deleted_at IS NULL`), retry jobs, and
   per-row action endpoints (404 on `... AND deleted_at IS NULL` lookups).
   For echoes also set `enabled = 0` on soft-delete so any query keyed on
   `enabled = 1` skips them automatically.
3. **Keep history rendering**: history/dashboard pages still JOIN the
   soft-deleted rows (they exist, so feed/destination names still resolve).
4. **SQL-level cascade stays** as the schema safety net — keep the
   `ON DELETE CASCADE` FKs and update the cascade test's comment to note the
   app soft-deletes instead.
5. Keep the DB-level FK cascade test asserting the schema, but add app-level
   tests: history rows survive the delete endpoint, deleted rows disappear
   from listings, action endpoints 404, scheduler/digest jobs skip them, and
   double-delete is idempotent.

## Security & Outbound Request Hardening

1. **SSRF Defenses & Redirect Validation**:
   - **Redirect Bypasses**: Validating only the initial feed or instance URL before calling `httpx.get(url, follow_redirects=True)` allows attackers to bypass SSRF checks via a 302 redirect pointing to internal IPs (`127.0.0.1`, `169.254.169.254`).
   - **Pattern**: Disable auto-redirects (`follow_redirects=False`). Validate scheme, host, and DNS resolution to non-global/private IPs on *every* redirect hop before requesting the location target. Limit max redirect hops (e.g. max 5).
   - **Auth-Exempt Endpoints**: Never exempt endpoints that accept user-provided target URLs (such as `/oauth/connect?instance=...`) from authentication or SSRF checks. Outbound POSTs to arbitrary instances create unauthenticated SSRF vectors.

2. **OAuth State Hardening & Session Binding**:
   - HMAC state signing (`nonce|instance|signature`) prevents tampering, but state tokens MUST be bound to the initiating user session, short-lived (e.g., 10-minute TTL), and strictly single-use to prevent CSRF and replay attacks.
   - **Server-Side State Persistence**: Store state nonces server-side (`oauth_states` table) with `expires_at`, `consumed_at`, and a hashed `session_binding` value. Set a `feedecho_oauth_session` cookie on the user browser during `/oauth/connect`.
   - **Atomic Verification**: When verifying in `/oauth/callback`, atomically mark state as consumed in the DB (`UPDATE oauth_states SET consumed_at = ? WHERE nonce = ? AND consumed_at IS NULL AND expires_at > ?`). Verify the cookie's hash matches `session_binding`.
   - Use full SHA-256 HMAC signatures (`hmac.digest()`) — do NOT truncate HMAC signatures (e.g. `hexdigest()[:16]`).

3. **Concurrency & Race Condition Defenses**:
   - **Atomic Pending-Row Claim**: Enforce `INSERT INTO posted_items ... ON CONFLICT DO UPDATE SET status='pending'` with a conditional `WHERE status = 'failed' OR (status = 'pending' AND claimed_at <= stale_threshold)`. Use a unique `claim_token` so only the worker that successfully acquired the row can finalize its status.
   - **Per-Feed Distributed Lease Lock**: Prevent concurrent scheduler ticks or manual "fetch now" triggers from operating on the same feed simultaneously. Use an atomic `UPDATE feeds SET lease_token = ?, lease_expires_at = ? WHERE lease_expires_at <= ?` before processing. Renew lease per item and release in a `finally` block. Configure schedulers with `max_instances=1` and `coalesce=True`.
   - **Error Detail Disclosure**: Do not leak internal exception details, tracebacks, or raw database messages to HTTP clients. Log detailed errors on the server via `logger.exception()` and return sanitized, generic error messages to the client.

3. **Database Integrity & Foreign Key Hazards**:
   - **`INSERT OR REPLACE` Hazard**: In SQLite, `INSERT OR REPLACE INTO accounts` deletes the existing row and inserts a new one, changing the row ID. Polymorphic relationships referencing `destination_id` will become orphaned. Use `ON CONFLICT (instance, username) DO UPDATE` instead.
   - **Connection Lifecycle**: `sqlite3.connect()` context managers (`with conn:`) manage transactions (commit/rollback), but do NOT close the connection. Wrap connections in an explicit `try/finally: conn.close()` or context manager that closes on exit.
   - **Async Event Loop Blocking**: FastAPI `async def` routes invoking synchronous SQLite or `httpx` network calls block the asyncio event loop. Use synchronous `def` routes (offloaded to threadpool) or `anyio.to_thread.run_sync()`.

## Architecture & Database Patterns

1. **Multi-Destination Architecture**:
   - Model destinations (e.g. Mastodon accounts, Email addresses, Webhooks) with a polymorphic relationship (`destination_type` + `destination_id`) or unified accounts abstraction rather than hardcoding a single platform ID on echo rules.
   - Separate dispatch logic per destination type: microblogs need character limits (e.g. 500 chars) and visibility settings; email destinations need HTML-to-text / template body formatting, subject line truncation (e.g. 200 chars), and SMTP credentials.

2. **SQLite ISO 8601 Date Comparison Pitfall**:
   - SQLite string comparisons are lexicographical.
   - ISO 8601 strings produced by Python's `datetime.isoformat()` use a `T` separator (e.g., `2026-08-07T01:35:38`), whereas SQLite's built-in `datetime('now')` produces space-separated strings (`2026-08-07 23:30:32`).
   - Because `'T'` (ASCII 84) > `' '` (ASCII 32), comparisons like `last_fetched <= datetime('now', '-15 minutes')` will ALWAYS evaluate to `FALSE` for ISO strings.
   - **Fix/Pattern**: Store dates in SQLite-compatible format (`datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')`), or use `REPLACE(last_fetched, 'T', ' ')` in SQL queries when comparing timestamp columns.

3. **Network I/O Outside DB Transactions**:
   - Never run HTTP requests (feed fetching or API posting) inside SQLite transaction blocks (`with db:`).
   - Network delays/timeouts hold write locks and trigger `sqlite3.OperationalError: database is locked`. Always fetch and parse in memory, then commit results in short DB write blocks per item.

3. **FastAPI HTML Form Semantics**:
   - HTML checkboxes are absent from POST form data when unchecked. Ensure backend form parameters default to `False` or check key presence explicitly.

4. **Localhost Binding & Reverse Proxying**:
   - Bind local single-user backend services explicitly to `127.0.0.1` instead of `0.0.0.0`.
   - Use reverse proxies (e.g. Cloudflare Tunnels, systemd user services) for secure public HTTPS access.

5. **Public Documentation & Sanitization**:
   - **Sanitize Personal Identifiers**: When writing READMEs or open-source documentation, use generic placeholders rather than personal handles or paths (`jcrabapple` → `yourusername`, `/home/jason` → `%h` or `~`, `snakepit.us` → `example.com`).
   - **Sanitize Fallback Defaults**: Ensure fallback constants in source code (default OAuth callback URLs, User-Agent strings, website URLs) use generic placeholders so public repos don't leak private domain infrastructure or hardcode specific user accounts.

## SMTP & Email Syndication Integration

When routing feed items to email destinations:

1. **Digest / Batch Email Delivery Mode**:
   - **Delivery Mode Abstraction**: Support both `instant` (immediate send per item) and `digest` (batch items into scheduled summary emails) for email destinations. Validate at the API layer that digest mode is restricted to destinations where batching makes sense (e.g. email, not microblogs).
   - **Queueing & Terminal Status Pattern**: When an echo runs in digest mode, store the item payload in a dedicated `digest_items` table (`echo_id`, `item_id`, `item_title`, `item_url`, `rendered_content`). Mark the `posted_items` row as `queued` — treating `queued` as a terminal success state for the feed processing loop so the feed's `last_item_id` cursor can advance normally without holding back historical backlog.
   - **Periodic Flush Job**: Run a scheduled flush job (e.g. hourly via APScheduler) that selects active echoes with items in `digest_items`. Group items by echo, format a combined email body/subject (e.g. "Digest: N items from [Feed Name]"), and send via SMTP.
   - **Atomic Cleanup & Race Condition Defense**: On successful email send, atomically delete ONLY the specific processed `item_id`s from `digest_items` (e.g. `DELETE FROM digest_items WHERE echo_id = ? AND item_id IN (...)`), NOT all rows for the `echo_id`. Indiscriminate deletion like `DELETE WHERE echo_id = ?` creates a race condition that permanently drops new items queued by a concurrent feed check between the `SELECT` and `DELETE`. On send failure, keep items in `digest_items` for the next flush run without advancing or losing items.
   - **Deduplication**: Enforce a `UNIQUE(echo_id, item_id)` constraint on `digest_items` (`INSERT OR IGNORE`) so duplicate feed parses during retry runs do not queue the same item multiple times.

2. **SMTP Transport Modes**:
   - Support both STARTTLS (typically port 587) and SSL/TLS (typically port 465).
   - Use Python's `smtplib.SMTP` for STARTTLS (`smtp.starttls()`) and `smtplib.SMTP_SSL` for direct SSL/TLS.
   - Always expose a "Test Email" / diagnostic endpoint to verify host, port, authentication, and TLS handshake independently of scheduled runs.

2. **Email Content & Subject Formatting**:
   - Subject: Truncate feed item titles to reasonable header lengths (e.g., 200 chars) and strip newlines to prevent header injection.
   - Body: Render templates as plain text or HTML. When sending HTML emails, include a plain text alternative (`MIMEMultipart('alternative')`).

## Mastodon OAuth 2.0 Integration

When connecting user Mastodon accounts dynamically without requiring manual access token generation:

1. **Dynamic App Registration**:
   - Register an application per instance via `POST https://<instance>/api/v1/apps` with `client_name`, `redirect_uris`, `scopes` (e.g. `read write`), and `website`.
   - Cache `client_id` and `client_secret` per instance in an `oauth_apps` table to avoid redundant app registrations on subsequent connects.

2. **Authorization & Token Exchange**:
   - Authorization URL: `https://<instance>/oauth/authorize?client_id=...&scope=read+write&redirect_uri=...&response_type=code`
   - Token Exchange: `POST https://<instance>/oauth/token` with `grant_type=authorization_code`, `code`, `client_id`, `client_secret`, and matching `redirect_uri`.
   - Fetch Account Identity: Call `GET https://<instance>/api/v1/accounts/verify_credentials` immediately with `Authorization: Bearer <access_token>` to retrieve account details.
   - **Identity Data Normalization**: Store `display_name` and `username` as distinct columns in the database. Do NOT combine them into `f"{name} ({username})"` during initial save — if `display_name` equals `username` (common on Mastodon), UI rendering will output redundant text like `"jcrabapple (jcrabapple)"`.
   - **Canonical Destination Formatting**: Format account identities consistently across tables, badges, and dropdowns as `@username@instance` (e.g. `@you@example.community`, stripping `https://` prefix from instance domain).
   - Use `INSERT OR REPLACE` (or equivalent upsert) when saving tokens so re-authorizing an existing account updates stored credentials cleanly.

## Bluesky (AT Protocol) Integration

When connecting user Bluesky accounts for feed cross-posting:

1. **Use App Passwords, Not OAuth**:
   - App passwords (Settings → Privacy & Security → App Passwords) are the standard for bots. ATProto OAuth requires PAR + DPoP machinery that is overkill for a self-hosted cross-poster.
   - App passwords can only create posts and are revocable individually; never ask for the account's main password.

2. **PDS Resolution (Don't Hardcode bsky.social)**:
   - `GET https://public.api.bsky.app/xrpc/com.atproto.identity.resolveHandle?handle=<handle>` → DID.
   - `did:web:` → PDS is `https://<domain-from-did>`; `did:plc:` → `GET https://plc.directory/<did>` → `service[].serviceEndpoint` where `id == "#atproto_pds"`.
   - Run the resolved PDS URL through the same SSRF/private-IP validation as feed URLs (identity endpoints are remote-controlled data).

3. **Session Caching & Refresh**:
   - `com.atproto.server.createSession` (identifier = handle, password = app password) returns `did`, `accessJwt` (~2h), `refreshJwt` (long-lived, rotates).
   - Cache JWTs in the account row. Decode the access JWT `exp` claim (base64url) to set `session_expires_at`; refresh a minute early.
   - Refresh via `com.atproto.server.refreshSession` (Bearer refreshJwt); on auth failure fall back to a fresh `createSession`.
   - On a 400/401 mid-flight (`ExpiredToken`), re-authenticate once with the app password and retry the same payload.

4. **Posting (`com.atproto.repo.createRecord`)**:
   - Record: `{"repo": did, "collection": "app.bsky.feed.post", "record": {"text", "createdAt", "facets", "embed"}}`.
   - **300-grapheme limit** — count grapheme clusters, not code points. A conservative UAX #29 subset (combining marks, VS15/16, skin-tone modifiers, ZWJ gluing both directions) handles accented text and ZWJ emoji without a segmentation library. Over-merging is safe (only over-truncates).
   - **Facets**: plain URLs are not clickable via the API — emit `app.bsky.richtext.facet#link` facets with `byteStart`/`byteEnd` offsets into the UTF-8 encoding of the text. Trim trailing punctuation from URLs.
   - No CW/spoiler concept and no visibility levels on Bluesky; ignore those echo fields.

5. **Images**:
   - Upload via `com.atproto.repo.uploadBlob` (raw body, Content-Type header, Bearer token) → `{blob: {ref}}`.
   - Embed with `app.bsky.embed.images`, alt text capped ~1000 chars (reuse the vision alt-text path).
   - bsky.social blob limit is 1 MB; allowlist jpeg/png/webp/gif (no avif). On any failure, degrade to text-only delivery.

6. **UI**:
   - Badge/format destinations as `@handle` (handles are lowercase; normalize by stripping `@`, scheme, and profile-URL path).
   - "Test" button should resolve handle → PDS → createSession so users get immediate feedback on bad credentials.

## Cloudflare Tunnel Deployment

For exposing local single-user apps via HTTPS:

1. **Dedicated Tunnel Config**:
   - Place tunnel yml in `~/.cloudflared/<service>.yml` mapping hostname to `http://localhost:<port>`.
2. **Systemd User Unit**:
   - Run via `cloudflared-feedecho.service` or similar user unit: `cloudflared tunnel --config ~/.cloudflared/<service>.yml run <tunnel-name>`.

## Post Template Engine (Jinja2)

For per-echo post templates in cross-posters, prefer a module-level
`SandboxedEnvironment(autoescape=False)` over hand-rolled `{{ var }}` regex
substitution. Post content is plain text; sandboxing blocks filesystem/import
escapes while allowing conditionals and the full filter set.

1. **Legacy colon tokens**: if an older regex engine exposed `{{ date:iso }}`
   / `{{ date:short }}`, colons are invalid Jinja2 identifiers. Pre-normalize
   those exact tokens to `date_iso`/`date_short` before compilation so stored
   templates keep rendering.
2. **Sandbox semantics (Jinja2 >= 3.1.6)**: `{{ ''.__class__ }}` does NOT
   raise — unsafe attribute access yields an exc-Undefined that renders as an
   empty string. The SecurityError fires when something CHAINS off it
   (`{{ item.__class__.__mro__ }}` raises). Test the chains, not bare dunder
   access. Plain method calls like `{{ title.upper() }}` are allowed.
3. **Filter gotchas**: `truncate(5)` yields `'A...'` (no space) in Jinja2 3.x.
   `default('x')` only replaces undefined; to replace empty strings use
   `default('x', true)`.
4. **Validation**: expose a `validate_template()` that runs `env.parse()` and
   call it in create/edit handlers (400 with the Jinja2 error) so bad
   templates fail at save time instead of becoming gave_up posts.
5. **Live preview endpoint**: `POST /api/preview` (template + feed_id) that
   renders against the feed's 3 most recent items makes template editing
   usable. Feed fetch failures should map to 400 (SSRF) / 502 (network), not
   leak raw exceptions.
6. **`{% raw %}` in help text**: documenting Jinja2 examples inside Jinja2
   HTML templates requires `{% raw %}...{% endraw %}` or the examples get
   evaluated by the page renderer.

## Static Asset Cache Invalidation

1. **Version Query Strings in Base Templates**:
   - When updating client-side scripts (e.g. `app.js`) or CSS in web applications without a bundler hash pipeline, always increment the version query parameter in `<script src="/static/js/app.js?v=N"></script>` in base templates (`base.html`).
   - Browsers aggressively cache static assets. If new UI functions (such as `editEcho()`) fail to respond to button clicks for the user despite working in clean automated test environments, stale browser cache is the primary suspect. Incrementing the asset version forces immediate client cache invalidation.

## Feed Directory & Resource List Verification

When researching, compiling, or serving feed directories, resource lists, or catalog pages:

1. **Pre-Publication Link Verification**:
   - Run concurrent HTTP verification across all candidate feed/app URLs using `urllib.request` + `concurrent.futures.ThreadPoolExecutor` before publishing directory content.
   - **HTTP 200 OK**: Verified live (capture and use final redirected URLs).
   - **HTTP 403 / 405 / 429**: Site exists but blocks automated bot User-Agents. Keep if the service is verified functional for human users.
   - **HTTP 404 / Connection Refused / DNS Error / Timeout**: Dead or defunct service/repository. Run targeted searches to check if the repository moved/renamed (e.g., repository owner changes) or drop if defunct.
2. **Automated Site Health & Link Integrity Checks**:
   - Perform a post-deployment `curl` / HTTP check on any published static directory site to confirm all rendered links match live endpoints.

## Mobile Responsive Dashboard Design Patterns

When building web UI dashboards for feed syndication / cross-posting services (or lightweight admin interfaces):

1. **Table-to-Card Responsive Transformation**:
   - Data tables (feed lists, echoes, post history) overflow on mobile viewports.
   - Add `data-label="<Header>"` to each `<td>` in Jinja2 templates (e.g. `<td data-label="Feed">{{ echo.feed_name }}</td>`).
   - In CSS under `@media (max-width: 640px)`:
     - Hide `thead` (`display: none`).
     - Display `tr` as a card (`display: block; margin-bottom: 1rem; padding: 1rem; border-radius: 8px; background: ...`).
     - Display `td` as flex rows (`display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0;`).
     - Render labels via pseudo-element: `td::before { content: attr(data-label); font-weight: 600; font-size: 0.85rem; color: var(--muted); }`.

2. **Form & Stat Grid Reflow**:
   - Stack horizontal form rows on narrow screens: `.form-row { display: flex; flex-direction: column; gap: 1rem; }` under 640px.
   - Reflow stats grids from horizontal flex/grid to 2 columns on mobile, 1-2 columns on screens < 400px.

3. **Mobile Viewport & Touch Guidelines**:
   - Include notch/dynamic island safe area meta tag: `<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">`.
   - Add iOS PWA support meta tags: `<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">`.
   - Ensure minimum 44px touch targets for buttons and inputs (`min-height: 44px; min-width: 44px`) per iOS Human Interface Guidelines.

4. **Inline Table-Row Editing Pattern**:
   - **Data Attributes on Rows**: Store entity values directly as `data-*` attributes on `<tr>` (e.g. `data-feed-id`, `data-destination-type`, `data-visibility`, `data-enabled`). This allows client-side JS to construct edit forms instantly without extra API calls.
   - **Template Blocks for Select Options**: Render select option markup (e.g., feed lists, accounts) into hidden `<script type="text/template">` blocks on initial page load. When injecting inline edit forms via JS, clone option elements directly from these templates.
   - **Cancel Button & Inline State Safety**:
     - Do NOT serialize DOM HTML strings directly into inline `onclick="cancelEdit(id, ${JSON.stringify(html)})"` event handlers. Stringifying HTML into attributes creates stored XSS vectors and syntax breakage on special characters/quotes.
     - Instead, maintain a client-side `Map` (`const editState = new Map()`) in JS memory. Save `row.innerHTML` before transforming to an edit form, pass only the numeric `echoId` to `cancelEdit(echoId)`, and restore from `editState.get(echoId)`.

5. **Table Column Relevance & Density**:
   - Omit internal configuration fields (such as template format strings) from summary tables when they add visual clutter or awkward line wraps on standard screens. Keep template editing in creation/edit forms where full multi-line text input is available.
   - For summary tables, prioritize concise, key-identifying columns: Source Feed, Destination (`@username@instance`), Status (Active/Disabled), and Actions (Edit/Delete).


