---
name: domain-registration
description: Use when checking domain availability via registrar APIs.
---

# Domain Registration & Registrar APIs

Registering domains for the user's projects (FeedEcho, rfeed, SaaS plans, etc.): availability screening, registrar API automation, TLD facts, verification. Detailed API shapes and error signatures live in `references/registrar-apis.md`.

## Workflow

1. **Screen availability first, before touching any registrar.** `whois <domain>` is fast but its "FREE" output can be wrong for odd TLDs. Cross-verify every available result via RDAP (`GET https://rdap.org/domain/<domain>`; HTTP 404 = registry-confirmed unregistered; a redirect/200 with a handle = taken). For taken names, RDAP also shows who holds them.
2. **Verify the registrar actually carries the TLD before promising a registration.** Registrar TLD support is NOT uniform. Check the registrar's pricing list / `pricing/get` response first (Porkbun returns a dict keyed by TLD; an absent key means they don't sell it).
3. **Get the real price from the registrar, never from memory.** Registry wholesale varies wildly by TLD (see .sh below).
4. **Store API keys in Infisical.** Load with `eval "$(infisical-login)" && eval "$(infisical-env)"` then grep the env var names; never echo key values into output.
5. **Register via API, then verify** with the registrar's domain-info endpoint or whois (registrant + expiry present = live).

## Registrar quick reference

| Registrar | API | Notes |
|---|---|---|
| Porkbun | POST JSON, api.porkbun.com/api/json/v3 | Solid, but does NOT carry every TLD — notably no `.sh` |
| Cloudflare Registrar | REST, needs Registrar-scoped token | At-cost pricing, WHOIS redaction; zone/DNS tokens 403 (code 10000) |
| Internet.bs | Plain GET, ApiKey+Password params | Simplest API, no IP whitelist, good ccTLD coverage |

## .sh facts

- ccTLD for Saint Helena; registry is Internet Computer Bureau (ICB); no residency requirement.
- Price floor ~$30/yr everywhere (tld-list.com/tld/sh: cheapest of 38 registrars is $30.40). NOT a budget TLD — a "cheap ccTLD" guess of ~$15 is wrong by 2x.
- Porkbun does not carry it. Internet.bs, Gandi, Namecheap, NameSilo, Dynadot do.

## Pitfalls

- **Porkbun unsupported TLD signature**: `domain/create` returns HTTP 500 with an EMPTY text/html body — that is "TLD not supported", NOT an API outage. Don't retry or debug the request; switch registrar.
- **Cloudflare API token scope**: a token can verify fine (`/user/tokens/verify` active) and still fail all registrar endpoints with `{"code":10000,"message":"Authentication error"}`. The user must mint a Registrar:Read/Edit token in the dashboard; the agent cannot self-grant.
- **Cloudflare Check reason codes**: `extension_not_supported` (not carried at all) vs `extension_not_supported_via_api` (dashboard-only, register via dash.cloudflare.com) vs `domain_premium` (registry premium, API refuses) vs `domain_unavailable`.
- **Pricing pages block scrapers** (Internet.bs price-list page fails web_extract). Get pricing from the API or tld-list, not the marketing page.
- **ccTLD transfer rules differ**: .uk/.nz transfers have no fee and add no extra year; most others add a year at cost.
- Free-availability output from whois is a hint, not proof — RDAP 404 is the registry-authoritative check.

## Verification

After registering: `Domain/Info` (Internet.bs), `Domain/Get` equivalents, or plain whois must show the registrant and expiry. A successful API create call is not the same as a live domain — confirm before telling the user it's done.
