# Registrar API field notes

Verified during the feedecho.sh registration (Aug 2026). Keep error signatures current — registrars change behavior.

## Porkbun

- Base: `https://api.porkbun.com/api/json/v3`, POST JSON bodies with `{secretapikey, apikey, ...}`.
- `POST /pricing/get` returns `{"pricing": {<tld>: {registration, renewal, transfer, coupons, specialType}, ...}}`. The response covered 907 TLDs; `.sh` was absent entirely — that is how you detect an un-carried TLD. Porkbun does not sell `.sh` (and their website does not either).
- `POST /domain/create` with an unsupported TLD returns **HTTP 500 with an EMPTY body** (`content-type: text/html`). Not a JSON error, not an outage — it is "TLD not supported". Do not retry; switch registrar.
- Supported-TLD registrations work normally (JSON success/error shapes).

## Cloudflare Registrar

- **Token scope is the #1 gotcha.** A stored `CLOUDFLARE_API_TOKEN` scoped to zones/DNS passes `/user/tokens/verify` (status active) but every registrar endpoint fails:
  - `GET /client/v4/accounts/{acct}/registrar/tlds` → 401
  - `POST /client/v4/accounts/{acct}/registrar/domains/check` → 403 `{"code":10000,"message":"Authentication error"}`
  - The agent cannot self-grant Registrar scope; the user must mint a Registrar:Read/Edit token at dash.cloudflare.com → My Profile → API Tokens.
- **Availability check**: `POST /client/v4/accounts/{acct}/registrar/domains/check` with `{"domains": ["feedecho.sh"]}`. Real-time registry query; per-domain result: `{name, registrable, pricing: {registration_cost, renewal_cost, currency}, tier, reason}`. Pricing only present when `registrable: true`.
- **Reason codes**:
  - `extension_not_supported` — Cloudflare Registrar does not carry the TLD at all.
  - `extension_not_supported_via_api` — supported in the dashboard, not yet via API. Register at `https://dash.cloudflare.com/{account_id}/domains/registrations`.
  - `extension_disallows_registration` — registry has frozen new registrations; no registrar can register it.
  - `domain_premium` — premium-priced; Cloudflare's API will not register premiums (dashboard may).
  - `domain_unavailable` — already registered/reserved.
- Registration: `POST /client/v4/accounts/{acct}/registrar/domains` (docs also call it `/registrations`). At-cost (registry + ICANN fee), auto-renew default, WHOIS redaction by default. Registration/renewal fees are non-refundable once paid to registry.
- .sh support on Cloudflare: unverified in this session (check never completed without a Registrar-scoped token). Test with the check endpoint before promising.

## Internet.bs

- Docs: `internetbs.net/en/domain-api/internetbs-api.html`. Base `https://api.internet.bs/` (JSON), plain **GET** requests with `ApiKey` + `Password` query params. No IP whitelist (unlike Namecheap).
- The API password is SEPARATE from the account login password; set it in the control panel's API section. Account login alone does not authenticate the API.
- Endpoints: `Domain/Create`, `Domain/Check`, `Domain/Info`, `Domain/Update`, `Domain/List`, plus DNS and contacts commands.
- Volume pricing tiers: Member (<100 domains), Investor (100–500), Insider (500+), auto-applied discount on standard prices.
- Their price-list page (`internetbs.net/en/domain-name-registrations/price-list.html`) blocks scrapers — `web_extract` fails. Get pricing from the API (`Domain/Check` returns price) or tld-list.
- Carries `.sh` (in their TLD list). Expect ~$30-33/yr for .sh (registry wholesale ~$30).

## Availability screening before any registrar

- `whois <domain>`: fast hint only. Output patterns ("No match", "NOT FOUND", "FREE") can lie for odd TLDs and parked names.
- RDAP is registry-authoritative: `GET https://rdap.org/domain/<domain>` → follows redirects to the registry RDAP server; **HTTP 404 = unregistered**; a 200 with an RDAP object (handle, events, entities) = taken.
- For taken names, RDAP `entities` show registrant/registrar contact handles — useful for identifying squatters when weighing a purchase vs. a name change.

## Cross-registrar price comparison

- `tld-list.com/tld/<tld>`: cheapest registration/renewal/transfer across registrars (e.g. .sh: 38 registrars, $30.40 cheapest). Use before recommending a registrar.
