# state.db schema reference

The single source of truth for all Hermes session analytics. Located
at `~/.hermes/state.db` (note: `~/.hermes/hermes_state.db` and
`~/.hermes/cron/cron.db` are empty placeholder files — use `state.db`).

WAL-mode SQLite, opens read-only with `file:state.db?mode=ro` for
analytics without contending with the live writer.

## Tables relevant to analytics

### `sessions` (25k+ rows in a typical install)

The one you want. Every API call = one row. All token and cost data
lives here.

| Column | Type | Notes |
|---|---|---|
| `id` | TEXT PK | Session ID. Cron sessions: `cron_<jobid>_<timestamp>`. Legacy cron: `YYYYMMDD_HHMMSS_<hex>`. |
| `source` | TEXT | `cron`, `cli`, `discord`, `telegram`, `tui`, `api_server`, `webui`, `signal`, `curator` |
| `model` | TEXT | The actual model used. `mimo-v2.5-pro` (no prefix) vs `xiaomi/mimo-v2.5-pro` (provider-prefixed) are different rows. |
| `billing_provider` | TEXT | Provider recorded at call time (`NanoGPT`, `OpenRouter`, `anthropic`, etc.). Often `unknown` or NULL. |
| `billing_base_url` | TEXT | The API endpoint hit. Use to disambiguate provider when `billing_provider` is missing. |
| `started_at` | REAL | Unix seconds. The primary time-series key — every analytics query starts here. |
| `ended_at` | REAL | May be NULL for in-flight sessions. |
| `message_count` | INTEGER | |
| `tool_call_count` | INTEGER | |
| `api_call_count` | INTEGER | Distinct from message_count — one assistant turn can have multiple API calls. |
| `input_tokens` | INTEGER | Fresh prompt tokens (not from cache). |
| `output_tokens` | INTEGER | |
| `cache_read_tokens` | INTEGER | Prompt cache hits. Often the biggest single component. |
| `cache_write_tokens` | INTEGER | Prompt cache writes. Usually 0 unless actively caching. |
| `reasoning_tokens` | INTEGER | Thinking tokens (o1-style, deepseek-r1, etc.). Often 0. |
| `estimated_cost_usd` | REAL | Pricing engine's computed cost. Can be wrong — see SKILL.md "Pricing engine" section. |
| `actual_cost_usd` | REAL | Provider-reported cost if available. NULL means use `estimated_cost_usd`. |
| `cost_status` | TEXT | `actual`, `estimated`, `included`, `unknown`, or NULL. |
| `cost_source` | TEXT | `provider_cost_api`, `provider_generation_api`, `provider_models_api`, `official_docs_snapshot`, `user_override`, `none`, or NULL. |
| `pricing_version` | TEXT | Hash of the rate-table snapshot used. Useful for diagnosing when stored costs were computed. |
| `title` | TEXT | Human-readable title. Cron sessions often have `<job name> · <timestamp>`. NULL on legacy cron. |
| `parent_session_id` | TEXT | For subagent sessions, the parent's ID. |
| `archived` | INTEGER | 1 if archived (excluded from default search). |

### `messages` (160k+ rows)

Per-message, per-tool-call detail. Most analytics don't need this —
use `sessions` for rollups, `messages` only for per-message forensics.

Columns that matter: `session_id` (FK), `role`, `tool_name`,
`token_count` (per-message), `timestamp`, `finish_reason`.

Has FTS5 indexes for content search (`messages_fts`,
`messages_fts_trigram`). Use `session_search` tool, not raw queries.

### `compression_locks`, `state_meta`, `schema_version`

Ignore for analytics. Operational.

## Common queries

### Tokens + cost by day

```sql
SELECT date(started_at, 'unixepoch') d,
       COUNT(*) sessions,
       SUM(COALESCE(input_tokens,0)+COALESCE(output_tokens,0)) tok,
       SUM(COALESCE(actual_cost_usd,estimated_cost_usd)) cost
FROM sessions
WHERE started_at > strftime('%s','now','-30 days')
GROUP BY d
ORDER BY d;
```

### Cost per model (with override-aware re-computation)

Don't trust `estimated_cost_usd` for known-bad models. Recompute:

```sql
SELECT model,
       COUNT(*) sessions,
       SUM(COALESCE(input_tokens,0)+COALESCE(cache_read_tokens,0)) in_tok,
       SUM(COALESCE(output_tokens,0)) out_tok,
       SUM(COALESCE(actual_cost_usd,estimated_cost_usd)) stored_cost,
       ROUND(SUM(COALESCE(actual_cost_usd,estimated_cost_usd))*1.0
             / NULLIF(SUM(COALESCE(input_tokens,0)+COALESCE(output_tokens,0)),0)*1e6, 2) stored_per_m
FROM sessions
WHERE started_at > strftime('%s','now','-30 days') AND model != ''
GROUP BY model
HAVING stored_cost > 0
ORDER BY stored_cost DESC;
```

If `stored_per_m` is wildly off (e.g. $200/M for a $0.50/M model),
the model needs an override. See `scripts/find_unpriced_models.py`.

### Cron job attribution

```sql
-- New cron sessions (with job_id in session ID)
SELECT s.*, j.name AS job_name
FROM sessions s
LEFT JOIN (SELECT id, name FROM jobs) j  -- jobs is in cron.db, not state.db
  ON j.id = substr(s.id, 6, 12)
WHERE s.source = 'cron' AND s.id LIKE 'cron\_%' ESCAPE '\';

-- Legacy cron sessions (no job_id, title-based)
SELECT s.*
FROM sessions s
WHERE s.source = 'cron' AND s.id NOT LIKE 'cron\_%' ESCAPE '\'
  AND s.started_at > strftime('%s','now','-90 days');
```

Note: `jobs` table is in `~/.hermes/cron/jobs.json` (JSON), not in
state.db. Join via the `id` substring.

## Performance notes

- 4GB file, 25k rows in sessions. `started_at` is not indexed but the
  primary key `id` is — queries by `started_at` scan most of the
  table but still complete in <100ms thanks to small row size.
- Opening read-only (`mode=ro` URI) avoids contending with the live
  writer. The writer uses WAL mode, so readers don't block.
- For very large windows (>1M sessions), use `idx_sessions_started_at`
  if you create it: `CREATE INDEX idx_sessions_started_at ON
  sessions(started_at);` — the pricing engine doesn't ship this index
  because it queries by session ID, not time.
