---
name: spend-dashboard
description: "Hermes cost & usage analytics — read the dashboard, run the CLI, refresh data, edit pricing overrides, diagnose unpriced models. Use when the user mentions 'spend', 'cost', 'dashboard', 'what did I spend', 'token usage', 'model pricing', 'budget', 'expensive session', 'expensive cron', or wants to investigate cost spikes or pricing anomalies."
version: 1.5.1
author: Hermes Agent + Jason Crabtree
license: MIT
metadata:
  hermes:
    tags: [spend, cost, analytics, dashboard, budget, pricing, tokens, cron, observability]
    category: observability
    homepage: ~/.hermes/spend/dashboard.html
---
# Spend Dashboard & Cost Analytics

A complete cost & usage analytics layer for Hermes Agent. Pulls per-model token/cost
rows from EVERY profile's state.db (`session_model_usage`), reconciles OpenRouter
against what OpenRouter actually billed, zeroes flat-fee OAuth routes, joins to cron jobs via `jobs.json` and
session-id prefixes, applies pricing overrides for known-broken models,
and serves a dark-theme HTML dashboard with daily/weekly/monthly views,
cron-job attribution, model/provider/platform breakdowns, top sessions,
alerts, and a 30-day forecast.

## When to load this skill

- User says "what did I spend yesterday / this week / this month"
- User asks "which cron job is most expensive" or "why is X model so costly"
- A new model appears in the cost report and the rate looks wrong
- User wants to add a budget threshold, cost alert, or new metric
- The dashboard is broken (404s, missing tabs, blank charts)
- A session is suspected of runaway cost or excessive retries

## Support files

- `references/data-sources.md` — `state.db` schema, cron jobs schema,
  pricing engine internals, query templates
- `references/pricing-engine-quirks.md` — running ledger of known-broken
  models, how to spot new ones, the four cost-source modes
- `references/state-db-schema.md` — state.db tables, columns, and the
  fields analytics queries need. Read this before writing a new
  analytics engine.
- `references/pricing-rates.md` — verified $/M rates for models that
  appear in your install, with sources. Use as a reference when
  adding new overrides.
- `references/dashboard-components.md` — v2 dashboard HTML/CSS/JS structure:
  design tokens, layout sections, chart configs, formatters, and pitfalls
  for modifying the dashboard. Read before editing `dashboard.html`.
- `references/neuralwatt-api.md` — NeuralWatt API reference: endpoints,
  auth, consumed vs charged energy, integration file locations, and
  troubleshooting the $0.00 cost for GLM-5.2 sessions.
- `scripts/verify_spend.py` — pre-flight check (run after editing the
  engine or overrides; can be wired as a cron health probe)
- `scripts/find_unpriced_models.py` — scan state.db for models with
  no usable pricing data (or wildly out-of-band stored rates). Prints
  a table sorted by token volume so you know which to add to
  `pricing_overrides.json` next.
- `templates/pricing_overrides.json` — boilerplate for adding new model
  rate fixes

## What ships

```
~/.hermes/
├── spend/
│   ├── spend_engine.py         # Core analytics module (importable)
│   ├── neuralwatt_spend.py     # NeuralWatt API fetcher (quota + energy)
│   ├── hermes-spend            # Top-level CLI (also at ~/.local/bin/)
│   ├── refresh_spend.py        # Pre-renders 1d/7d/30d/90d JSONs + NeuralWatt
│   ├── send_digest.py          # Formats & sends daily digest
│   ├── pricing_overrides.json  # Model rate overrides + subscription_models + subscription_providers
│   ├── openrouter_billing.py   # OpenRouter /key + /credits snapshot → openrouter_ledger.jsonl
│   ├── nanogpt_billing.py      # NanoGPT price list + balance → route_rates_nanogpt.json
│   ├── openrouter_ledger.jsonl # Billed-usage snapshots (one line per refresh, mode 600)
│   ├── route_rates_nanogpt.json # Provider price table applied to $0-stored NanoGPT rows
│   ├── dashboard.html          # Glassmorphism dark-theme dashboard (v2, redesigned Jun 18 2026)
│   ├── dashboard_v1.html       # Backup of pre-redesign dashboard (original dark theme)
│   ├── spend_1d.json           # Pre-rendered analytics (1 day)
│   ├── spend_7d.json           # Pre-rendered analytics (7 days)
│   ├── spend_30d.json          # Pre-rendered analytics (30 days)
│   ├── spend_90d.json          # Pre-rendered analytics (90 days)
│   ├── spend.json              # Default 30d (CLI compat)
│   ├── spend_meta.json         # Generation timestamp + sizes + NeuralWatt summary
│   └── neuralwatt_data.json    # NeuralWatt quota + energy (refreshed with spend)
├── scripts/
│   ├── cron_spend_refresh.sh     # No-agent cron wrapper
│   └── publish_spend_dashboard.sh # Publish to pgs.sh (no-agent)
└── cron/                       # Three jobs registered (see below)
```

## Cron jobs

- **`Spend Data Refresh`** (`a904690232a4`) — `19,49 * * * *`, no-agent.
  Runs `refresh_spend.py` which writes all four period JSONs. No LLM
  session spawned — pure Python.
- **`Publish Spend Dashboard to pgs.sh`** (`2ea4413440e6`) — `24,54 * * * *`,
  no-agent. Runs `publish_spend_dashboard.sh` which rsyncs `dashboard.html`
  (as `index.html`) + all period JSONs to `pgs.sh:/spend`. 5-min offset after
  data refresh ensures fresh JSONs are always published. Silent on success
  (watchdog pattern). Public URL: https://your-site.pgs.sh
  NOTE: pgs.sh is a pico+ service (free tier removed Aug 1 2026; writes
  fail with `sql: no rows in result set` without an active subscription).
  Jason's pico+ runs through Aug 2027, paid yearly via Lemon Squeezy.
- **`Spend Daily Digest`** (`7cf75be4e886`) — 8am ET daily, agent mode.
  Reads the latest JSONs (including NeuralWatt energy data) and sends
  a Discord digest to the home channel. Prompt updated Jul 1 2026 to
  not reference `send_message` (auto-delivered via `deliver: "discord"`).

## systemd service

- **`spend-dashboard.service`** at `~/.config/systemd/user/` runs
  `python3 -m http.server 9120` as a user service. Started with
  `systemctl --user enable --now spend-dashboard.service`. Linger is
  enabled (required for the service to survive logout). Status:
  `systemctl --user status spend-dashboard.service`. Reload after
  edits: `systemctl --user daemon-reload && systemctl --user restart
  spend-dashboard.service`.

## Legacy session filter

`build_analytics()` excludes legacy cron sessions by default. A legacy
session is one where:

```sql
source = 'cron'
AND (title IS NULL OR title = '')
AND id NOT LIKE 'cron\_%' ESCAPE '\'
```

These are pre-April 2026 sessions that pre-date the
`cron_<jobid>_<timestamp>` ID format. They cannot be attributed to
specific jobs and frequently carry bad pricing-engine data. Filter
defaults to ON; pass `--include-legacy` to the CLI or set
`filter_legacy=False` in `build_analytics()` to see them.

The filter affects 30d/90d views the most (the 1d/7d views are clean
because legacy sessions are >30 days old). When the filter drops
sessions, the summary adds `legacy_sessions_dropped` so you can see
how many were excluded.

## What the engine reads (rebuilt 2026-11-02)

The engine's numbers were badly wrong before this rebuild (7d showed $227 when the real marginal spend was ~$195 with a completely different mix). Rules it now follows, each fixing a measured error:

1. **Every profile's state.db.** `_state_dbs()` = `~/.hermes/state.db` + `profiles/*/state.db`. Kanban workers run under their profile's store; the coder profile alone was $94/7d of invisible spend. Output has `by_profile` (dashboard card, `hermes-spend --top profiles`, digest line).
2. **Cost rows come from `session_model_usage`, not `sessions`.** `sessions.estimated_cost_usd` holds the MAIN task only (verified: equal to the sum of `task=''` usage rows for 281/281 sessions); auxiliary calls (background_review, compression, vision, title_generation, approval, goal_judge) live only in usage rows. Usage rows are also per model+provider, so a session that fell back from a flat-fee lane to a paid one is priced per route instead of all at the session's nominal provider. `_rows_since()` emits one row per usage row; exactly one row per session carries `n=1`, and day/week/month/hour/platform/cron-job/profile counts use `n` so session counts stay per-session. Model/provider/task buckets count rows ("sessions using this model"). Output has `by_task`. `actual_cost_usd > 0` wins over `estimated_cost_usd` per row.
3. **Top sessions aggregate a session's rows** (`_top_add`), labelled with the most expensive model.
4. **`priced_pct` = priced rows / (priced + unpriced rows)**; the summary's `unpriced_sessions` now counts cost rows.
5. `_provider_of`: any OpenRouter base URL → `openrouter` (aux calls are recorded as provider `custom` with the OpenRouter URL); nano-gpt.com → `nanogpt`; other custom routes → `custom:<host>`.

## Flat-fee routes: `subscription_providers`

`pricing_overrides.json` → `subscription_providers` zeroes whole routes (cost $0, tokens kept, list-price value added to `subscription_avoided_cost_usd`). Each entry: `match` substrings tested against `billing_provider + billing_base_url`, optional `since`/`until` (ISO), optional `models` (exact names). Current entries:
- `api.anthropic.com` = Claude Pro via OAuth (`ANTHROPIC_TOKEN` sk-ant-oat; `ANTHROPIC_API_KEY` is empty). Hermes prices these calls at Anthropic list price ($186/7d of phantom spend before the fix). If an Anthropic API key is ever configured, add `until`.
- `solstice` = Gemini per-user-quota OAuth subscription.
- `api.kimi.com/coding` / `kimi-coding` = Kimi Code membership (5-hour quota). Also neutralises the Aug 11 2026 $350,925 bogus `kimi-k3` row.
- Any model ending `:free` is treated as free.
Hermes core only knows `openai-codex` as subscription-included (`resolve_billing_route`), so every other OAuth plan arrives priced; fix it here, not by editing stored rows.

## Provider price lists: `route_rates_<name>.json`

Hermes stores $0 for most NanoGPT calls (no price table for that route), and NanoGPT is pay-as-you-go since July 2026, so that was real unrecorded spend (~$40/7d, reviewer/researcher Gemini 3.8 Flash and Kimi K3.1 Pro). `nanogpt_billing.py` fetches `GET https://nano-gpt.com/api/v1/models?detailed=true` (prices per M; cache prices are quoted PER 1K and are multiplied by 1000) and `POST /api/check-balance` (header `x-api-key`) into `route_rates_nanogpt.json`. The engine applies a route table only to rows whose stored cost is 0 and whose provider/base URL matches the table's `match`; cost source `route-rate` ("Provider price list" in Cost Sources). Add another provider by writing another `route_rates_<name>.json` with the same schema (`match`, `rates: {model: {input, output, cache_read, cache_write}}`).

## OpenRouter reconciliation (billed vs estimated)

Hermes prices OpenRouter from the models API list price and never records OpenRouter's billed cost, although every response carries `usage.cost` (verified 2026-11-02). Many things also call OpenRouter outside any Hermes session with the same key (shared by every profile's .env and the Home Assistant unit): cron gate scripts (`jev_*`, `newsletter_digest`, `hn_enriched`, `vault_forward_sorter`, `nightly_review_advisor`, `check_new_ai_models`), TTS bridges (`openrouter_tts`, `wyoming-harper-tts`), Home Assistant, Fusion. On 2026-11-01 OpenRouter billed $36.38 while Hermes sessions recorded $11.77.

- `openrouter_billing.py` (run by `refresh_spend.py` before every build) appends `GET /api/v1/key` (lifetime `usage`, `usage_daily`/`weekly`/`monthly`, all UTC; week starts Monday) plus `GET /api/v1/credits` (account-wide, includes other keys) to `openrouter_ledger.jsonl` (mode 600).
- `_openrouter_billed_by_day()` turns snapshots into exact per-UTC-day amounts: midnight lifetime anchor = `usage - usage_daily` (and `usage - usage_weekly` for the Monday, `usage - usage_monthly` for the 1st, so a fresh ledger already knows the month to date). billed(D) = anchor(D+1) − anchor(D); multi-day gaps are spread evenly and flagged `exact: false`; today = latest `usage_daily`.
- For each ledger day fully inside the window (plus today), the engine books `billed − Hermes OpenRouter estimate − fusion_logged` as provider row **"OpenRouter unattributed (billed − estimated)"**, so OpenRouter totals equal the bill. Session estimates are bucketed by session START day, so a session crossing midnight shifts a little between days; the window total is right. Days before the ledger started (2026-11-01) are not adjusted.
- `summary.openrouter` carries `billed_usd`, `estimated_on_reconciled_days_usd`, `unattributed_usd`, per-day `days[]`, key today/week/month, `account_balance_usd`. Dashboard card "OpenRouter: billed vs estimated"; CLI summary and digest print it.
- Alerts: `openrouter_balance_low` (< $20, critical < $5), `route_balance_low` (NanoGPT < $5), `openrouter_unattributed` (> 30% of billed).
- Per-model attribution of the unattributed amount needs an OpenRouter **management** key: `GET /api/v1/activity` returns 403 "Only management keys can fetch activity" with the normal inference key.

## Fallback spend hides behind a subscription profile

The coder profile is pinned to `kimi-coding` but has `fallback_providers: openrouter z-ai/glm-5.3`. When the Kimi Code 5-hour quota runs out (log: `429 ... You've reached your 5-hour usage limit` then `Auxiliary client: PAID lane engaged`), kanban tasks silently continue on OpenRouter: $154 between Oct 25 and Nov 1. Usage rows attribute it correctly (provider `openrouter`, profile `coder`); session-level rows would have filed it under kimi-coding and zeroed it. Check `profiles/coder/logs/agent.log` for the 429 → fallback pair when coder spend appears.

## Pricing engine — known bad-data timeline

Found via the dashboard while building this skill. The pricing engine
in `agent/usage_pricing.py` caches pricing metadata per model at first
encounter. When that fetch returns garbage (e.g. $320/M for a $0.20/M
model), every subsequent session using that model name gets the bad
rate baked into `sessions.estimated_cost_usd`. Documented bursts:

| Date | Model(s) | Symptom | Override fix |
|---|---|---|---|
| Apr 17 2026 | `alibaba/qwen3.6-35b-a3b` | $320/M (one session = $561K) | $0.20/$0.60 |
| May 23 2026 | `hermes-medium` | $20K from 355 sessions (~$57/sess) | $0.20/$0.60 |
| May 24-25 2026 | `mimo-v2.5-pro` (no prefix) | $79K from 3 sessions | $0.10/$0.30 |
| Apr-May 2026 | `qwen/qwen3.5-397b-a17b-thinking` | $134/M (2700 sessions = $22K) | $0.39/$2.34 |
| Apr-May 2026 | `google/gemini-3-flash-preview-thinking` | $522/M (4 sessions = $6.6K) | $0.50/$3.00 |
| Apr-May 2026 | `kimi-k2.6-precision` | $108/M (312 sessions = $3.8K) | $0.68/$3.41 |
| Apr-May 2026 | `z-ai/glm-5.1` | $0.59/M (under-priced, real is $0.98/M) | $0.98/$3.08 |
| Jul 2026 | `GLM-5.2`, `glm-5.2`, `zai/GLM-5.2`, `z-ai/glm-5.2`, `zai-org/GLM-5.2-FP8` | `zai/GLM-5.2` stored $1.2M for 12 sessions (~$97/M); bare names ~$0.012/M; FP8 unpriced | $1.40/$4.40, cache_read $0.26 |
| Jul 2026 | `openai/gpt-5.6-sol` | Unpriced (0 stored cost, 5 sessions) | $5.00/$30.00, cache_read $0.50 |
| Jul 2026 | `MiniMax-M3` | Unpriced (0 stored cost, 14 sessions, 64M tokens) | $0.30/$1.20, cache_read $0.06 |
| Jul 2026 | `deepseek/deepseek-v4-pro` | Unpriced (0 stored cost, 6 sessions) | $0.435/$0.87, cache_read $0.003625 |
| Jul 2026 | `zai-org/GLM-5.2-FP8` | Unpriced (0 stored cost, 1 session) | $1.40/$4.40, cache_read $0.26 |
| Jul 28 2026 | `deepseek-ai/DeepSeek-V4-Pro` (Crusoe) | $46,783 stored for 1 session (~$303/M) | $1.74/$3.48, cache_read $0.15 |
| Jul 29 2026 | `zai/GLM-5.2` (Crusoe) | $9,012,710 stored for 91 sessions (~$97/M) | Already in known_bad_models, $1.40/$4.40, cache_read $0.26. NeuralWatt sessions zeroed (energy-billed). |
| Jul 30 2026 | `google/gemini-2.5-flash` | $15,524 stored for 1 Welcome Bot session (17.5K tok, ~$884K/M) | $0.30/$2.50, cache_read $0.03 (verified via OpenRouter API Jul 31 2026) |
| Aug 11 2026 | `Kimi-K3` (capitalized, wafer.ai route) | $518K stored for 2 sessions | $3/$15, cache_read $0.30 (capital-K key — exact match missed lowercase `kimi-k3`) |
| Aug 8 2026 | `gpt-5.6-terra-pro` (OpenAI direct) | $218K stored for 1 session | $2.50/$15, cache_read $0.25 (OpenAI official Terra pricing) |
| Aug 15 2026 | `deepseek-v4-pro`, `deepseek-v4-flash` (DeepSeek direct) | Engine stored costs drift from official rates | Added to known_bad with PHASED overrides: official rates until Aug 16 16:00 UTC 2026, then DeepSeek's new peak/off-peak schedule (see `references/pricing-rates.md`) |
| Aug 16 2026 | `deepseek/deepseek-v4-flash`, `deepseek/deepseek-v4-flash-latest` (OpenRouter) | OR reprice ahead of the DeepSeek peak/off-peak switch (detected by OpenRouter DeepSeek Price Watch monitor): flash $0.06426/$0.12852 → $0.06146/$0.12292 (cache read $0.0028 → $0.012292); latest $0.0675/$0.135 → $0.06706/$0.13412 (cache read → $0.013412). Both now price cache reads at 20% of input. `-0731` ($0.14/$0.28) and `v4-pro` ($1.168/$2.336) unchanged. | Updated flat overrides (dormant — fire only for zero-cost sessions) |
| Nov 2026 | `deepseek-v4.1-flash-1017` (Vultr) + `deepseek/deepseek-v4.1-flash-1017` (OR route, dormant) | Unpriced — the new default lane recorded $0.00 | $0.15/$0.60, cache_read $0.15. Cache hits CONFIRMED billed at the full input rate — `/v1/usage` reports one undifferentiated input bucket and a full day's invoice matched the full-rate estimate exactly, so 0.15 is actual, not worst-case. Caveat the lane choice: flat cache pricing makes this lane ~12x pricier than a cached-discount lane on cache-heavy workloads (SKILL.md § Cache-mix pricing) |
| Nov 1 2026 | `deepseek/deepseek-v4.1-flash-1017` on OpenRouter (replacement default lane) | Not bad data — the lane that replaced Vultr the same day | $0.30/$1.20, cache_read $0.006 per live `/v1/models`. Verified with a 2-call 1959-token probe pinned to `provider.order: [crusoe/fp8, cloudflare]`: served by Crusoe, cached=1920/1959 on the repeat, effective prompt cost ~$0.013-0.016/M — the cached tier is real on that upstream, not just advertised. Same 124.7M-token workload that cost $18.98 on Vultr lands near $1.60 here |

`scripts/find_unpriced_models.py` lists current models by cost/M and
flags any that look out-of-band. Run it after upgrading Hermes to
catch new bad-data episodes.

## Cost formula (override paths)

When an override fires (model is in `known_bad_models` OR has a rate
but no stored cost), `_compute_session_cost` uses:

```
cost = inp * input_rate
     + cache_read * cache_read_rate   # defaults to input_rate
     + cache_write * (input_rate * 1.25)
     + output * output_rate
```

**`cache_read_tokens` MUST be included.** 95% of the workhorse model's
volume is cache reads — ignoring them undercounts by 5-20x.

**Per-model `cache_read` rate:** Models with aggressive cache discounts
(GPT-5.6 Sol: 10% of input, MiniMax-M3: 20%, DeepSeek V4 Pro: <1%,
GLM-5.2: ~19%) can now specify a `"cache_read"` field in
`pricing_overrides.json`. When absent, cache_read defaults to the full
input rate (worst-case, safest for unknown models).

If you ever switch to per-provider pricing, `cache_read` for
Anthropic routes should be `0.1 * input_rate` not `1.0 * input_rate`
(Anthropic's cache discount). Until then, the worst-case full-rate
is the safer default for NanoGPT/OpenRouter pass-through.

## Override matcher — exact match only

`_find_override_rate` and `_is_known_bad_model` use **exact model
name match** (not substring). The substring approach broke when
`mimo-v2.5-pro` in overrides accidentally also matched
`xiaomi/mimo-v2.5-pro` (the correctly-priced workhorse), corrupting
its stored data. Substring also has fragile edge cases (which side
is the boundary, what about `mimo-v2.5-pro-precision`).

Trade-off: the user has to enumerate every model variant. That's
fine because bad-pricing models are rare and the list is small
(~12 entries in `pricing_overrides.json`). When adding a new model
to overrides, list it with its full provider-prefixed name (e.g.
`xiaomi/mimo-v2.5-pro` AND bare `mimo-v2.5-pro` are separate keys).

## CLI

```bash
# Quick views
hermes-spend                       # default 30d summary
hermes-spend --days 7              # last week
hermes-spend --week                # this calendar week (Mon → today)
hermes-spend --month               # this calendar month (1st → today)

# Top-N tables
hermes-spend --top jobs -n 20      # top 20 cron jobs by cost
hermes-spend --top models          # top 10 models by cost
hermes-spend --top providers       # by provider (NanoGPT, OpenRouter, ...)
hermes-spend --top platforms       # by source (cron, discord, cli, ...)
hermes-spend --top sessions        # top 10 most expensive sessions

# Special views
hermes-spend --alerts              # show only alerts
hermes-spend --json                # raw JSON to stdout
hermes-spend --refresh             # write spend.json for the dashboard

# Override behavior
hermes-spend --no-recompute        # use stored cost verbatim (no overrides)
hermes-spend --include-legacy     # include pre-April 2026 legacy cron
                                    # sessions (NULL title + non-cron_ ID).
                                    # Off by default.
```

## Dashboard

Serve locally:

```bash
cd ~/.hermes/spend && python3 -m http.server 9120 --bind 127.0.0.1
# Open http://127.0.0.1:9120/dashboard.html
```

The dashboard (v2 — glassmorphism redesign, Jun 18 2026):
- Loads `spend_{1,7,30,90}d.json` on tab click (Today / 7 days / 30 days / 90 days)
- Auto-refreshes every 60s; data refreshed by cron every 30min
- **KPI cards** (6): total cost (with trend delta pill ▲/▼ %), daily avg,
  projected monthly, tokens (compact: `47.67M`), cache hit rate, sessions —
  glassmorphism cards with staggered entrance animation and hover lift
- **Daily cost chart**: gradient-filled area chart (Chart.js line with `fill: true`,
  not bars). Rich tooltips show cost + sessions + tokens per day.
- **Hour heatmap**: 24-cell CSS grid with color intensity by cost, floating
  hover tooltips (custom HTML + JS, not Chart.js). Legend bar below.
- **Cost Sources panel** (new): stored vs override-recomputed vs known-bad vs
  unpriced session counts with colored bars. Plus cache hit %, avg $/session,
  avg $/1M tokens at the bottom.
- **Tables**: top 20 cron jobs (with gradient `%` bars), top 15 models,
  providers, platforms, top 20 sessions (now includes Platform column).
  All tables wrapped in `.table-wrap` for mobile horizontal scrolling..
  All tables wrapped in `.table-wrap` divs with `overflow-x: auto` for
  horizontal scrolling on mobile (min-width: 360px, momentum touch scroll).
- **Alert banner**: budget threshold + job-cost-concentration warnings
- Period tabs: segmented control with gradient active state + glow
- Design: `backdrop-filter: blur()` glassmorphism, radial ambient glow,
  pulsing live status indicator, tabular-nums everywhere

**Before redesigning/building the dashboard from scratch**, check whether the
existing one already covers the spec. The dashboard has been in place since
Jun 10 2026 with all data sources wired up. A `clarify` call saved a full
rebuild in one session — the user just wanted a visual refresh.

**Public URL:** `https://your-site.pgs.sh` — active.

Deployed to pico.sh pages (pgs.sh) via `publish_spend_dashboard.sh`:
1. Stages `dashboard.html` (as `index.html`) + all `spend_*.json` to `/tmp/spend-deploy/`
2. `rsync --delete -rq --no-compress` to `pgs.sh:/spend`
3. Silent on success (watchdog pattern)

pgs.sh requires an active pico+ subscription for writes (see the cron
section note). Verify writes with `ssh pgs.sh ls` + a probe upload;
verify subscription with `ssh pico.sh user` (4th line = expiration).

pgs.sh supports password protection (interactive only):
```bash
ssh pages@hermez.pico.sh access password spend
```

Alternatively, route through Cloudflare tunnel (`~/.hermes/spend/` is a
static directory — `caddy file-server` or `python3 -m http.server` both
work as origin).

### Visual verification (screenshots on Aurora)

To capture a screenshot of the dashboard for visual QA:

```bash
~.local/bin/google-chrome --headless --disable-gpu --no-sandbox \
  --hide-scrollbars --window-size=1480,2600 \
  --screenshot="$HOME/Downloads/dashboard.png" \
  "http://127.0.0.1:9120/dashboard.html"
```

**Chrome flatpak sandbox restriction:** `--screenshot` can only write to
`xdg-download` (`~/Downloads/`), `xdg-documents` (`~/Documents/`),
`xdg-pictures` (`~/Pictures/`), or `xdg-videos`. Writing to `~/.hermes/`
or `/tmp/` silently fails with "No such file or directory" — the flatpak
sandbox doesn't expose those paths. Check `flatpak info --show-permissions
com.google.Chrome` for the full filesystem list.

## Pricing overrides

`~/.hermes/spend/pricing_overrides.json` lets you fix known-bad pricing
data without touching historical session rows. Schema:

```json
{
  "overrides": {
    "<model-substring>": {
      "_note": "Why this override exists",
      "input": 0.20,
      "output": 0.60
    }
  },
  "known_bad_models": ["<model-substring>"],
  "budget_thresholds_usd": {
    "daily_warn": 5.0,
    "daily_critical": 20.0,
    "monthly_warn": 100.0,
    "monthly_critical": 300.0
  }
}
```

Override rules (`build_analytics` in `spend_engine.py`):
1. If `model` is in `known_bad_models` AND an override entry exists for
   the exact model name → recompute cost from scratch using
   `inp * input_rate + cache_read * cache_read_rate + cache_write * (input_rate * 1.25) + out * output_rate`
   (replaces stored cost even if stored > 0).
2. Else if `stored_cost > 0` → use stored cost as-is.
3. Else if no stored cost but an override entry exists for the exact
   model name → recompute.
4. Else → mark as `unpriced` (visible in `summary.unpriced_tokens`).

Schema (with optional `cache_read` field for models with cache discounts):

```json
{
  "overrides": {
    "<model-name-exact>": {
      "_note": "Why this override exists",
      "input": 5.00,
      "output": 30.00,
      "cache_read": 0.50
    }
  },
  "known_bad_models": ["<model-name-exact>"],
  "budget_thresholds_usd": {
    "daily_warn": 5.0,
    "daily_critical": 20.0,
    "monthly_warn": 100.0,
    "monthly_critical": 300.0
  }
}
```

The `cache_read` field is optional. When absent, cache_read tokens are
charged at the full `input` rate (worst-case default, safest for unknown
models). When present, cache_read tokens are charged at the specified
rate instead. This matters for models with aggressive cache discounts:
GPT-5.6 Sol (10% of input), MiniMax-M3 (20%), DeepSeek V4 Pro (<1%),
GLM-5.2 (~19%). Without a `cache_read` override, these models would be
overcounted 5-10x since 90%+ of their token volume is cache reads.

**Matching is EXACT** — the override key must equal the model name
byte-for-byte. See the pitfall at the bottom of this skill for the
incident that drove this design. Also watch for case variants
(`Kimi-K3` vs `kimi-k3` both exist in session data).

## Phased / time-of-day overrides

As of Aug 2026, override entries can carry a `phases` list instead of
flat rates. Each phase matches a time range by the session's
`started_at`, and can itself be flat (`input`/`output`/`cache_read`) or
peak/off-peak (`peak` + `off_peak` + `peak_hours` resolved by UTC hour).
Optional phase flags: `weekends_off_peak: true` forces the off-peak rate
on weekends in the phase's `tz` (IANA name, default `Asia/Shanghai` —
DeepSeek's billing-day boundary), with `peak_hours` applying only on
weekdays. This exists for DeepSeek's peak/off-peak billing (peak/off-peak
since Aug 16 16:00 UTC 2026, weekend-wide off-peak since Aug 22 16:00
UTC 2026 — see `references/pricing-rates.md` for the schedule) and any
future time-of-day pricing. Flat entries still work unchanged.

## Subscription (flat-fee) models

`pricing_overrides.json` also supports a `subscription_models` section for
models covered by a flat-fee plan with zero marginal per-token cost (e.g.
MiMo v2.5 Pro on the $12/mo NanoGPT subscription, added Jul 2026):

```json
"subscription_models": {
  "xiaomi/mimo-v2.5-pro": {
    "plan": "NanoGPT $12/mo subscription",
    "providers": ["nano-gpt.com", "nanogpt"]
  }
}
```

Matching: EXACT model name, AND at least one `providers` substring must
appear in the session's `billing_provider`/`billing_base_url`
(case-insensitive). The provider check is what keeps paid routes on the
same model name (Nous, OpenRouter, Crof.ai, Xiaomi's own token-plan) from
being zeroed.

Sessions that match get:
- cost forced to **$0** with `cost_source = "subscription"` (shows as its
  own row in the dashboard Cost Sources panel)
- tokens still counted as usage everywhere (by_model, by_cron_job, etc.)
- `summary.subscription_sessions` / `subscription_tokens` /
  `subscription_avoided_cost_usd` — the last is what the rate tables
  WOULD have charged, useful for "is the subscription worth it" math
- excluded from unpriced counts/alerts

Currently covered: `xiaomi/mimo-v2.5-pro`, `mimo-v2.5-pro`,
`mimo-v2.5-pro-precision`, `xiaomi/mimo-v2.5` — all provider-scoped to
nano-gpt.com. Note: `mimo-v2.5-pro` via `token-plan-sgp.xiaomimimo.com`
(Xiaomi's own plan) is intentionally NOT in the subscription list.

**Triage unpriced buckets into one of three causes before pricing them**
(run `scripts/find_unpriced_models.py` first):

1. **Plan-billed** — the model is covered by a flat-fee plan on that
   route → `subscription_models` with the provider scope, NOT a rate.
   Pricing it would fabricate cost the invoice never charges.
2. **Genuinely free** (`:free` variants) → `subscription_models` too, so
   they show as avoided-cost-zero instead of unpriced alerts.
3. **Priced but unrecorded** — the provider charges but the engine
   stored nothing → a rate override with a source-checked price.

Check the route's marketplace page or the provider's pricing page before
inventing a rate; a wrong rate in `pricing_overrides.json` corrupts the
whole lane's history the same way bad engine data does.

## Cron-job attribution

Three-pass attribution for `source='cron'` sessions:

1. **Job ID from session ID** — newer sessions have IDs like
   `cron_c3538a1af6bf_20260417_100813`. The `c3538a1af6bf` segment is
   matched against `~/.hermes/cron/jobs.json[].id` to get the name.
2. **Title split** — older sessions have titles like
   `"ChangeDetection Smart Alerts · Jun 08 15:01"`. Split on ` · `
   (also tries ` — ` and ` - `).
3. **Prefix match** — for sessions with custom titles, match the longest
   known job-name prefix.

Sessions that match nothing bucket into `"(untitled cron)"`. For Jason's
current install these are mostly legacy sessions from the old
`YYYYMMDD_HHMMSS_xxxxxx` ID format (pre-April 2026) where the session
title is NULL.

**Pitfall: `source='cron'` is NOT proof a session was cron-scheduled.** An interactive
session opened around a run (desktop, notification reply, a follow-up question) can carry
source `cron` and an id prefixed `local-`, with the user's QUESTION as the title. Prefix
matching then files it under a job and it reads as "that job burned 4.1M tokens". Verified
2026-11-01: `Weekly new music digest job failure` (4.1M tokens, 90 messages, `local-` id)
was Jason asking why a job reported failure, not a broken cron run. Attribute to a job only
when the id matches `cron_<jobid>_<YYYYMMDD>_<HHMMSS>` or the title matches
`<Job name> · <Mon DD HH:MM>`; anything else is interactive spend.

### Per-run token anatomy (where cron tokens actually go)

Nearly all of a cron run's tokens are `cache_read_tokens` (90-96% measured), and total
usage ≈ turns × context size. Two numbers explain almost any expensive job:

- **Turn count** = `SELECT count(*) FROM messages WHERE session_id=?` (a 42-turn run on a
  65KB prompt is 600k+ tokens even when the final response is 600 characters).
- **Baseline context** = `**Prompt Characters:**` in the run's
  `cron/output/<job_id>/<timestamp>.md`. That line includes skills injected WHOLE at run
  time, so a job listing three skills can open at 65KB (~16k tokens) before doing anything.

Project monthly usage as `wakes/month × tokens/run`; for gated jobs the wake ratio comes
from run files, not the schedule (an hourly job with `wakeAgent=false` on most ticks wakes
a handful of times a month).

### Cache-mix pricing dominates lane choice

A provider's list prompt price is the wrong number for comparing lanes. With
prompt caching on, 95-99% of a lane's input volume is cache reads, so the
effective rate is `hit_rate × cache_rate + (1 − hit_rate) × input_rate`.
Compute that from real session data (`input_tokens` + `cache_read_tokens`)
before declaring a lane cheap: a $0.15/M lane that bills cache hits at full
input rate loses to a $0.30/M lane with a $0.006/M cached rate by ~12x on the
same workload. Source the rates from the provider's live `/v1/models` pricing
block, not from `pricing_overrides.json` — overrides go stale when providers
reprice, and a stale rate understates the lane's history exactly like bad
engine data does.

### Interactive-session token anatomy (same math as cron runs)

Interactive spend = turns × per-call context. To split a session's per-call
input into base and transcript: replay `messages` in `session_id` order,
cumulative `(content + tool_calls + api_content)` chars ÷ 4 up to each
`assistant` row is that call's transcript estimate; billed-per-call minus it
is base context (system prompt + skills index + tool schemas + memory, ~36K
tokens on this install). The two levers:

1. **Compaction threshold.** The default 0.6 threshold against a 1M-token
   context window triggers compression at 629K, so a long transcript pays full
   size on hundreds of calls before compacting. Lower one lane with
   `compression.model_thresholds` using a provider-scoped key
   (`"<provider>:<substr>"`). Note the small-window floor: contexts under 512K
   tokens are floored raise-only at 0.75, so fractional thresholds below 0.75
   only bite on ≥512K windows.
2. **Large tool results replay on every subsequent call** — one 50K-char
   terminal dump rides along for the rest of the session at full per-token
   price each call. Prefer targeted reads over full-file dumps in long
   sessions.

## Performance

`state.db` is a 4GB SQLite file with 25k+ sessions and 159k+ messages.
Opening read-only and querying the `sessions` table directly is fast
because of the implicit rowid primary key and the existing indexes.

Refresh times (measured on Jason's install):

| Window | Sessions | Time    |
|--------|---------:|--------:|
| 1d     | ~370     | 12ms    |
| 7d     | ~2,600   | 63ms    |
| 30d    | ~11,000  | 255ms   |
| 90d    | ~25,700  | 1,028ms |
| All 4  | —        | ~1.6s   |

The 30min refresh cron adds ~48 invocations/day × 1.6s = 77s of compute
per day. No LLM session is spawned (no-agent mode), so this is pure
Python overhead.


## Extended Reference

Load `references/extended-reference.md` when the task requires any of these advanced or less-common topics:

- Common tasks
- Common Waste Patterns
- NeuralWatt Energy Integration
- Pitfalls
- Change log (session-by-session)

Keep the common operational path in this file; use the reference for the detailed continuation.
