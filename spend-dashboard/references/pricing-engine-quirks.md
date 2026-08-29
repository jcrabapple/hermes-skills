# Pricing Engine Quirks — Running Ledger

The Hermes pricing engine (`agent/usage_pricing.py` in the hermes-agent
repo) records `cost_status`, `actual_cost_usd`, and `estimated_cost_usd`
into the sessions table at the moment of the API call. When it works,
great. When it doesn't, **bad values are sticky** — they stay in the
DB forever unless you intervene via `pricing_overrides.json` or write
a corrective SQL UPDATE.

This file is the running ledger of known-bad pricing events and the
override recipes that fix them.

## How the engine produces bad data

Three failure modes we've seen:

1. **Garbage cached rate** — the engine fetches pricing metadata from
   the provider's `/models` or similar endpoint, gets a nonsensical
   value (e.g. $320/M for a 7B model), and uses it for all sessions
   of that model until the cache invalidates. Affects every session
   in the burst window.
2. **Variant-specific rate** — a model like `mimo-v2.5-pro-precision`
   or `alibaba/qwen3.6-35b-a3b:thinking` has different metadata than
   the base model, and the metadata is sometimes junk while the
   base model is fine.
3. **Unknown model** — the engine returns `cost_status='unknown'`
   and stores 0 cost forever. Common for very new models or
   typos in the model name. Fix: add the rate to `overrides` so
   unpriced sessions get a reasonable estimate.

## Documented bad-pricing bursts (on this install)

### April 17, 2026 — `alibaba/qwen3.6-35b-a3b`

- **Symptom:** 30d model breakdown shows this model with $300K-$560K
  for a handful of sessions.
- **Root cause:** Pricing engine returned $320/M tokens from a
  bad fetch. Real rate (per OpenRouter): ~$0.20/M in, $0.60/M out.
- **Override:**
  ```json
  "alibaba/qwen3.6-35b-a3b": {"input": 0.20, "output": 0.60},
  "alibaba/qwen3.6-35b-a3b:thinking": {"input": 0.20, "output": 0.60}
  ```
- **`known_bad_models`:** both variants.

### May 23, 2026 — `hermes-medium`

- **Symptom:** 30d model breakdown shows $20K for 355 sessions on
  one day only. Other days for the same model show $0.
- **Root cause:** Burst — pricing engine returned inflated rate for
  a ~24h window. Real rate (Nous Portal, NanoGPT route): ~$0.20/M
  in, $0.60/M out.
- **Override:**
  ```json
  "hermes-medium": {"input": 0.20, "output": 0.60}
  ```
- **`known_bad_models`:** yes.

### May 24-25, 2026 — `mimo-v2.5-pro` (no `xiaomi/` prefix)

- **Symptom:** 30d model breakdown shows $79K from 3 sessions on
  May 24 and $35K from 5 sessions on May 25. Stored per-million
  rate was $1.25/M. Other days: $0.
- **Root cause:** Same burst pattern — bad cached rate for the
  un-prefixed model name. The workhorse `xiaomi/mimo-v2.5-pro`
  was NOT affected (different model string, different cache entry).
- **Override:**
  ```json
  "mimo-v2.5-pro": {"input": 0.10, "output": 0.30}
  ```
- **`known_bad_models`:** yes (forces recompute even when stored
  cost > 0).

### `mimo-v2.5-pro-precision` — pervasive bad metadata

- **Symptom:** Stored cost shows wildly high rate, sometimes
  $300+/M. Persists across all sessions of this model.
- **Root cause:** Pricing engine has bad metadata for the
  precision variant. Same rate as base `mimo-v2.5-pro`.
- **Override:**
  ```json
  "mimo-v2.5-pro-precision": {"input": 0.10, "output": 0.30}
  ```
- **`known_bad_models`:** yes.

### `deepseek-v4-flash` — always unpriced

- **Symptom:** Stored cost is always 0 even when tokens > 0.
- **Root cause:** Engine returns `cost_status='unknown'` because
  the model's pricing isn't in the engine's static catalogue.
- **Override:**
  ```json
  "deepseek-v4-flash": {"input": 0.14, "output": 0.28}
  ```
- **`known_bad_models`:** no (no stored cost to overwrite).

### July 2026 — `GLM-5.2` / `glm-5.2` / `zai/GLM-5.2` / `z-ai/glm-5.2` / `zai-org/GLM-5.2-FP8` — stored cost wildly wrong

- **Symptom (bare names, `GLM-5.2`/`glm-5.2`):** 3 sessions, 64.2M tokens,
  stored at $0.75 total = $0.012/M. Real rate is $1.40/$4.40 per Z.AI.
- **Symptom (`zai/GLM-5.2`, default model via Crusoe custom provider):**
  12 sessions on Jul 26-27, stored cost **$1,203,944** (~$97/M, ~70x
  over). One session alone showed $565,837. Caused by the engine caching
  a garbage rate at first encounter and every subsequent session
  inheriting it. This was the "million dollar day" incident.
- **Symptom (`z-ai/glm-5.2`):** 19 sessions, stored $7.72 — the override
  key was `z-ai/glm-5.1` (not 5.2), so the 5.2 variant fell through to
  the stored cost (which happened to be low, not garbage, so it was
  under-counted rather than over-counted).
- **Symptom (`zai-org/GLM-5.2-FP8`):** 49 sessions, $0 stored cost
  (unpriced). Was in `overrides` but NOT in `known_bad_models`, so the
  override only fired when stored=0, not when stored>0.
- **Root cause:** Engine has no catalogue entry for GLM-5.2 variants.
  When a custom provider route returns a rate the engine doesn't
  recognize, it caches whatever it gets — sometimes near-zero,
  sometimes absurdly high. Every variant name must be listed explicitly.
- **Override (all variants, EXACT match):**
  ```json
  "GLM-5.2": {"input": 1.40, "output": 4.40, "cache_read": 0.26},
  "glm-5.2": {"input": 1.40, "output": 4.40, "cache_read": 0.26},
  "zai/GLM-5.2": {"input": 1.40, "output": 4.40, "cache_read": 0.26},
  "z-ai/glm-5.2": {"input": 1.40, "output": 4.40, "cache_read": 0.26},
  "zai-org/GLM-5.2-FP8": {"input": 1.40, "output": 4.40, "cache_read": 0.26}
  ```
- **`known_bad_models`:** ALL five variants — `GLM-5.2`, `glm-5.2`,
  `zai/GLM-5.2`, `z-ai/glm-5.2`, `zai-org/GLM-5.2-FP8`. Force-recompute
  every session regardless of stored cost. The FP8 variant was
  originally thought to only need the unpriced override, but adding it
  to `known_bad_models` ensures consistency if the engine ever caches a
  non-zero garbage rate for it.
- **Lesson:** When adding a new model as your default, enumerate EVERY
  possible model-name variant the engine might see. The `zai/GLM-5.2`
  variant was missed because it was the default model name in
  `config.yaml` (via `custom:Crusoe Cloud`) but the overrides only had
  the bare `GLM-5.2` and `glm-5.2` keys. Run
  `find_unpriced_models.py` after switching defaults to catch missing
  variants.

### July 2026 — `openai/gpt-5.6-sol` — unpriced (new model)

- **Symptom:** 5 sessions, 5.86M tokens, $0.00 cost.
- **Root cause:** Engine has no catalogue entry for GPT-5.6 Sol
  (released June 26, 2026, gated preview).
- **Override:** $5.00/$30.00 with $0.50 cache_read (90% cache discount).
- **`known_bad_models`:** no (unpriced, not mispriced).

### July 2026 — `MiniMax-M3` — unpriced (new model)

- **Symptom:** 14 sessions, 64.0M tokens, $0.00 cost.
- **Root cause:** Engine has no catalogue entry for MiniMax-M3.
- **Override:** $0.30/$1.20 with $0.06 cache_read (80% cache discount).
- **`known_bad_models`:** no.

### July 2026 — `deepseek/deepseek-v4-pro` — unpriced (new model)

- **Symptom:** 6 sessions, 7.54M tokens, $0.00 cost.
- **Root cause:** Engine has no catalogue entry. DeepSeek V4 Pro
  has aggressive cache pricing ($0.003625/M, ~99% off input).
- **Override:** $0.435/$0.87 with $0.003625 cache_read.
- **`known_bad_models`:** no.

### July 28, 2026 — `deepseek-ai/DeepSeek-V4-Pro` via Crusoe Cloud — garbage stored cost

- **Symptom:** 1 session (model switch), 154K tokens, stored cost
  **$46,783**. That's ~$303/M — 174x the real Crusoe rate.
- **Root cause:** Engine cached a garbage rate from Crusoe's custom
  provider endpoint on first encounter. Crusoe's pricing for
  DeepSeek V4 Pro is $1.74/$3.48/$0.15 (4x DeepSeek native).
- **Override:** $1.74/$3.48 with $0.15 cache_read.
- **`known_bad_models`:** yes — force-recompute required because
  the stored cost is non-zero garbage. Added `deepseek-ai/DeepSeek-V4-Pro`
  to `known_bad_models` and overrides simultaneously.
- **Also added:** `deepseek-v4-pro` bare variant override (was missing
  — 65 sessions with tiny stored costs that were actually correct
  from DeepSeek direct API, but the override entry protects against
  future unpriced sessions through other providers like NeuralWatt).
- **Lesson:** When switching the default model to a new provider,
  run `find_unpriced_models.py` immediately after the first session
  to catch garbage cached rates before they accumulate. The model
  name convention differs per provider (`deepseek-ai/DeepSeek-V4-Pro`
  for Crusoe, `deepseek/deepseek-v4-pro` for NanoGPT/OpenRouter,
  bare `deepseek-v4-pro` for DeepSeek direct) — every variant needs
  its own override key.

## How to spot a new bad-pricing event

Look at `hermes-spend --top models --days 30` and check the ratio of
cost to tokens. Models that should be cheap (mimo, deepseek-flash,
qwen3.5-35b-a3b) shouldn't show > $1/M unless something is wrong.

If a model looks suspicious, run this query to find the date range
of the bad data:

```sql
SELECT date(started_at, 'unixepoch') d,
       COUNT(*) sess,
       SUM(COALESCE(actual_cost_usd, estimated_cost_usd)) cost,
       ROUND(SUM(COALESCE(actual_cost_usd, estimated_cost_usd)) * 1.0
             / NULLIF(SUM(input_tokens+output_tokens), 0) * 1000000, 2) per_m
FROM sessions
WHERE model = '<suspect>' AND started_at > strftime('%s','now','-30 days')
GROUP BY d ORDER BY d DESC;
```

A burst looks like: one or two days with $10K+ and high `per_m`,
surrounded by days with $0 or normal rates. If the burst is
historical (>30d old), add to overrides anyway — it cleans up the
90d view and any future re-aggregation.

## How to fix

See the recipe in SKILL.md ("Add a pricing override for a new model").
Short version:

1. Run `python3 ~/.hermes/skills/spend-dashboard/scripts/find_unpriced_models.py`
   to detect models with no usable pricing data.
2. Look up the real rate: `https://openrouter.ai/<provider>/<model>`
   is the best single source. For NanoGPT-routed models, check
   `nano-gpt.com/models/text/<provider>/<model>` which shows input,
   output, AND cache_read rates.
3. Add an `overrides` entry with the **exact** model name as the key.
   Include a `"cache_read"` field if the model has a cache discount
   (most modern models do — 10-99% off input). Without it, the cost
   formula defaults to full input rate for cache reads, overcounting
   cost by 5-20x for cache-heavy workloads.
4. Add the model to `known_bad_models` if stored cost is wrong
   (forces recompute). If the model is simply unpriced (stored=0),
   the override fires automatically — no need for known_bad_models.
5. Run `hermes-spend --refresh` and verify with
   `python3 ~/.hermes/skills/spend-dashboard/scripts/verify_spend.py`.
6. Sync the overrides to the skill template copy:
   `cp ~/.hermes/spend/pricing_overrides.json
   ~/.hermes/skills/spend-dashboard/templates/pricing_overrides.json`

## When to give up and accept the bad data

If a model is no longer in use (zero sessions in the last 30 days),
the override doesn't matter for ongoing cost — it only matters for
historical aggregation views (90d+). Add the override anyway for
cleanliness, but don't lose sleep over it.

If the rate difference is small (<2x the real rate), it's a rounding
error in the grand scheme. The 7d and 30d views are what matter for
day-to-day cost management.

## What this file is NOT

It's not a complete accounting of every pricing bug. New bursts may
appear that aren't documented here. The recipe above is generic
enough to handle any of them.
