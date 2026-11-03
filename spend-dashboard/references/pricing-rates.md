# Verified model rates for pricing_overrides.json

All rates verified via OpenRouter, pricepertoken.com, and provider
docs (as of June 2026). Use these as defaults when adding new models
to `~/.hermes/spend/pricing_overrides.json` — verify against your
actual route (NanoGPT, direct provider, OpenRouter) before shipping.

## Why this file exists

The pricing engine in `agent/usage_pricing.py` returns `None` for
models it has no catalogue entry for, and stores that as $0 in
`estimated_cost_usd`. Worse, it sometimes caches garbage from
misbehaving provider responses (the April 17 alibaba burst stored
$320/M for a $0.20/M model). The override system in
`pricing_overrides.json` is the escape hatch — this reference is the
maintained source of truth for "what does this model actually cost."

## Verified rates

All rates in USD per million tokens. Format matches
`pricing_overrides.json`: `{"input": X, "output": Y}`.

| Model | Input | Output | Source | Notes |
|---|---:|---:|---|---|
| `alibaba/qwen3.6-35b-a3b` | 0.20 | 0.60 | OpenRouter (default 35B A3B tier) | Override because pricing engine caches $320/M from Apr 17 burst. |
| `alibaba/qwen3.6-35b-a3b:thinking` | 0.20 | 0.60 | Same as non-thinking | The `:thinking` suffix is the same model, not a premium variant. |
| `xiaomi/mimo-v2.5-pro` | 0.10 | 0.30 | NanoGPT (Xiaomi MiMo) | Workhorse. Override only fires for zero-cost sessions. |
| `mimo-v2.5-pro` | 0.10 | 0.30 | Same as xiaomi/ | Override because May 24-25 burst was $79K from 3 sessions. EXACT key — see SKILL.md. |
| `mimo-v2.5-pro-precision` | 0.10 | 0.30 | Same | Override because engine returns $332/M for precision variant. |
| `xiaomi/mimo-v2.5` | 0.10 | 0.30 | Same as v2.5-pro | Older variant. |
| `hermes-medium` | 0.20 | 0.60 | Nous Portal | Override because May 23 burst was $20K from 355 sessions. |
| `deepseek-v4-flash` | phased | phased | DeepSeek official (api-docs.deepseek.com) | PHASED: $0.14/$0.28/$0.0028 until Aug 16 16:00 UTC 2026, then peak/off-peak (see below). Known-bad (engine stored costs stale). |
| `deepseek-v4-pro` | phased | phased | DeepSeek official (api-docs.deepseek.com) | PHASED: $0.435/$0.87/$0.003625 until Aug 16 16:00 UTC 2026, then peak/off-peak. Jason's default model. Known-bad. |
| `qwen/qwen3.5-397b-a17b-thinking` | 0.39 | 2.34 | OpenRouter | 90d burst was $22K from 2,700 sessions at $134/M. |
| `qwen/qwen3.5-397b-a17b` | 0.39 | 2.34 | Same as thinking | Non-thinking variant — same underlying model. |
| `google/gemini-3-flash-preview-thinking` | 0.50 | 3.00 | OpenRouter / Google | 90d burst was $6.6K from 4 sessions at $522/M. |
| `kimi-k2.6-precision` | 0.68 | 3.41 | OpenRouter (same as kimi-k2.6) | 90d burst was $3.8K from 312 sessions at $108/M. |
| `z-ai/glm-5.1` | 0.98 | 3.08 | OpenRouter | 90d stored was too low at $0.59/M blended. Z.AI direct is $1.40/$4.40 — adjust if you route direct. |
| `GLM-5.2` | 1.40 | 4.40 | Z.AI direct / NanoGPT | Bare-name variant. Engine stored $0.75 for 64M tokens (~100x under). Cache_read=$0.26/M. Added Jul 2026. **Note:** NeuralWatt sessions are energy-billed (cost zeroed, real costs from API). Override only applies to non-NeuralWatt routes (Crusoe, NanoGPT, Wafer). |
| `glm-5.2` | 1.40 | 4.40 | Same as GLM-5.2 | Lowercase variant. Same rates, same override. NeuralWatt sessions energy-billed. |
| `zai-org/GLM-5.2-FP8` | 1.40 | 4.40 | Z.AI / NanoGPT | FP8 quantized variant. Same Z.AI rate. Cache_read=$0.26/M. NeuralWatt sessions energy-billed. |
| `zai/GLM-5.2` | 1.40 | 4.40 | Z.AI / Crusoe Cloud | Z.AI direct route via Crusoe Cloud. Same rate. Added Jul 28 2026 after $9M stored cost from Crusoe bad data. NeuralWatt sessions energy-billed. |
| `z-ai/glm-5.2` | 1.40 | 4.40 | Z.AI / OpenRouter | OpenRouter pass-through. Same rate. NeuralWatt sessions energy-billed. |
| `google/gemini-2.5-flash` | 0.30 | 2.50 | OpenRouter | Jul 30 2026 burst: one Welcome Bot session stored $15,524 for 17.5K tokens (~$884K/M). Cache_read=$0.03/M. Verified via OpenRouter API Jul 31 2026. |
| `openai/gpt-5.6-sol` | 5.00 | 30.00 | OpenAI / NanoGPT (no markup) | GPT-5.6 Sol flagship. Cache_read=$0.50/M (90% off). Verified Jul 2026 via nano-gpt.com. |
| `MiniMax-M3` | 0.30 | 1.20 | MiniMax / NanoGPT | Open-weight MSA architecture. Cache_read=$0.06/M (80% off). Verified Jul 2026. |
| `deepseek/deepseek-v4-pro` | 0.435 | 0.87 | DeepSeek / NanoGPT | 75% launch discount made permanent May 2026. Cache_read=$0.003625/M (99% off). |
| `Kimi-K3` | 3.00 | 15.00 | Moonshot / Wafer | CAPITALIZED variant — exact-match misses lowercase key. Aug 11 2026 wafer.ai sessions stored $518K. Cache_read=$0.30/M. |
| `gpt-5.6-terra-pro` | 2.50 | 15.00 | OpenAI direct | Aug 8 2026 session stored $218K. OpenAI official: Terra Pro carries base Terra pricing ($2.50/$15, cached $0.25). |
| `moonshotai/kimi-k3` | 3.00 | 15.00 | OpenRouter | Dormant — fires only for zero-cost sessions. Cache_read=$0.30/M. |
| `kimi-k2.7-code` | 0.71 | 3.50 | OpenRouter / kimi-coding | Dormant — 2 zero-cost sessions Jul 2026. Cache_read=$0.071/M. |
| `deepseek/deepseek-v4-flash` | 0.06146 | 0.12292 | OpenRouter | OR reprice Aug 16 2026 (pre peak/off-peak switch). Cache read $0.012292/M (20% of input). Was $0.06426/$0.12852/$0.0028 on Aug 15. Dormant. |
| `deepseek/deepseek-v4-flash-0731` | 0.14 | 0.28 | OpenRouter | Dated variant at official rate. Dormant. |
| `deepseek/deepseek-v4-flash-latest` | 0.06706 | 0.13412 | OpenRouter | Floating 'latest' alias. OR reprice Aug 16 2026. Cache read $0.013412/M (20% of input). Topic Monitor jobs. Dormant. |
| `deepseek/deepseek-v4-pro:DeepSeek:nofallback` | 1.168 | 2.336 | OpenRouter | Pinned-route string. OR list price for v4-pro (Aug 15 2026). Dormant. |
| `deepseek-v4.1-flash-1017` | 0.15 | 0.60 | Vultr Inference (api.vultrinference.com) | Main everyday lane since 2026-11-01. CONFIRMED billing cache hits at the full input rate: `/v1/usage` has one undifferentiated input bucket and a full day's invoice matched the full-rate estimate exactly. So `cache_read` 0.15 is actual, not worst-case. Because 95-99% of volume is cache reads, this flat pricing makes the lane ~12x dearer than a cached-discount route — do not adopt flat-cache lanes for long agentic sessions without computing the cache-mix effective rate (SKILL.md). Bare name also used by one NanoGPT session. |
| `deepseek/deepseek-v4.1-flash-1017` | 0.30 | 1.20 | OpenRouter live `/v1/models` | Prefixed variant. Cached input $0.006/M. The old override row ($0.15/$0.60/cache $0.003) went stale when OR repriced — re-check `/v1/models` before trusting any override rate. Dormant — fires only for zero-cost sessions. |

## DeepSeek peak/off-peak billing (effective 2026-08-16 16:00 UTC)

DeepSeek switched to time-of-day pricing. Peak hours: **01:00-04:00 and
06:00-10:00 UTC** (all other hours off-peak at half the peak rate).
Source: api-docs.deepseek.com/quick_start/pricing (checked Aug 15 2026).

**Weekend rule (effective 2026-08-22 16:00 UTC = Aug 23 00:00 Beijing):**
the peak/off-peak division no longer applies on weekends. Every call made
on Saturday or Sunday (Beijing time — i.e. Friday 16:00 UTC through Sunday
16:00 UTC) is billed uniformly at the off-peak rate, all day. Weekdays
keep the peak/off-peak windows above. Source: DeepSeek billing email,
Aug 22 2026.

| Model | Rate class | Cache hit | Cache miss | Output |
|---|---:|---:|---:|---:|
| deepseek-v4-flash | PEAK | $0.014 | $0.44 | $1.32 |
| deepseek-v4-flash | OFF-PEAK | $0.007 | $0.22 | $0.66 |
| deepseek-v4-pro | PEAK | $0.044 | $1.32 | $3.96 |
| deepseek-v4-pro | OFF-PEAK | $0.022 | $0.66 | $1.98 |

Pre-change rates (valid until the switch): flash $0.0028/$0.14/$0.28,
pro $0.003625/$0.435/$0.87.

This is expressed in `pricing_overrides.json` via the **phases**
schema, which `spend_engine.py` resolves per-session using
`started_at` (Unix seconds) and the session's UTC hour:

```json
"deepseek-v4-pro": {
  "phases": [
    {"to": "2026-08-16T16:00:00Z", "input": 0.435, "output": 0.87, "cache_read": 0.003625},
    {"from": "2026-08-16T16:00:00Z", "to": "2026-08-22T16:00:00Z",
     "peak": {"input": 1.32, "output": 3.96, "cache_read": 0.044},
     "off_peak": {"input": 0.66, "output": 1.98, "cache_read": 0.022},
     "peak_hours": [[1, 4], [6, 10]]},
    {"from": "2026-08-22T16:00:00Z",
     "peak": {"input": 1.32, "output": 3.96, "cache_read": 0.044},
     "off_peak": {"input": 0.66, "output": 1.98, "cache_read": 0.022},
     "peak_hours": [[1, 4], [6, 10]],
     "weekends_off_peak": true, "tz": "Asia/Shanghai"}
  ]
}
```

Phase semantics: a phase with only `"to"` matches everything before it,
only `"from"` matches everything after it, and `"from"`+`"to"` matches
the bounded window. `peak_hours` are UTC hour windows; when a phase sets
`weekends_off_peak: true`, sessions starting on Sat/Sun in the phase's
`tz` (IANA name, default `Asia/Shanghai`) always resolve to the off-peak
rate and `peak_hours` only apply on weekdays.

Flat `{"input", "output", "cache_read"}` entries still work unchanged.

**OpenRouter repriced ahead of the switch** (checked Aug 16 2026 07:19 UTC,
~9h before it): `deepseek/deepseek-v4-flash` 0.06426/0.12852 →
0.06146/0.12292 (cache read 0.0028 → 0.012292); `deepseek/deepseek-v4-flash-latest`
0.0675/0.135 → 0.06706/0.13412 (cache read → 0.013412). Both now price
cache reads at 20% of input. `deepseek/deepseek-v4-flash-0731` (0.14/0.28)
and `deepseek/deepseek-v4-pro` (1.168/2.336) were unchanged.
**After 2026-08-16 16:00 UTC:** re-check again — OR may yet move these
listings to peak/off-peak rates, and the OR-routed cron sessions' stored
costs may need phased overrides too.

## How to look up a new model

1. **OpenRouter first** — `https://openrouter.ai/<provider>/<model>` —
   the most consistent source. Their rate table is updated within
   hours of provider price changes.
2. **pricepertoken.com** — aggregates many providers, useful for
   finding the cheapest route.
3. **Direct provider docs** — only when OpenRouter's rate looks wrong
   (often happens for direct Anthropic / Google / OpenAI routes where
   OpenRouter adds a markup).
4. **Check the model's own docs** for the "thinking" or "preview"
   variants — usually same price as base, sometimes 1.5-2x.
5. **Always check for cache_read pricing.** Most modern models have
   aggressive cache discounts (10-99% off input). Look for "cached
   input" or "cache hit" pricing on the provider's pricing page. Add
   it as a `"cache_read"` field in the override entry. Without it,
   the cost formula charges full input rate for cache reads, which
   overcounts cost by 5-20x for cache-heavy workloads. Sources:
   - OpenRouter: listed as "Cached input" on the model page
   - Provider docs: usually under a "prompt caching" or "cache" section
   - NanoGPT: shown as "Cache Read (Auto)" on the model page
   - Examples: GPT-5.6 Sol $0.50 (10% of $5), MiniMax-M3 $0.06 (20% of
     $0.30), DeepSeek V4 Pro $0.003625 (<1% of $0.435), GLM-5.2 $0.26
     (~19% of $1.40)

## Sanity check formula

For a model whose stored cost looks suspicious, compare its
`stored_per_m` to the expected rate:

```
stored_per_m = SUM(stored_cost) * 1e6 / SUM(input_tokens + output_tokens)
```

Reasonable ranges by model class:

| Class | Typical $/M blended |
|---|---|
| NanoGPT cheap tier (mimo, hermes-medium) | 0.10 – 0.50 |
| Mid-tier (qwen 35B, kimi-k2.5) | 0.20 – 1.00 |
| Front-tier (qwen 397B, gemini 3 pro, kimi-k2.6) | 1.00 – 5.00 |
| Premium (claude opus, gpt-5) | 5.00 – 25.00 |

Anything below 0.05 or above 20 for a class it's not in = bad data.

## Provider routing notes

- **NanoGPT** passes through the model's actual pricing (sometimes
  with markup). Check the `/v1/models` endpoint for the live rate.
  NanoGPT model pages (e.g. `nano-gpt.com/models/text/<provider>/<model>`)
  show input, output, and cache_read rates.
- **OpenRouter** has a small markup over direct. If you see a session
  charged via `openrouter:` prefix in `model`, the rate is
  OpenRouter's, not the direct provider's. Their model pages show
  "Cached input" pricing when the provider supports it.
- **Anthropic direct** has aggressive cache discount (cache_read =
  10% of input). Other providers typically charge full rate for
  cache reads. The override system now supports a per-model
  `"cache_read"` field — use it when the model has a cache discount
  different from the input rate. When absent, defaults to full input
  rate (worst-case, safest for unknown models).
- **Vultr Inference** publishes a flat input/output rate and no cached-input
  price, but reports `prompt_tokens_details.cached_tokens` in usage. Probe it
  directly rather than guessing: send the same ~2K-token system prompt twice
  with `max_tokens: 5` and compare `usage.prompt_tokens_details` between calls
  (Vultr returned 0 then 2432 on 2026-11-01). Without a published cached rate,
  charge cache reads at the input rate and note the assumption in `_note` so a
  later invoice check can correct it.

## When to re-verify

- After a major model release (look for new entries in
  `by_model` with very high or very low `cost_per_session`).
- After upgrading Hermes (the engine may have a fresh catalogue).
- After changing providers (rates may differ).
- Run `scripts/find_unpriced_models.py` to detect new gaps
  automatically.
