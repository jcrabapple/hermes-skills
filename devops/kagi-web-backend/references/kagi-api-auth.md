# Kagi API Auth: v0 vs v1 Incompatibility

## The Problem

kagi-cli v0.6.1 uses the **old Kagi v0 API** with `Authorization: Bot <token>` headers
(v0 endpoints: `/api/v0/fastgpt`, `/api/v0/enrich/web`, `/api/v0/enrich/news`, `/api/v0/summarize`).

Kagi has released a **new v1 API** (`/api/v1/`) that uses `Authorization: Bearer <token>`
with JWT-format API keys. New API keys generated from https://kagi.com/api/keys are
JWT tokens (87 chars, contain dots like `xxx.yyy.zzz`), NOT the old `kagi_` prefixed tokens.

**Result**: New JWT-format keys get 401 from kagi-cli because the `Bot` auth header is wrong.

## What Works

| Tool | Auth | Status |
|------|------|--------|
| `kagi search` (session token) | Cookie-based session | ✅ Works |
| `kagi quick` (session token) | Cookie-based session | ✅ Works |
| `kagi ask-page` (session token) | Cookie-based session | ✅ Works |
| `kagi assistant` (session token) | Cookie-based session | ✅ Works |
| `kagi translate` (session token) | Cookie-based session | ✅ Works |
| `kagi summarize --subscriber` | Cookie-based session | ✅ Works |
| `kagi news` | Public (no auth) | ✅ Works |
| `kagi smallweb` | Public (no auth) | ✅ Works |
| Kagi v1 API `/search` | Bearer token | ✅ Works |
| Kagi v1 API `/extract` | Bearer token | ✅ Works |
| `kagi fastgpt` | `Bot` token on v0 | ❌ 401 — deprecated |
| `kagi enrich web` | `Bot` token on v0 | ❌ 404 — deprecated |
| `kagi enrich news` | `Bot` token on v0 | ❌ 404 — deprecated |
| `kagi summarize` (paid) | `Bot` token on v0 | ❌ 401 — deprecated |

## API Endpoint Comparison

### Kagi v1 API (kagi.com/api/v1)
- Only two endpoints: `/search` (POST) and `/extract` (POST)
- Auth: `Authorization: Bearer <jwt_token>`
- OpenAPI spec: https://kagi.com/api/docs/_bundle/openapi.yaml

### Kagi v0 API (kagi.com/api/v0) — DEPRECATED
- Had: `/fastgpt`, `/enrich/web`, `/enrich/news`, `/summarize`
- Auth: `Authorization: Bot <kagi_token>` — old-style `kagi_` prefixed tokens
- These endpoints are being shut down; new JWT tokens don't work with them

## Fix Options

1. **Update kagi-cli** (upstream fix): change `Bot` to `Bearer` and migrate to v1 endpoints.
   PR to `src/api.rs` — change `format!("Bot {token}")` to `format!("Bearer {token}")`.
   But v1 doesn't have fastgpt or enrich yet, so kagi-cli would need hybrid routing.

2. **Bypass kagi-cli for paid API calls**: use direct HTTP requests with `Bearer` auth
   to the v1 API from the Hermes plugin (the approach taken in `kagi-tools` plugin).

3. **Add KAGI_API_TOKEN env var** + use session-token for subscriber features.
   The Kagi API key enables the v1 `/search` and `/extract` endpoints.
