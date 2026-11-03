# Kimi Code Provider Notes

## Product separation (the #1 confusion)

Kimi/Moonshot sells three independent products; billing, balances, and keys do not cross over:

1. **Kimi membership** (kimi.com chat/app) — no API key. Useless for Hermes.
2. **Moonshot Open Platform** (platform.kimi.ai) — pay-as-you-go, no subscription. Per-token K3 pricing ~$3/M input, $15/M output. No usage windows.
3. **Kimi Code plan** — subscription quota for coding tools. Key format `sk-kimi-*`, endpoint `https://api.kimi.com/coding`.

## International membership tiers

| Plan | Monthly | Annual (per month) | Notes |
|---|---|---|---|
| Plus | $19 | $15 ($180/yr) | Kimi Code, research, office tasks, Agent Swarm |
| Pro | $39 | $31 | More credits, Goal Mode, dedicated Kimi Claw |
| Max | $99 | $79 | 5x credits, 4 parallel Agent tasks |
| Ultra | $199 | $159 | 10x credits, same concurrency as Max |

- All current tiers include Kimi Code; rolling 5-hour usage window, no weekly cap. Legacy plans (Moderato/Allegretto/Allegro/Vivace) keep both a 5-hour and a weekly window.
- One monthly credit pool is shared across ALL membership features including Kimi Code; no rollover. Extra Usage packs are pay-as-you-go overflow.
- China-market lineup (¥, Free/Go/Plus/Pro/Max) is a different product — Go has no coding quota at all.
- Community sentiment (r/kimi): daily/5-hour headroom is generous for interactive use; heavy users report silent capacity cuts and off-peak throttling. Heavy agentic workloads are the ones that hit windows.

## Hermes wiring

- Provider id: `kimi-coding` (aliases `kimi`, `kimi-for-coding`, `moonshot`). `sk-kimi-` keys auto-redirect to `api.kimi.com/coding`; set the key via `KIMI_API_KEY` env or the provider's key flow (`hermes` auth handles the redirect).
- `KIMI_BASE_URL` overrides the endpoint for the `kimi-for-coding` overlay.
- Kimi Code currently exposes these subscription model IDs and context windows (verify against the account's live `/models` response because plan catalogs change faster than the docs):

  | Model ID | Context window |
  |---|---:|
  | `k3.1-pro` | 1048576 |
  | `k3.1-pro-highspeed` | 1048576 |
  | `k3` | 1048576 |
  | `k3-256k` | 262144 |
  | `kimi-for-coding` | 1048576 |
  | `kimi-for-coding-highspeed` | 262144 |

- Use per-model metadata instead of a global `model.context_length` pin when several Kimi models are configured: `model_overrides.kimi-coding.<model-id>.context_window`. Explicit overrides win over stale models.dev metadata and follow `/model` switches correctly. A global pin belongs only on a single-model lane and is dropped by model switches.
- If the picker omits live models, check the profile fetch at DEBUG level. One current-build failure is Kimi returning gzip while `ProviderProfile.fetch_models` attempts UTF-8 decoding without decompressing (`'utf-8' codec can't decode byte 0x8b`). The endpoint itself is healthy; a direct `/coding/v1/models` request without `Accept-Encoding: gzip` succeeds. Seed the picker cache from that real response or fix gzip decoding, then verify `cached_provider_model_ids('kimi-coding')` returns the live IDs.
- Wire surface: `/coding` accepts Anthropic Messages; `/coding/v1` is OpenAI-compat and exposes `/models` (use it for id verification — the Anthropic route lacks `/models`).
- Hermes injects `User-Agent: claude-code/0.1.0` for api.kimi.com — the endpoint gates on it. Terms caveat: Kimi Code is for coding tools; check terms before routing general agent traffic.
- Verification sequence: list `/models` with the key → config edit (surgical, per SKILL.md) → one delegated child with `max_concurrent_children: 1`, confirm served model in logs → 3-child wave, then check credit percentage under Settings → Subscription.

## Diagnosing a dead Kimi lane

- Prove the key exists before anything else: extract `KIMI_API_KEY` in Python from `~/.hermes/.env` and check its length and `sk-` prefix — the terminal display redacts/reshapes secret lines, so eyeballing the file proves nothing. Then check the inherited process env and `auth.json` `credential_pool.kimi-coding` (a stale pool entry with an old `base_url` can linger after the key was emptied).
- A 401 `Invalid Authentication` from both `api.kimi.com/coding/v1` and `api.moonshot.ai/v1` with an empty-length key = hollow wiring, not an endpoint problem. Fix the key source first.
- Do not infer credential availability from the type of Kimi membership alone. Extract the key programmatically and probe the live endpoint before diagnosing or rewiring the lane.

## When to prefer which lane

- Flat-rate interactive/coding use: Kimi Code Plus is the cheapest entry ($19) — but quota windows apply.
- Heavy or bursty agent traffic: Open Platform PAYG avoids windows entirely; costs more per token.
- Standing user rule (unless changed): subagents ride OpenRouter models. Repointing `delegation` to Kimi Code is a direct endpoint outside OpenRouter — confirm the rule is relaxed before editing.
