# Drip Mode, Schema Migrations, and the Release Gate

Session learnings from the v1.11.0/v1.11.1 drip-mode build (FeedEcho). Companion
to SKILL.md — covers delivery-queue design, a SQLite migration trap that hit
production, and the pre-release review gate Jason expects.

## Drip (rate-limited) delivery mode

Per-echo "max N posts per hour" throttling. Queue instead of drop:

1. **Schema**: `echoes.drip_limit INTEGER NOT NULL DEFAULT 0` (0 = off) plus
   `drip_items` (`echo_id`, `item_id`, `item_json`, `queued_at`,
   `attempts INTEGER NOT NULL DEFAULT 0`, `UNIQUE(echo_id, item_id)`).
2. **Window logic**: count the echo's successful posts in the last 60 minutes
   (posted_items status=success, timestamp >= now-1h). At the cap, HOLD the
   item — `INSERT OR IGNORE` the FULL rendered payload into `drip_items`.
3. **Flush job**: periodic APScheduler job (e.g. every 10 min) releases queued
   items as the window slides, oldest-first, batched per echo. A per-echo lock
   MUST serialize check+dispatch across the feed-check thread and the flush
   thread — an unlocked rate-check races and both threads can pass the window
   check and exceed the cap.
4. **Payload-preserving retry**: never delete `item_json` before dispatch and
   re-fetch the feed on failure — items rotate out of fast feeds and the
   payload is lost. On failure keep the row, increment `attempts`, retry next
   flush; at the retry cap mark `gave_up` (audit trail) and remove the row. A
   disabled echo's backlog is discarded as gave_up, drained in small batches
   (e.g. 10 per flush) so a big backlog doesn't stall other echoes.
5. **Hold ≠ delivery**: queueing is not success — do NOT `record_success` for
   a held item, and queued items must not count against the window. The feed
   cursor still advances (the held item is captured in `drip_items`).
6. **UI**: hide the drip field for digest-mode echoes (modes are mutually
   exclusive); show a DRIP badge on echo rows.

## SQLite migration trap: `CREATE TABLE IF NOT EXISTS` won't add columns

Real incident: the live DB's `drip_items` table was created by an intermediate
restart during development, from a draft schema WITHOUT the `attempts` column.
`CREATE TABLE IF NOT EXISTS` was then a no-op on deploy, and the flush job
would have crashed reading the missing column. Shipped v1.11.1 to fix it.

- Ship idempotent column migrations guarded by `PRAGMA table_info(<table>)`
  (add the column only if absent), run in `init_db()` before any code reads
  the table. Never rely on the CREATE statement once the table may exist from
  ANY earlier code state (draft commits, partial rollouts, dev restarts).
- Test the migration against a fixture DB built from the OLD draft schema
  (CREATE TABLE without the new column), assert the column exists after init.
- Verify the LIVE DB after deploy: `sqlite3 feedecho.db "PRAGMA
  table_info(<table>);"` — the live table may predate every in-repo schema.
- Check the service journal after restart for startup errors the healthz
  endpoint won't surface.

## Release gate: Kimi K3 review before tagging

Jason has asked for a Kimi K3 (via OpenRouter) code review before releases on
successive versions (1.10.1 and 1.11.0). Treat it as a standing gate:

1. Feature committed + full suite green → `git diff <prev-tag>..HEAD` (or the
   feature commit) written to a file.
2. Fire the review in the background (mechanics in `kimi-k3-openrouter`
   skill: key from Infisical, background curl, max_tokens 60000 + reasoning
   cap, long timeout).
3. Triage EVERY finding against the actual code — diff-only reads produce
   false positives (e.g. "variable may be undefined" for context outside the
   diff). Fix the real ones, re-run the full suite, THEN tag + release.
4. Never ship a FeedEcho release without this gate.

## nix/package.nix patch hazard

`nix/package.nix` carries version strings in TWO places (`version = "X.Y.Z"`
and `fetchFromGitHub { rev = "vX.Y.Z" }`). A patch whose old_string is just the
version line can fuzzy-match into the wrong region and mangle the surrounding
conditional (`src = if src != null then src else ...`) or the owner line.
Always include the full surrounding block in the old_string and re-read the
file after applying. A sibling-subagent "file modified" warning can be stale —
verify with `git status`/`git diff` first.
