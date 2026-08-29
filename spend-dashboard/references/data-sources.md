# Data Sources — state.db, cron/jobs.json, and friends

The spend dashboard pulls from three primary sources. This file
documents the schemas and gotchas so a future session can write a
new query or diagnose a data issue without re-discovering everything.

## `~/.hermes/state.db` — sessions table

The main session store. Read-only access is safe even when the
writer is active because the file is in WAL mode. ~4GB on this
install, 25k+ sessions, 159k+ messages.

### `sessions` table — what we actually use

```sql
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,                -- session_id (also used as filename)
    source TEXT,                        -- 'cli', 'cron', 'discord', 'telegram', 'tui', 'api_server', 'signal', 'webui', 'curator'
    user_id TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',     -- e.g. 'xiaomi/mimo-v2.5-pro', 'minimax/minimax-m3'
    model_config TEXT NOT NULL DEFAULT '{}',
    system_prompt TEXT NOT NULL DEFAULT '',
    parent_session_id TEXT NOT NULL DEFAULT '',
    started_at REAL,                    -- Unix seconds
    ended_at REAL NOT NULL DEFAULT 0,
    end_reason TEXT NOT NULL DEFAULT '',
    message_count INTEGER NOT NULL DEFAULT 0,
    tool_call_count INTEGER NOT NULL DEFAULT 0,
    api_call_count INTEGER,             -- Number of LLM API calls in the session
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    cache_read_tokens INTEGER NOT NULL DEFAULT 0,
    cache_write_tokens INTEGER NOT NULL DEFAULT 0,
    reasoning_tokens INTEGER NOT NULL DEFAULT 0,
    billing_provider TEXT NOT NULL DEFAULT '',
    billing_base_url TEXT NOT NULL DEFAULT '',
    billing_mode TEXT NOT NULL DEFAULT 'unknown',
    estimated_cost_usd REAL NOT NULL DEFAULT 0,   -- Set by pricing engine at call time
    actual_cost_usd REAL NOT NULL DEFAULT 0,      -- Set by pricing engine at call time
    cost_status TEXT NOT NULL DEFAULT '',          -- 'estimated', 'actual', 'unknown', 'included'
    cost_source TEXT NOT NULL DEFAULT '',          -- 'provider_cost_api', 'provider_models_api', 'official_docs_snapshot', 'user_override', 'none'
    pricing_version TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    handoff_state TEXT NOT NULL DEFAULT '',
    handoff_platform TEXT NOT NULL DEFAULT '',
    handoff_error TEXT NOT NULL DEFAULT '',
    cwd TEXT NOT NULL DEFAULT '',
    rewind_count INTEGER,
    archived INTEGER
);
```

### Useful queries

**Daily cost rollup (with overrides applied in Python):**

```sql
SELECT date(started_at, 'unixepoch') d,
       COUNT(*) sessions,
       SUM(input_tokens + output_tokens) tokens,
       SUM(COALESCE(actual_cost_usd, estimated_cost_usd)) cost
FROM sessions
WHERE started_at > strftime('%s','now','-14 days')
GROUP BY d ORDER BY d;
```

**Top expensive sessions:**

```sql
SELECT id, source, model, title,
       input_tokens + output_tokens tok,
       COALESCE(actual_cost_usd, estimated_cost_usd) cost,
       started_at
FROM sessions
WHERE cost > 0
ORDER BY cost DESC LIMIT 20;
```

**Sessions by model with per-million rate:**

```sql
SELECT model,
       COUNT(*) sessions,
       SUM(input_tokens + output_tokens) tok,
       SUM(COALESCE(actual_cost_usd, estimated_cost_usd)) cost,
       ROUND(SUM(COALESCE(actual_cost_usd, estimated_cost_usd)) * 1.0
             / NULLIF(SUM(input_tokens+output_tokens), 0) * 1000000, 2) per_m
FROM sessions
WHERE started_at > strftime('%s','now','-30 days')
GROUP BY model ORDER BY cost DESC;
```

If `per_m` is wildly different from what you expect, see
`pricing-engine-quirks.md` — there's likely a bad-pricing burst.

### Schema gotchas

- **`started_at` is REAL, not INTEGER.** Stored as Unix seconds with
  fractional milliseconds. Always use `strftime('%s', 'now', '-N days')`
  for date math, not hardcoded timestamps.
- **`actual_cost_usd` vs `estimated_cost_usd`.** Use
  `COALESCE(actual_cost_usd, estimated_cost_usd)` — the engine
  prefers actual when available, falls back to estimated. The spend
  engine does this automatically.
- **`cost_status = 'unknown'` means the engine gave up.** The cost
  is 0 and there's nothing you can do at the SQL level — fix via
  `pricing_overrides.json`.
- **`title` defaults to '' (empty string), not NULL.** Legacy filter
  checks `(title IS NULL OR title = '')` to be safe.
- **Session IDs are NOT all `cron_<jobid>_<ts>`.** Pre-April 2026
  format is `YYYYMMDD_HHMMSS_xxxxxx`. The legacy filter uses
  `id NOT LIKE 'cron\_%' ESCAPE '\'` to distinguish.

## `~/.hermes/cron/jobs.json` — cron job definitions

Managed by `hermes cron`. Updated when the user creates/updates/deletes
jobs. The spend engine reads it to map session IDs back to job names.

### Schema (relevant fields)

```json
{
  "jobs": [
    {
      "id": "c7f65f472526",         // 12-char hex, used in session IDs as cron_<id>_<ts>
      "name": "Weekly New Music Digest",  // Human-readable name
      "model": "xiaomi/mimo-v2.5-pro",   // Configured model (may differ from session.model)
      "provider": "NanoGPT",
      "schedule": {"kind": "cron", "expr": "0 14 * * 5", "display": "0 14 * * 5"},
      "enabled": true,
      "last_run_at": "2026-06-05T14:04:58.418408-04:00",
      "last_status": "ok",
      "deliver": "local" | "telegram" | "discord" | ...,
      "script": "~/.hermes/scripts/weekly_music_digest.py"
    }
  ]
}
```

### Attribution

The spend engine does 3-pass attribution for `source='cron'` sessions:

1. **Job ID from session ID** — `cron_c3538a1af6bf_20260417_100813`
   → `c3538a1af6bf` → look up in `jobs.json`.
2. **Title split** — `"Hindsight Health Monitor · Jun 08 12:22"`
   → split on `" · "` (also tries `" — "` and `" - "`).
3. **Prefix match** — match longest known job-name prefix.

The result lands in `by_cron_job[].key`. Sessions that don't match
any of the three get bucketed as `"(untitled cron)"`.

## `~/.hermes/spend/pricing_overrides.json` — user-editable

Schema (current as of skill version 1.2.0):

```json
{
  "overrides": {
    "<exact-model-name>": {
      "_note": "Why this exists and where the rate came from",
      "input": 0.XX,   // $ per million input tokens
      "output": 0.XX   // $ per million output tokens
    }
  },
  "known_bad_models": ["<exact-model-name>"],
  "budget_thresholds_usd": {
    "daily_warn": 5.0,
    "daily_critical": 20.0,
    "monthly_warn": 100.0,
    "monthly_critical": 300.0
  }
}
```

**Keys starting with `_` are ignored** (used for the `_note` field
inside each override and `_comment` at the top level). Override
keys must match `sessions.model` EXACTLY — no substring, no prefix
matching. See the pitfall in SKILL.md for the incident that drove
this design.

`budget_thresholds_usd` is consulted in `build_analytics()` to
generate alerts. Warns at "warn" thresholds, critical at
"critical" thresholds. If a threshold is missing, that alert
isn't raised.

## `~/.hermes/cron/cron.db` — empty on this install

The empty `cron.db` file is a placeholder; cron job data lives in
`cron/jobs.json` instead. The session DB has the actual run history
via `sessions` rows where `source='cron'`. Don't waste time
querying `cron.db` — it's empty.

## Other tables in state.db (not used by spend engine)

For completeness — these are here but the spend engine doesn't
touch them:

- `messages` — 159k rows, one per message in a session. Holds
  `token_count` (per-message!), `tool_name`, `tool_calls`, etc.
  Useful for: per-message cost analysis, tool-usage breakdowns.
  We could add a "top expensive single messages" view by joining
  to this table.
- `messages_fts*` — FTS5 index over message content. Used by
  `session_search`.
- `compression_locks` — mutex table for the auto-compression
  feature.
- `schema_version`, `state_meta`, `sqlite_sequence` — metadata.
