# NeuralWatt API Reference

NeuralWatt Cloud — energy-based AI inference billing. OpenAI-compatible
API with per-request energy metrics.

## Base URL & Auth

```
Base: https://api.neuralwatt.com/v1
Auth: Authorization: Bearer sk-xxxxx
Key location: ~/.hermes/config.yaml → custom_providers[list] → {name: "NeuralWatt", api_key: "sk-..."}
```

The API key is stored in `config.yaml` as a custom provider entry, not
a secrets file. It's a list of dicts, not a dict — iterate to find it.

## Endpoints Used

### GET /v1/quota

Account balance, usage, subscription state. Rate limited: 1 req/s.

```bash
curl "https://api.neuralwatt.com/v1/quota" \
  -H "Authorization: Bearer sk-xxxxx"
```

Key fields:
- `balance.credits_remaining_usd` — current credit balance
- `balance.accounting_method` — `"energy"` or `"token"`
- `usage.lifetime.cost_usd` / `.energy_kwh` / `.requests` / `.tokens`
- `usage.current_month.cost_usd` / `.energy_kwh` / `.requests` / `.tokens`
- `subscription.kwh_included` / `.kwh_used` / `.kwh_remaining` (null if PAYG)
- `subscription.in_overage` — bool, whether usage exceeded allocation

### GET /v1/usage/summary

**Authoritative daily cost breakdown.** Returns actual charged cost_usd
per day, not a derived estimate.

```bash
curl "https://api.neuralwatt.com/v1/usage/summary?start_date=2026-07-01&end_date=2026-07-29" \
  -H "Authorization: Bearer sk-xxxxx"
```

Returns:
```json
{
  "period": {"start": "...", "end": "..."},
  "accounting_method": "energy",
  "totals": {
    "requests": 4720,
    "total_tokens": 610236221,
    "total_cost_usd": 19.27,
    "energy_kwh_consumed": 3.85,
    "energy_kwh_charged": 3.85,
    "cached_tokens": 579935616
  },
  "time_series": [
    {"date": "2026-07-01", "requests": 550, "cost_usd": 2.85, "total_tokens": 57916771},
    ...
  ]
}
```

**Note:** Has a ~1 day lag — today's data may not be present yet. For
today's real-time data, use `/v1/usage/energy`.

### GET /v1/usage/by-model

Per-model cost/token/energy breakdown. Two arrays:
- `models[]` — grouped by backend (served) model id
- `products[]` — grouped by (requested_model, served_model) pair

```bash
curl "https://api.neuralwatt.com/v1/usage/by-model?start_date=2026-04-29&end_date=2026-07-29" \
  -H "Authorization: Bearer sk-xxxxx"
```

Key fields per model entry:
- `model` — model name
- `requests` — request count
- `total_tokens` / `prompt_tokens` / `completion_tokens`
- `total_cost_usd` — actual charged cost
- `avg_cost_per_request`
- `energy_kwh` — energy consumed
- `cached_tokens` — cache hit tokens

### GET /v1/usage/energy

Real-time daily energy usage (includes today). Used to fill in the
gap when `usage/summary` hasn't caught up yet.

```bash
curl "https://api.neuralwatt.com/v1/usage/energy?start_date=2026-07-29&end_date=2026-07-29" \
  -H "Authorization: Bearer sk-xxxxx"
```

Returns `{period, totals: {requests, energy_kwh, energy_joules}, daily: [{date, requests, energy_kwh, energy_joules}]}`.

**Important:** Use UTC dates for this endpoint. Python's `date.today()`
returns local timezone, which may be off by a day from the API's UTC
expectation. Use `datetime.now(tz=timezone.utc).date()` instead.

### GET /v1/models

List available models. No auth required for public models.

### POST /v1/chat/completions

OpenAI-compatible. Response includes `energy` field:
```json
{
  "energy": {
    "energy_joules": 5.23,
    "energy_kwh": 0.00000145,
    "measurement_available": true
  }
}
```

## Consumed vs Charged Energy

- `energy_kwh` — physical energy consumed (never discounted)
- `subscription.kwh_used` — charged amount = consumed × `pricing_multiplier`
  (0.65 for flex-tier, 1.0 for standard)
- `total_cost_usd` — charged cost: energy customers pay `charged_energy × rate`

The `usage/summary` endpoint returns `energy_kwh_consumed` and
`energy_kwh_charged` separately. For PAYG customers without a subscription,
both values are equal (multiplier = 1.0).

## Effective Rate ($/kWh)

The effective rate is computed from `usage/summary` totals:
```
effective_rate = totals.total_cost_usd / totals.energy_kwh
```

As of Jul 2026, for the NeuralWatt PAYG account this is ~$5.00/kWh
(the list price is $10/kWh, but the account has a promotional discount).

This rate is used to compute cost for today's data (when `usage/summary`
hasn't caught up yet) by multiplying `energy_kwh × effective_rate`.

## Integration Architecture (v2 — Jul 29 2026)

| File | Purpose |
|---|---|
| `~/.hermes/spend/neuralwatt_spend.py` | Fetcher script (quota + summary + by-model + energy) |
| `~/.hermes/spend/neuralwatt_data.json` | Cached API response (refreshed every 30min) |
| `spend_meta.json → neuralwatt` | Summary injected by `refresh_spend.py` |

The fetcher calls 4 API endpoints:
1. `/v1/quota` — balance, credits, lifetime/monthly totals
2. `/v1/usage/summary` — authoritative daily cost_usd (time series)
3. `/v1/usage/by-model` — per-model cost breakdown
4. `/v1/usage/energy` — real-time energy (for today when summary lags)

The `derived.daily[]` array uses actual `cost_usd` from the summary
endpoint. For days in the energy endpoint but not in summary (today),
cost is computed as `energy_kwh × effective_rate`.

The `derived.by_model[]` array has per-model costs from the
`usage/by-model` endpoint. These are scaled proportionally to match
the analytics window (90d fetch → 1d/7d/30d windows).

## Cost Merge into Main Analytics

NeuralWatt sessions appear in state.db as `glm-5.2` or
`zai-org/GLM-5.2-FP8` with `billing_provider="custom"` and $0.00 stored
cost. The pricing engine can't resolve `custom` provider.

**The NeuralWatt API is the source of truth for cost.** The integration:
1. Zeroes out per-session token costs for NeuralWatt sessions (prevents
   double-counting with per-token overrides)
2. Merges daily costs from `usage/summary` into `by_day[]` and
   `summary["total_cost_usd"]`
3. Merges per-model costs from `usage/by-model` into `by_model[]`
   (scaled proportionally to match the analytics window)
4. Adds a `"NeuralWatt (energy)"` entry to `by_provider[]`
5. Marks NeuralWatt sessions as `cost_source = "energy"` in cost_sources

## Unpriced Token Exclusion

NeuralWatt sessions show $0.00 stored cost in state.db because the
pricing engine can't resolve the `custom` billing_provider. Without
intervention, the engine counts ~390M tokens as "unpriced" — triggering
the "67% unpriced" alert even though costs are captured through the
energy merge.

The fix in `build_analytics()` detects NeuralWatt sessions by checking
**both** `billing_provider` and `billing_base_url` for "neuralwatt":

```python
billing_prov = s["billing_provider"] or ""
billing_url = s["billing_base_url"] or ""
is_neuralwatt = ("neuralwatt" in billing_prov.lower() or
                 "neuralwatt" in billing_url.lower())
if is_neuralwatt:
    unpriced = False
    cost = 0.0
    cost_src = "energy"
```

**Why both fields?** NeuralWatt sessions have `billing_provider = "custom"`
(not `custom:neuralwatt`) but `billing_base_url = "https://api.neuralwatt.com/v1"`.
The `billing_base_url` field is the reliable discriminator.

## State DB Field Values for NeuralWatt Sessions

| Field | Value | Notes |
|---|---|---|
| `model` | `glm-5.2`, `zai-org/GLM-5.2-FP8`, etc. | Multiple models possible |
| `billing_provider` | `custom` | NOT `custom:neuralwatt` — same as any custom provider |
| `billing_base_url` | `https://api.neuralwatt.com/v1` | **This is the discriminator** |
| `estimated_cost_usd` | NULL or 0 | Pricing engine can't resolve `custom` provider |
| `actual_cost_usd` | NULL or 0 | Same — no per-token cost stored |
| `cost_status` | `unknown` | Pricing engine returned unknown for this model+provider combo |

To find NeuralWatt sessions in state.db:

```sql
SELECT model, billing_provider, billing_base_url,
       COUNT(*) as sessions,
       SUM(COALESCE(input_tokens,0) + COALESCE(output_tokens,0)) as tokens
FROM sessions
WHERE billing_base_url LIKE '%neuralwatt%'
  AND started_at >= strftime('%s', 'now', '-7 days')
GROUP BY model, billing_provider, billing_base_url;
```

## Troubleshooting

- **API key not found**: Check `config.yaml → custom_providers` is a list
  of dicts. The fetcher looks for `name` or `base_url` containing "neural".
- **Rate limit (429)**: Quota endpoint is 1 req/s per customer. The 30-min
  refresh cadence is well within limits.
- **$0.00 cost for GLM-5.2 sessions**: Expected. NeuralWatt bills on energy,
  not per-token. The Hermes pricing engine can't resolve `custom` provider,
  so `estimated_cost_usd` stays 0. Use the NeuralWatt API for authoritative
  cost data.
- **Usage/summary has no data for today**: The summary endpoint has a ~1 day
  lag. The fetcher fills in today's cost from the energy endpoint using
  `energy_kwh × effective_rate`.
- **Usage/summary has gap for some dates**: If there were no NeuralWatt API
  calls on those dates, there's nothing to report. Check state.db for
  NeuralWatt sessions to confirm.
- **Energy endpoint returns empty for past dates**: The energy endpoint may
  not have historical data for all days. The summary endpoint is the
  authoritative source for historical daily costs.
