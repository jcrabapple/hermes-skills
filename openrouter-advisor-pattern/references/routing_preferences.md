# OpenRouter Provider Routing & Parameter Reference

## Two-Layer Architecture
OpenRouter separates request decisions into two independent layers:
1. **Model Selection**: Chooses which model responds (`model` or `models` array).
2. **Provider Selection**: Chooses which infrastructure provider serves that model (`provider` object).

## Provider Routing Preferences

| Parameter | Type / Format | Hard/Soft | Description |
|-----------|---------------|-----------|-------------|
| `order` | `string[]` | Hard (order) | Priority list of provider slugs to try in sequence. |
| `allow_fallbacks` | `boolean` | Hard | `false` restricts routing solely to `order` / primary; returns upstream error if unavailable. |
| `sort` | `"price" \| "throughput" \| "latency"` or `{by, partition}` | Hard | Sorting strategy. Disables inverse-square price load balancing. With `partition: "none"`, sorts globally across all model fallbacks. |
| `preferred_max_latency` | `number \| {p50, p75, p90, p99}` | Soft | Deprioritizes endpoints exceeding latency thresholds (5-min rolling window). Never excludes. |
| `preferred_min_throughput` | `number \| {p50, p75, p90, p99}` | Soft | Deprioritizes endpoints below throughput thresholds. Never excludes. |
| `max_price` | `{prompt, completion}` | Hard | Maximum price per token. Hard-fails if no available endpoint meets price requirement. |
| `only` | `string[]` | Hard | Allowlist of provider slugs (merges with account settings). |
| `ignore` | `string[]` | Hard | Denylist of provider slugs (merges with account settings). |
| `quantizations` | `string[]` | Hard | Filter to specific quantization levels (e.g. `["int4", "int8"]`). |
| `require_parameters` | `boolean` | Hard | Filters to providers supporting all request parameters (e.g. structured outputs, tools). |
| `data_collection` | `"allow" \| "deny"` | Hard | `"deny"` hard-fails if no non-data-retaining provider is available. |
| `zdr` | `boolean` | Hard | Restricts to Zero Data Retention endpoints. |

## Pinning Traffic
- **Strict Pin**: `"order": ["anthropic"], "allow_fallbacks": false` -> forces single provider, fails on outage.
- **Preferred Pin**: `"order": ["anthropic", "openai"], "allow_fallbacks": true` -> attempts primary provider first, falls through on outage.

## Model Shortcuts
- Model name suffix `:nitro` -> equivalent to `provider.sort: "throughput"`
- Model name suffix `:floor` -> equivalent to `provider.sort: "price"`
