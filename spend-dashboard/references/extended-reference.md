# Extended Reference: Common tasks

This file contains detailed material moved from `SKILL.md` for progressive disclosure. Load it when the task needs one of the sections listed below.

## Common tasks

### "Why is yesterday so expensive?"

```bash
hermes-spend --days 1 --print daily    # see daily cost bars
hermes-spend --top sessions --days 1   # find the expensive session
```

### "Which cron job is the most expensive?"

```bash
hermes-spend --top jobs -n 10 --days 30
```

The bar is cost. The number after it is `sessions` (run count). The
`tok/run` column shows average tokens per run.

### "Add a pricing override for a new model"

See `references/pricing-engine-quirks.md` for the full diagnosis flow
and the running list of known-broken models. Short version:

1. Find the model name in `spend_<period>d.json → by_model[]` (the
   `key` field is the exact string used in `sessions.model`).
2. Look up the rate on the provider's pricing page
   (https://openrouter.ai/models is the most comprehensive).
3. Add to `~/.hermes/spend/pricing_overrides.json` using the **exact**
   model name as the key (no substring):
   ```json
   "<exact-model-name>": {
     "_note": "What went wrong and where you got the rate from",
     "input": 0.X,
     "output": 0.Y
   }
   ```
4. If the stored cost is non-zero but wrong, also add the model name to
   `known_bad_models` to force recompute even when stored > 0.
5. Run `hermes-spend --refresh` (or wait for the 30min cron).
6. Verify: `python3 ~/.hermes/skills/spend-dashboard/scripts/verify_spend.py`

**Spotting new bad-pricing events:** look for any model where
`cost / tokens > $1/M` in the breakdown but the model is supposed to
be cheap (mimo, deepseek-flash, qwen3.5-35b-a3b, etc.). Bad periods
are date-bounded bursts — query the DB to find when the burst
happened (see the example in the recipe below).

### "Add a new metric to the dashboard"

Three places to touch, in order:

1. **`spend_engine.py → build_analytics()`** — compute the metric and
   add it to the returned dict (under a new key, e.g. `by_skill`).
   Don't break the existing top-level keys; the dashboard relies on them.
2. **`refresh_spend.py`** — no change needed; it calls `build_analytics`
   for all periods and writes the result. Run it to regenerate.
3. **`dashboard.html`** — add a new section: card / table / canvas.
   See `references/dashboard-components.md` for the full design system
   (tokens, layout grid, CSS classes, chart patterns). Add a `renderXxx()`
   function and call it from `render()`.

After editing, run `python3 ~/.hermes/skills/spend-dashboard/scripts/verify_spend.py`
to confirm nothing's broken. The verify script catches missing keys,
import errors, and engine failures.

### Stop the refresh cron temporarily

```bash
hermes cron pause a904690232a4
```

### Get an immediate digest

```bash
~/.hermes/spend/send_digest.py --days 1
~/.hermes/spend/send_digest.py --target discord --days 7
```

### Author a digest from JSON directly

When the cron prompt asks you to read the spend JSONs and produce a
digest (rather than running `send_digest.py`), the four pre-rendered
files in `~/.hermes/spend/` are the source of truth. A 3-4 sentence
digest pulls from these fields:

```bash
# 1. Total cost yesterday (from spend_1d.json)
jq '.summary.total_cost_usd' ~/.hermes/spend/spend_1d.json

# 2. Single most expensive cron job — sort by_cron_job array (NOT top_sessions!)
jq '[.by_cron_job[] | {name: .key, cost: .cost}]
   | sort_by(.cost) | reverse | .[0]' ~/.hermes/spend/spend_1d.json

# 3. Projected monthly burn — there is NO .forecast field in the JSON.
#    Compute from spend_meta.json periods: (7d_cost / 7) * 30
#    or compare against the trailing 30d average for trend context.
jq '.periods[] | select(.days == 7) | .cost_usd' ~/.hermes/spend/spend_meta.json
jq '.periods[] | select(.days == 30) | .cost_usd' ~/.hermes/spend/spend_meta.json

# 4. Active alerts — there is NO .alerts field in the JSON either.
#    The CLI has `hermes-spend --alerts` but it requires spawning a
#    subprocess. For a 4-sentence digest, "No active alerts" is the
#    safe default when no alert signal is visible in summary.unpriced_sessions
#    or summary.legacy_sessions_dropped spikes.
jq '.summary.unpriced_sessions' ~/.hermes/spend/spend_1d.json
```

**The `.forecast` and `.alerts` fields documented in earlier versions
of this recipe do not exist in the current JSON output** — only
`generated_at`, `period`, `summary`, `daily`, `weekly`, `monthly`,
`by_model`, `by_provider`, `by_platform`, `by_cron_job`, and
`top_sessions` are present. Earlier versions of this skill pointed to
those phantom fields; the recipes above compute the same values from
fields that actually exist. If a future engine version adds
`.forecast` and `.alerts` to the JSON output, update the recipes
to prefer those (cheaper than the manual computation).

**Critical shape gotcha — `by_cron_job` is an ARRAY of objects,
not a dict keyed by job name.** Each element is `{key: "<job name>",
sessions, tokens, cost, models, ...}`. So `.by_cron_job | to_entries`
returns numeric indices (0, 1, 2...) and the job name lives in
`.key`. The same applies to `by_model`, `by_provider`, `by_platform`.
A `jq '.by_cron_job["Job Name"]'` query returns nothing silently
(no error) — the digest just appears blank. Use `select(.key == ...)`
or iterate the array (see the recipe above).

**"Most expensive cron job" vs "most expensive session" can be
wildly different numbers.** `by_cron_job[]` only includes sessions
with `source='cron'` AND a resolvable job name. `top_sessions[]`
covers all sessions including interactive Discord conversations. A
single interactive Discord session can spend $0.47 in one shot —
orders of magnitude more than any cron job — so when the digest asks
for the top cron, use `by_cron_job`, not `top_sessions`. The CLI
command `hermes-spend --top jobs` does the same filtering
automatically.

**Delivery — `send_message` is NOT a tool in cron context.** Cron
prompts often say "Use `send_message` with target `discord` to
deliver." That tool does not exist in cron sessions — the scheduler
auto-delivers the agent's final response to the job's `deliver`
target. Write the digest as your final response and the system
handles delivery. See `cron-debugging` skill → "Double-Delivery
Fix" for the inverse problem (don't have the agent call send_message
AND let the scheduler auto-deliver — pick one).

**Self-referential quirk.** It's not unusual for the "Spend Daily
Digest" cron itself to be the top of `by_cron_job[]`. The digest
job typically does more work than most other crons (reads four
JSONs, formats them) so it lands at the top with ~$0.08/run. Don't
be alarmed — that's just the cost of the digest you're producing.

### What's the cost if I switch model X to Y?

Not directly supported — but you can look at:
- `by_model` table to see what fraction of cost model X represents
- `top_sessions` to see how big typical sessions for X are
- Run an experimental session, then check the spend diff

### "Diagnose a dashboard that's showing wrong numbers"

```bash
# 1. Compare with vs without overrides
hermes-spend --days 7 --top models
hermes-spend --days 7 --top models --no-recompute
# If they differ on a model, that model has an active override

# 2. Check the raw DB
sqlite3 ~/.hermes/state.db "SELECT model, COALESCE(actual_cost_usd,estimated_cost_usd) cost, input_tokens+output_tokens tok FROM sessions WHERE started_at > strftime('%s','now','-7 days') AND model LIKE '%<broken_substring>%' LIMIT 5"

# 3. Verify install
python3 ~/.hermes/skills/spend-dashboard/scripts/verify_spend.py
```

## Common Waste Patterns

When the dashboard shows one job dominating the cost, the cause is
usually one of these anti-patterns. The first is the single biggest
cost lever in the entire system.

### The LLM Formatter Anti-Pattern — "format the script output above"

**Symptom:** A cron job has a pre-run script that already produces
the final result (or already handles alerting/state changes on its
own), but the job prompt says something like:

> Format the X results from the pre-run script output below. If
> healthy, respond with a brief one-line confirmation. If there are
> errors, include the full error details.

The LLM call:
- Reloads the same system prompt + skills the script's interpreter had
- Re-runs the same `curl` / `podman` / `docker` checks the script just did
- Outputs a rephrasing of the script's one-line result
- The output is written to `~/.hermes/cron/output/<job_id>/` where nobody reads it
- `deliver` is usually `local` so the message goes nowhere anyway

**Why it happens:** When a watchdog-style job is created, the script
handles the real work (restart, alert) and the LLM was added to
"produce a nice human report" — but the LLM is called every 5 min
producing the same one-liner. Easy to miss in the dashboard because
the LLM *is* doing what it was told, it's just that what it was told
to do is worthless.

**Detection recipe:**

```bash
# 1. Find jobs where the prompt is just a formatter
hermes-spend --days 7 --top jobs -n 20
# Look for high runs/day with low $/run — that's the signature.
# A job doing 200+ runs/week at <$0.01/run is almost always a formatter.

# 2. Confirm the script already alerts / runs the final action
grep -E 'def send_alert|def main|smtplib|AgentMail|requests\.post' \
  ~/.hermes/scripts/<script>.py
# If the script has its own alert path, the LLM's "format the output"
# job is the only redundant step.

# 3. Check the deliver target
hermes cron list | grep "<job_name>"  # deliver: "local" = nobody reads output
```

**Fix — convert to `no_agent: true`:**

The scheduler has a `no_agent: true` mode for exactly this case. The
pre-run script runs, the scheduler captures its stdout, and the stdout
gets delivered (or saved) — no LLM session spawned.

The `cronjob` tool's `update` action DOES accept `no_agent` as a
parameter (verified 2026-06-11 against `0abfe4867636`). One call:

```python
cronjob(
    action="update",
    job_id="JOB_ID",
    no_agent=True,
    prompt="",  # clear the prompt — ignored in no_agent mode but
                # leaving the old LLM prompt is confusing on later reads
)
```

Then trigger a manual run to verify behavior is unchanged:
`hermes cron run JOB_ID` (the `run` action ignores `no_agent` and
just executes the script). Check that the next scheduled run's
output file is tiny (~150 bytes — just the run-metadata header)
rather than the old ~50KB LLM-format file with the skill prompt
echoed back.

**Earlier versions of this skill recommended editing `jobs.json`
directly** to set `no_agent: true` because the tool didn't expose
the flag. That workaround is obsolete AND risky — a malformed
`jobs.json` breaks the cron system entirely. Always prefer the
`cronjob update` tool call.

**THE WATCHDOG PATTERN — make the script silent on success.**
In no_agent mode, the scheduler delivers the script's stdout verbatim
to the job's `deliver` target. If the script `print()`s "Service is
healthy" on success, you'll deliver that line 288 times/day. With
`deliver: "local"` it just fills `~/.hermes/cron/output/<job_id>/`
with noise (14k+ files in the Hindsight case). With
`deliver: "telegram"` it spams the user.

Fix: in the success path, `sys.exit(0)` without printing. Let the
failure path `print()` its reason and `sys.exit(1)`. Email/webhook
alerts (the real signal) fire from inside the script on failure.

**Concrete case (this user's install, June 2026):**

The `Hindsight Health Monitor` cron (`0abfe4867636`) ran every 5 min.
The pre-run script (`hindsight_health_check.py`) did the real work:
podman/container check, health endpoint, thread/futex deadlock
detection, auto-restart, and email alerts on failure. The LLM was
only asked to re-format the script's "Hindsight is healthy
(threads=1)" line.

| Metric | Before | After (no_agent) |
|---|---|---|
| Runs/day | 288 | 288 |
| Cost/day | $1.05 | $0 |
| Cost/week | $9.85 | $0 |
| % of weekly spend | 60.4% | 0% |
| Output files saved | 14,074 (all "healthy") | 0 |
| Restart on failure | ✓ | ✓ |
| Email on failure | ✓ | ✓ |

**Smells that often travel with this anti-pattern:**

- `deliver: "local"` paired with `schedule: "*/N * * * *"` — the LLM
  is producing output nobody reads.
- `enabled_toolsets: []` (or no toolsets) on a formatter-only prompt
  — the LLM can't *do* anything with the script output, only rephrase
  it. (Even with no toolsets, the LLM is still loaded and billed.)
- A pre-run script that ends in `sys.exit(0)` on success and
  `sys.exit(1)` on failure — confirms the script already produced
  the definitive answer.
- The script imports a `send_alert` function or calls AgentMail/SMTP
  directly — the LLM is the *only* redundant step in the pipeline.

**Related:** `cron-debugging` skill → "Cron Job Cost & Token
Optimization" → "The LLM Formatter Anti-Pattern" for the cron-design
side (including the `no_agent` conversion procedure).

### Other frequent offenders

**Idling sessions with cached system prompts.** A handful of
interactive sessions (Discord, CLI) can dominate the cache_read_tokens
column. High cache_read / (input + cache_read) ratio with low
session count = one or two fat sessions. Check `top_sessions` and
look for sessions with high `tokens` and short `messages` count.

**Pre-run scripts that make their own LLM calls.** A script may have
its own `client.chat.completions.create(...)` block to enrich data,
and that spend appears in the script's session, not the cron's.
This is harder to attribute — see `cron-debugging` →
`references/model-drift-audit.md` for the audit procedure.

**Wrong model pinned on a frequent job.** A daily digest job pinned
to a frontier model (Opus, Sonnet, GPT-5) when a cheap model
(mimo-v2.5-pro, gemini-flash-lite) would suffice. Check
`by_model` to see what model is paying for each job's runs.

## NeuralWatt Energy Integration

NeuralWatt bills on **energy (kWh)**, not per-token for energy-accounting
customers. Sessions go through as `billing_provider="custom"` with model
`glm-5.2` or `GLM-5.2`, and the Hermes pricing engine can't resolve the
NeuralWatt provider — so these sessions show $0.00 cost in state.db.

### Integration architecture (v2 — Jul 29 2026)

- **`neuralwatt_spend.py`** — standalone fetcher. Reads the NeuralWatt API
  key from `config.yaml → custom_providers[list]` (looks for `name` or
  `base_url` containing "neural"). Fetches 4 endpoints:
  - `/v1/quota` (balance, lifetime + current month usage, subscription kWh)
  - `/v1/usage/summary` (authoritative daily cost_usd, time series)
  - `/v1/usage/by-model` (per-model cost/token/energy breakdown)
  - `/v1/usage/energy` (real-time energy for today when summary lags)
  Writes `neuralwatt_data.json` with `derived.daily[]` (using actual
  cost_usd from summary) and `derived.by_model[]`.
- **`refresh_spend.py`** — imports `neuralwatt_spend` as a module and calls
  `build_neuralwatt_report(days=90)`. Writes `neuralwatt_data.json` and
  injects a `neuralwatt` summary section into `spend_meta.json`. Best-effort:
  if the API key is missing or the fetch fails, spend_meta.json still
  generates with `neuralwatt: {available: false}`.
- **`spend_engine.py`** — `_load_neuralwatt_daily()` loads daily costs from
  `neuralwatt_data.json` and merges into `by_day[]`, `summary["total_cost_usd"]`,
  and `by_provider["NeuralWatt (energy)"]`. `_load_neuralwatt_by_model()` loads
  per-model costs and merges into `by_model[]` (scaled proportionally to match
  the analytics window). NeuralWatt sessions have their per-session cost zeroed
  (`cost_src = "energy"`) to prevent double-counting with the energy merge.
- **Dashboard** — ⚡ NeuralWatt Energy panel now shows: credits remaining,
  current month cost/energy/requests, subscription kWh bar (if subscription
  active), lifetime cost/energy, effective rate ($/kWh), daily cost mini
  chart (90d), and per-model cost breakdown table. Auto-hidden if NeuralWatt
  data is unavailable. Polled every 120s.
- **`publish_spend_dashboard.sh`** — copies `neuralwatt_data.json` to pgs.sh.
- **Spend Daily Digest cron** — prompt reads `spend_meta.json → neuralwatt`
  section and surfaces NeuralWatt metrics alongside the Hermes session-based spend.

### NeuralWatt API notes

- Base URL: `https://api.neuralwatt.com/v1`
- Auth: Bearer token (API key in `config.yaml → custom_providers`)
- Quota endpoint (1 req/s rate limit): returns `balance.credits_remaining_usd`,
  `usage.lifetime.cost_usd` / `.energy_kwh`, `usage.current_month.*`, and
  `subscription.kwh_included` / `.kwh_used` / `.kwh_remaining` (null if
  PAYG, present if subscription).
- Energy endpoint: `GET /v1/usage/energy?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`
  returns daily `{date, requests, energy_kwh, energy_joules}`.
- `accounting_method` is `"energy"` for energy-accounting customers (vs
  `"token"` for token-billed customers). The dashboard shows this as a pill.
- `energy_kwh` is physical energy consumed (never discounted).
  `subscription.kwh_used` is the charged amount (may be lower if flex-tier
  `pricing_multiplier=0.5` applies). The NeuralWatt panel shows both.

### NeuralWatt cost merge into main analytics

NeuralWatt sessions appear as `glm-5.2` or `zai-org/GLM-5.2-FP8` in state.db with
`billing_provider="custom"` and $0.00 stored cost. The Hermes pricing
engine can't resolve `custom:neuralwatt`, so per-session token-based cost
is always $0.

**The NeuralWatt API `/v1/usage/summary` endpoint is the source of truth for cost.**
It returns actual charged `cost_usd` per day. The fetcher also calls
`/v1/usage/by-model` for per-model cost breakdown.

`spend_engine.py → build_analytics()` merges this data in two ways:

1. **Daily cost merge:** `_load_neuralwatt_daily()` returns a
   `{date: {cost_usd, energy_kwh, requests}}` dict. The build function
   adds these to `by_day[date]["cost"]`, `summary["total_cost_usd"]`,
   and `by_provider["NeuralWatt (energy)"]`.

2. **Per-model cost merge:** `_load_neuralwatt_by_model()` returns a
   list of `{model, total_cost_usd, ...}` dicts. The build function
   adds these costs to `by_model[model]["cost"]`, scaled proportionally
   to match the analytics window (90d fetch → 1d/7d/30d windows).

**Double-counting prevention:** NeuralWatt sessions in state.db have
their per-session cost zeroed (`cost = 0.0, cost_src = "energy"`)
before any per-token overrides are applied. This prevents the GLM-5.2
per-token overrides ($1.40/$4.40) from being added on top of the
energy merge. The energy merge is the sole source of truth for
NeuralWatt costs.

This means the dashboard KPIs, daily chart, provider table, and model
table all include NeuralWatt spending via the merge. The ⚡ NeuralWatt
energy panel shows the detailed breakdown (credits, kWh, effective
rate, per-model) separately.

### Unpriced token exclusion for energy-billed sessions

NeuralWatt sessions show $0.00 stored cost in state.db because the
pricing engine can't resolve `custom:neuralwatt`. Without intervention,
the engine counts these sessions' tokens as "unpriced" — triggering
the "X% of tokens are unpriced" alert even though their real costs
are captured through the energy merge above.

The fix in `build_analytics()` detects NeuralWatt sessions by checking
**both** `billing_provider` and `billing_base_url` for "neuralwatt"
and sets `unpriced = False` for those sessions:

```python
billing_prov = s["billing_provider"] or ""
billing_url = s["billing_base_url"] or ""
is_neuralwatt = ("neuralwatt" in billing_prov.lower() or
                 "neuralwatt" in billing_url.lower())
if is_neuralwatt:
    unpriced = False
```

**Why both fields?** NeuralWatt sessions have `billing_provider = "custom"`
(not `custom:neuralwatt`) but `billing_base_url = "https://api.neuralwatt.com/v1"`.
Checking only `billing_provider` misses them. The `billing_base_url` field
is the reliable discriminator — it contains the actual API endpoint.

After this fix, the 7d unpriced ratio dropped from 67% to ~3% (the
remaining unpriced are genuinely unpriced NanoGPT/OpenRouter sessions
with no stored cost and no override).

**Generalizing to other energy-billed providers:** If you add another
energy-billing provider in the future, extend the `is_neuralwatt` check
or rename it to `is_energy_billed` and check for the new provider's
`billing_base_url`. The key principle: sessions whose costs are captured
through a provider API merge (not per-token pricing) should be excluded
from the unpriced count.

## Pitfalls

**`cost_status='unknown'` in the DB is sticky.** The pricing engine
records `cost_status` at the moment of the API call. If the engine
returned `unknown` then (bad metadata, model not in catalogue), the
`estimated_cost_usd` field stays 0 forever. The dashboard counts these
as `unpriced_sessions` and alerts when the ratio exceeds 50%. Fix via
`pricing_overrides.json` or the engine will need to be re-run for
historical sessions.

**Old cron sessions have un-parseable IDs.** Sessions from before
~April 2026 use `YYYYMMDD_HHMMSS_xxxxxx` format with no job ID and
frequently have NULL titles. They bucket as `"(untitled cron)"` and
can dominate the cost chart for 30d+ windows. These are real costs —
just unattributable to a specific job. Filter to `last 7d` (default
tab) for an attributable view.

**`by_cron_job` (and `by_model`, `by_provider`, `by_platform`) are
arrays of `{key, ...stats}` objects — not dicts keyed by name.**
The CLI prints them as tables (you'd never know from `hermes-spend`
output). When you query the JSON directly (e.g., from a digest cron
reading the files itself), `.to_entries` gives you numeric indices
and the job name is in `.key`. The pitfall is silent: `jq
'.by_cron_job["Spend Daily Digest"]'` returns nothing (no error) and
the digest just appears blank. Use `jq '.by_cron_job[] | select(.key
== "...")'` or the array-iteration pattern from the "Author a digest
from JSON directly" recipe above.

**`cost_status='unknown'` in the DB is sticky.** The pricing engine
records `cost_status` at the moment of the API call. If the engine
returned `unknown` then (bad metadata, model not in catalogue), the
`estimated_cost_usd` field stays 0 forever. The dashboard counts these
as `unpriced_sessions` and alerts when the ratio exceeds 50%. Fix via
`pricing_overrides.json` or the engine will need to be re-run for
historical sessions.

**The pricing engine has produced multiple bad-data bursts, not
just one.** Documented incidents (all in `references/pricing-engine-quirks.md`):

- **April 17, 2026** — `alibaba/qwen3.6-35b-a3b` returned $320/M from
  a cached fetch. One session cost $561K by itself.
- **May 23, 2026** — `hermes-medium` returned ~$57/session for 355
  sessions, totalling $20K. Most other days for the same model show
  $0 (no stored cost).
- **May 24-25, 2026** — `mimo-v2.5-pro` (no `xiaomi/` prefix) returned
  $1.25/M. 3 sessions on May 24 totalled $79K; 5 on May 25 totalled
  $35K. Subsequent sessions have correct (or zero) stored cost.

How to spot a new burst:

```sql
SELECT date(started_at, 'unixepoch') d, COUNT(*) sess,
       SUM(COALESCE(actual_cost_usd, estimated_cost_usd)) cost,
       ROUND(SUM(COALESCE(actual_cost_usd, estimated_cost_usd)) * 1.0
             / NULLIF(SUM(input_tokens+output_tokens), 0) * 1000000, 2) per_m
FROM sessions
WHERE model = '<suspect>' AND started_at > strftime('%s','now','-30 days')
GROUP BY d ORDER BY d DESC;
```

If `per_m` is wildly higher than the model's actual rate, and the
burst is date-bounded (other days show $0 or normal rates), you've
found a new one. Add the model to both `overrides` and
`known_bad_models` in `pricing_overrides.json`.

**Auto-refresh lag.** The dashboard auto-refreshes every 60s but
the JSON files are only rewritten by the cron every 30min. For
real-time data, run `hermes-spend --refresh` in another terminal.

**`hermes-spend --no-recompute` is the truth, not the lie.** With
recompute on (default), the engine applies overrides and the dashboard
shows the corrected cost. With it off, the dashboard shows the raw
stored cost which can be wildly wrong for known-bad models. Use
`--no-recompute` only when you want to see exactly what the DB has.

**The wrapper can't lose the engine's stdout.** First version of
`hermes-spend` ran the engine twice: once with `--print all` to get
the human-readable output, then with `--json` to get the data. The
first call's stdout was captured and then dropped by
`sys.stderr.write(proc.stderr)`. Symptom: the CLI summary came out
blank even though the engine had printed it. Fix: run the engine
once with `--json`, then call the engine's `print_summary` /
`print_daily` / etc functions on the parsed data. The wrapper imports
the engine as a module and reuses its printers — no second subprocess
needed.

**EXACT match only — substring matching breaks things.** Override keys
must equal the model name byte-for-byte. Substring matching is tempting
(one entry covers `mimo-v2.5-pro` and `xiaomi/mimo-v2.5-pro`) but it
*overwrites correctly-priced data* for the workhorse model. Documented
incident: adding `mimo-v2.5-pro` as a substring override with
`known_bad_models` started recomputing `xiaomi/mimo-v2.5-pro` sessions
too — those have correct $0.48/M stored data, and the override would
have replaced them with $0.10/$0.30 = $0.20/M. Lost $11/day of correct
accounting before the bug was caught. List every model variant
explicitly. Yes, this is verbose. The verbosity is the point.

**Matcher offset bug if you re-introduce substring matching.** The
first version of the override matcher did substring matching with
boundary check, but the boundary slice was wrong. Original code:

```python
if key in model:
    after = model[len(key):]   # ← WRONG: assumes match starts at 0
    if not after or after[0] in _BOUNDARY:
        return ...
```

For `model = "xiaomi/mimo-v2.5-pro"` and `key = "mimo-v2.5-pro"`
(13 chars), `key in model` is True at position 7. `model[len(key):]`
gives `model[13:]` = `"2.5-pro"` — *not* the empty string. The
boundary check sees `"2"` (not a boundary) and rejects the match.

The fix is either `model[model.find(key) + len(key):]` (substring
matching works) or just use `model == key` (exact match, which is
what we shipped). If you ever bring back substring matching, use the
`find()`-based slice.

**`hermes cron create` rejects home-relative script paths.** When
registering a no-agent cron with a script, the path must be relative
to `~/.hermes/scripts/`. The CLI rejects absolute or `~/...` paths
with: `Script path must be relative to ~/.hermes/scripts/`. Symlink
or copy the script there, then reference by filename. Same for any
no-agent cron.

**Cache hit rate vs cache *savings*.** The dashboard shows
`cache_read_tokens / (cache_read_tokens + input_tokens)` as cache
hit rate. With Anthropic's pricing this can be misleading — cache
reads cost 10% of input but writes cost 125% of input. A high hit
rate with low absolute cache volume is barely worth anything; a
modest hit rate on a heavy session saves real money. The dashboard
also surfaces `total_cache_read_tokens` and `total_cache_write_tokens`
so you can see absolute volume.

**Cron refresh is 30min, not 5min.** Every refresh is 4 engine runs
= ~1.6s of compute. At every-5min that'd be ~77 cron sessions/day
just for the dashboard. The 30min cadence keeps it at 48 cron
sessions/day, all in no-agent mode (no LLM). Bump to `*/15` if you
need it; don't go below 5min without testing impact.

**The dashboard is a static file.** It needs `spend_<period>d.json`
to be present in the same directory it's served from. If you see
`HTTP 404` for a tab, the JSON wasn't generated (likely the first
run before the cron fires) — run `hermes-spend --refresh` once to
populate.

## Change log (session-by-session)

### v2.0.0 (Jul 29 2026)
- **NeuralWatt integration rewrite.** Replaced the cost-per-kWh derivation
  with authoritative cost data from two new NeuralWatt API endpoints:
  - `GET /v1/usage/summary` — returns actual charged `cost_usd` per day
    (time series). Replaces the old approach of deriving cost from
    `lifetime.cost_usd / lifetime.energy_kwh`.
  - `GET /v1/usage/by-model` — returns per-model cost/token/energy
    breakdown. Merged into `by_model[]` so the dashboard's model table
    shows real energy-billed costs.
  - `GET /v1/usage/energy` — still used for real-time today data (when
    summary has a ~1 day lag). Cost computed as
    `energy_kwh × effective_rate`.
- **Fixed double-counting.** NeuralWatt sessions previously got per-token
  override costs (GLM-5.2 in `known_bad_models` → $1.40/$4.40 per-token)
  AND energy merge costs on top. Now NeuralWatt sessions have their
  per-session cost zeroed (`cost_src = "energy"`) and the energy merge
  is the sole source of truth. Impact: 30d total dropped from $430 to
  $255 — the $175 difference was pure double-counting.
- **New dashboard fields.** NeuralWatt panel now shows: effective rate
  ($/kWh), daily cost mini chart (was energy_kwh, now cost_usd), and
  per-model breakdown table (top 6 models by cost).
- **Timezone fix.** `date.today()` returns local timezone, but NeuralWatt
  API works on UTC dates. Changed to `datetime.now(tz=timezone.utc).date()`.
  This was causing today's energy data to be missed.
- **`refresh_spend.py`** now fetches 90 days of NeuralWatt data (was 7)
  so the 90d dashboard view has full coverage.
- **New `cost_sources` entry.** Added `"energy"` to track NeuralWatt
  sessions separately from stored/override/unpriced.
- **By-model scaling.** NeuralWatt by-model data covers 90d but analytics
  windows may be 1d/7d/30d. Per-model costs are scaled proportionally
  using `windowed_daily_cost / total_daily_cost` ratio so they sum to
  the same total as the daily merge.
- Updated `references/neuralwatt-api.md` with new endpoints, architecture,
  and troubleshooting.
- Updated `references/pricing-rates.md` to note that GLM-5.2 overrides
  only apply to non-NeuralWatt routes (Crusoe, NanoGPT, Wafer).

### v1.6.2 (Jul 1 2026)
- **Fixed misleading "unpriced tokens" alert for NeuralWatt sessions.**
  Energy-billed sessions (GLM-5.2 via NeuralWatt) showed $0 stored cost,
  so the engine counted ~390M tokens as "unpriced" — triggering the
  "67% unpriced" alert even though their real costs were captured through
  the NeuralWatt energy merge. Fix: detect NeuralWatt sessions by checking
  both `billing_provider` and `billing_base_url` for "neuralwatt", then
  set `unpriced = False`. The `billing_base_url` field is the reliable
  discriminator (`billing_provider` is just `"custom"`, not
  `custom:neuralwatt`). Added "Unpriced token exclusion for energy-billed
  sessions" subsection to the NeuralWatt Energy Integration section.

### v1.6.1 (Jul 1 2026)
- **NeuralWatt costs merged into main analytics.** `neuralwatt_spend.py`
  now computes per-day USD costs using the lifetime cost-per-kWh ratio
  from the quota endpoint. `spend_engine.py → build_analytics()` loads
  `neuralwatt_data.json` and merges per-day NeuralWatt costs into
  `by_day[]`, adds the total to `summary["total_cost_usd"]`, and creates
  a `"NeuralWatt (energy)"` entry in `by_provider[]`. The dashboard KPIs
  (total cost, daily average, projected monthly), daily chart, and
  provider table now include NeuralWatt spending. New summary fields:
  `neuralwatt_cost_usd`, `neuralwatt_energy_kwh`, `neuralwatt_requests`.
- Replaced the old "GLM-5.2 pricing note" (which said to keep NeuralWatt
  as a separate cost figure) with "NeuralWatt cost merge into main
  analytics" documenting the new merged approach.

### v1.6.0 (Jul 1 2026)
- **NeuralWatt energy billing integration.** Added `neuralwatt_spend.py`
  fetcher that calls the NeuralWatt API (`/v1/quota` + `/v1/usage/energy`)
  and writes `neuralwatt_data.json`. Integrated into `refresh_spend.py`
  so the 30-min data refresh also fetches NeuralWatt data and injects a
  summary into `spend_meta.json`. Added ⚡ NeuralWatt Energy panel to the
  dashboard (credits, monthly cost/energy, subscription kWh bar, lifetime,
  daily mini-chart). Updated `publish_spend_dashboard.sh` to deploy
  `neuralwatt_data.json` alongside the spend JSONs. The panel auto-hides
  if NeuralWatt data is unavailable.
- **Fixed Spend Daily Digest cron prompt.** The prompt told the agent to
  call `send_message` — that tool doesn't exist in cron sessions. Updated
  to make clear the final response auto-delivers via `deliver: "discord"`.
  Also updated the prompt to read NeuralWatt energy data from
  `spend_meta.json` and `neuralwatt_data.json` and surface it in the
  digest as a separate cost figure from the Hermes session-based spend.
- New "NeuralWatt Energy Integration" section documenting the architecture,
  API endpoints, and the GLM-5.2 pricing note (NeuralWatt sessions always
  show $0 in the token-based spend because the pricing engine can't
  resolve `custom:neuralwatt` — the NeuralWatt API quota endpoint is the
  source of truth for that spend).

### v1.5.1 (Jun 23 2026)
- **Fixed phantom-field references in the "Author a digest from JSON
  directly" recipe.** The recipe previously pointed to
  `.forecast.projected_monthly_usd` and `.alerts` for projected monthly
  burn and active alerts — neither field exists in the current JSON
  output. Updated the recipes to compute projection from
  `spend_meta.json` periods (7d_avg × 30 vs 30d_avg for trend) and to
  use "No active alerts" as the safe default when no alert signal is
  visible in `summary.unpriced_sessions` / `legacy_sessions_dropped`.
  Added a callout documenting what fields the JSON actually contains
  and pointing future maintainers to switch to `.forecast` / `.alerts`
  if/when the engine adds them.

### v1.5.0 (Jun 20 2026)
- **New "Author a digest from JSON directly" recipe** under Common
  tasks — covers the 3-4 field digest (cost, top cron, projection,
  alerts), the `by_cron_job` array shape gotcha, the "top cron vs
  top session" distinction, the `send_message` delivery caveat,
  and the self-referential "Spend Daily Digest tops itself" quirk.
- **New pitfall** documenting `by_cron_job` (and `by_model`,
  `by_provider`, `by_platform`) being arrays of `{key, ...stats}`
  objects — not dicts. The `jq '.by_cron_job["name"]'` pattern
  returns nothing silently; use array iteration or
  `select(.key == ...)` instead.

### v1.4.2 (Jun 18 2026)
- **Mobile table scrolling** — all five tables wrapped in `.table-wrap`
  containers with `overflow-x: auto` and `min-width: 360px` for horizontal
  swipe-scrolling on mobile. Updated `references/dashboard-components.md`
  with the pattern and a "always wrap tables" rule for new sections.

### v1.4.1 (Jun 18 2026)
- **pgs.sh deployment** — dashboard published to
  `https://<your-pgs-user>.pgs.sh` via `publish_spend_dashboard.sh`.
  No-agent cron `428c4963a469` at `5,35 * * * *` (5 min after data
  refresh). Silent on success, rsync-based, zero token cost.
- Updated "What ships" to include `publish_spend_dashboard.sh`.
- Updated "Cron jobs" to include the publish cron.
- Added pgs.sh deployment + password protection instructions to the
  Dashboard section.

### v1.4.0 (Jun 18 2026)
- **Dashboard redesign** — replaced `dashboard.html` with glassmorphism v2.
  Old version backed up to `dashboard_v1.html`. Changes: daily cost chart
  is now a gradient area chart (was bars), hour heatmap is a 24-cell CSS
  grid with color intensity (was Chart.js bar chart), new Cost Sources
  panel showing session breakdown by pricing source, KPI cards have trend
  delta pills and compact number formatting (47.67M vs 47,067,083),
  period tabs renamed (Today / 7 days / 30 days / 90 days), top sessions
  table gains Platform column. All data sources, refresh cron, and CLI
  untouched.
- Added "Before redesigning/building" note — check existing dashboard first.
- Added "Visual verification" subsection with chrome flatpak screenshot
  command and the xdg-download sandbox restriction pitfall.
- Added `references/dashboard-components.md` documenting the HTML/CSS/JS
  structure of the v2 dashboard for future modifications.

### v1.3.1 (this session)
- Corrected outdated no_agent conversion procedure in the LLM
  Formatter Anti-Pattern section. The `cronjob` tool's `update`
  action now accepts `no_agent` as a parameter (verified 2026-06-11
  against `0abfe4867636`). Replaced the legacy "edit `jobs.json`
  directly" recipe — that workaround is now obsolete AND risky.
- Added "THE WATCHDOG PATTERN — make the script silent on success"
  note. In no_agent mode, non-empty stdout gets delivered verbatim,
  so a script that prints "service is healthy" on success spams
  output files (14k+ in the Hindsight case) or Telegram. Fix:
  `sys.exit(0)` silently on success, only print on failure.

### v1.3.0 (this session)
- New `## Common Waste Patterns` section documenting the LLM
  Formatter Anti-Pattern: cron jobs with a pre-run script that
  already does the work, wrapped in an LLM call to "format" the
  output. Detection recipe + `no_agent: true` conversion procedure
  with a concrete before/after table from the Hindsight Health
  Monitor (60.4% of weekly spend → 0%).
- Cross-references to `cron-debugging` skill where the same pattern
  is documented from the cron-design angle.
- Added "Other frequent offenders" subsection (idling cached
  sessions, self-LLM scripts, wrong-model-pinned jobs).

### v1.2.0 (this session)
- Patched WRONG pitfall that recommended substring matching. Now
  exact-match only — see the new pitfall at the top of the Pitfalls
  section for the incident.
- Added `May 24-25 mimo-v2.5-pro burst` and `May 23 hermes-medium`
  to known pricing-engine bad-data periods.
- Added matcher-offset bug pitfall (substring `model[len(key):]`
  vs `model[find(key) + len(key):]`).
- Created support files: `scripts/verify_spend.py`,
  `references/data-sources.md`, `references/pricing-engine-quirks.md`,
  `templates/pricing_overrides.json`.
- Documented `--include-legacy` CLI flag.

### v1.1.0
- systemd service section.
- Legacy session filter section.

### v1.0.0
- Initial release. Engine, CLI, dashboard HTML, refresh cron,
  digest cron.
