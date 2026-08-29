---
name: porkbun-domain-api
description: Use when registering or managing domains via Porkbun's API.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [domains, porkbun, dns, registrar]
    related_skills: [infisical-secrets]
triggers:
  - register a domain
  - buy a domain
  - domain registration
  - porkbun
---

# Porkbun Domain API

Register and manage the user's domains through the Porkbun API. Battle-tested 2026-08-22 on feedecho.net (orderId 11439409).

## When to Use

- the user asks to register, renew, or manage a domain and wants it done via API.
- Any task touching domain availability, pricing, DNS records, or registrar settings on Porkbun.
- Choosing a registrar: this skill documents which TLDs and endpoints work where (Porkbun vs Cloudflare vs Internet.bs).

## Credentials

- `PORKBUN_API_KEY` / `PORKBUN_SECRET_KEY` live in Infisical (dev env, project `af3b8a09-35ab-4acc-b0ea-c4ef2201eb29`).
- Load without printing values:

```bash
eval "$(infisical-login)" && eval "$(infisical-env)"
# then read $PORKBUN_API_KEY / $PORKBUN_SECRET_KEY in python via subprocess
```

## API v3.15 Flow (current shape)

Base: `https://api.porkbun.com/api/json/v3`

1. **Check availability + price** (also verifies credentials):
   `POST /domain/checkDomain/{domain}` with `{"apikey": ..., "secretapikey": ...}`
   Returns `avail: yes/no`, `price` in USD, `premium: yes/no`.

2. **Dry run** (rehearse a billable op without charging):
   `POST /domain/create/{domain}` with `{"apikey", "secretapikey", "cost": <price in PENNIES>, "agreeToTerms": "yes", "dryRun": true}`
   Runs all pre-flight checks, returns `wouldSucceed` and cost. Always do this first.

3. **Register**:
   Same call without `dryRun`. `cost` = price x 100 as int (e.g. $12.52 -> 1252).

4. **Verify**: `POST /domain/listAll` with `{"start": "0", "includeLabels": "no"}`. Check the domain row: `status: ACTIVE`, `whoisPrivacy: "1"`, `autoRenew: "1"`, `securityLock`.

## Prerequisites (both caused 400s in real use)

1. **Account email AND phone must be verified** (porkbun.com/account). Unverified account returns `VERIFICATION_REQUIRED`.
2. **Prepaid account credit required** for API orders (card on file is not enough). Top-up at porkbun.com/account -> Billing -> Add Funds. Tiers: $10 / $25 / $50 / $100.

## Pitfalls

- **The old create shape is dead**: `POST /domain/create` with `{"name": ..., "years": ...}` returns HTTP 500 with an empty openresty body (no JSON). The domain goes in the PATH now: `/domain/create/{domain}`, and `years` is gone, replaced by `cost` + `agreeToTerms`.
- **`pricing/get` keys are DOTLESS**: `pricing["net"]`, not `pricing[".net"]`. A grep for `".sh"` misses the `.sh` TLD entirely (it's key `"sh"`). Porkbun does sell .sh: ~$31.20 reg / $46.65 renewal.
- **Full docs** (LLM-friendly, includes all endpoints, changelog): https://porkbun.com/llms-full.txt and https://porkbun.com/api/json/v3/spec. Read these before guessing endpoint shapes.
- **Sandbox keys** (`pk1_sb_`/`sk1_sb_`) exist for testing without charges; real keys are `pk1_`/`sk1_`.
- **Idempotency-Key** header supported on POSTs; retries within 24h return the cached response.

## Registrar fallbacks (both hit dead ends for .sh in Aug 2026)

- **Cloudflare Registrar API**: availability check is `POST /client/v4/accounts/{account_id}/registrar/domain-check` with `{"domains": [...]}`. Needs an API token with Account > Registrar > Edit. `.sh` returns `extension_not_supported_via_api` (dashboard-only). `.com`/`.net` work via `POST .../registrar/registrations` — see https://developers.cloudflare.com/api/resources/registrar/.
- **Internet.bs**: prepaid balance, simple GET API at https://api.internet.bs (params `ApiKey` + `Password`, `ResponseFormat=JSON` for JSON). Quirks: `.sh` costs $94.99/yr there (3x market; check `/Account/PriceList/Get` with `version=2` first); contact params are lowercase underscore (`registrant_firstname`, `registrant_street` NOT `address1`); tech prefix is `technical_` not `tech_`; `Period=1Y` format. Balance via `/Account/Balance/Get`. the user has an account with $35 unused balance; keys in Infisical as `INTERNETBS_API_KEY`/`INTERNETBS_API_PASSWORD`.

## Post-registration checklist

- Registrar (transfer) lock ON — website toggle under Domain Management > domain > Details.
- WHOIS privacy ON (Porkbun default for supported TLDs).
- Auto-renew ON (default), and account credit covers renewal or card billing handles it.
- DNS records: `POST /dns/create/{domain}` — add as needed.
