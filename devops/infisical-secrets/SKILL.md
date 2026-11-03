---
name: infisical-secrets
description: >
  Infisical integration for Hermes Agent. Self-hosted secrets management.
  Covers CLI auth via Machine Identity (Universal Auth), project/env structure,
  helper scripts for cron jobs, and the Infisical Agent Vault for brokered API access.
triggers:
  - infisical
  - secrets management
  - credentials
  - API key management
  - secret rotation
---

## Overview

Hermes Agent uses Infisical Cloud (free tier) for centralized secret management.
All API keys and credentials are stored in Infisical and injected into cron jobs
and subagents via `infisical run --`.

- **Infisical Cloud URL:** https://app.infisical.com
- **Organization:** `hermes-personal` (org ID: `6446d890-b0bd-4206-a4e8-27fe947a2787`)
- **Project:** `hermes-personal` (project ID: `af3b8a09-35ab-4acc-b0ea-c4ef2201eb29` — **must use full UUID**, short ID returns 404)
- **Environments:** `dev`, `staging`, `prod`
- **Machine Identity:** `hermes-aurora` (client ID: `8abe133d-8bd9-4dcf-9125-f27b177d9504`)
- **Token TTL:** 30 days, refreshed weekly via cron job `2766f9d9fcc6`
- **Secrets stored:** 24 keys (OpenRouter, NanoGPT, AgentMail, Mastodon, GitHub, Kagi, etc.)

## Architecture

```
Infisical Cloud (source of truth)
  ├── ~/.hermes/.env          ← INFISICAL_CLIENT_ID, INFISICAL_CLIENT_SECRET, INFISICAL_PROJECT_ID
  ├── ~/.cache/infisical/token ← Cached access token (auto-refreshed weekly)
  ├── ~/.local/bin/infisical-login ← Auth helper (Universal Auth)
  ├── ~/.local/bin/infisical-env   ← Export all secrets as env vars
  └── Cron job: Infisical Token Refresh (weekly, Sundays 3am)
```

## CLI Quick Reference

```bash
# List all secrets in dev environment
export INFISICAL_TOKEN=$(cat ~/.cache/infisical/token 2>/dev/null) || eval "$(infisical-login)"
infisical secrets --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev

# Set/get secrets non-interactively using cached token
export INFISICAL_TOKEN=$(cat ~/.cache/infisical/token)
infisical secrets set SECRET_KEY="value" --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev --silent
# --plain prints the raw value; --silent does NOT suppress the table on newer CLIs (v0.4x)
infisical secrets get SECRET_KEY --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev --plain

# Inject secrets into a command (no file changes needed)
infisical run --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev -- python3 my_script.py

# Export all secrets as shell variables (multi-line values skipped)
eval "$(infisical-env)"
```

## Adding a New Secret

1. Push via CLI:
   ```bash
   eval "$(infisical-login)"
   infisical secrets set NEW_SECRET_KEY="new_value" \
     --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev
   ```

2. For multi-line files (e.g. JSON), use the variable pattern (NOT `@file` quoting):
   ```bash
   CONTENT=$(cat ~.hermes/secrets/file.json)
   infisical secrets set "JSON_SECRET=$CONTENT" \
     --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev
   ```
   The `@file` form (`KEY=@/path`) works but is fragile — quoting breaks it.
   The variable pattern always works.

3. No restart needed — next cron run or subagent invocation picks up the new key.

## Using in Cron Jobs

### Pattern A: Shell-based scripts (no_agent: true)
Scripts use `eval "$(infisical-login)"` + `eval "$(infisical-env)"` at the top,
then use env vars directly.

### Pattern B: LLM-driven cron jobs
The cron prompt should instruct the agent to run:
```bash
eval "$(infisical-login)" && eval "$(infisical-env)" && echo "Secrets loaded: $(env | grep -c _API_KEY=)"
```
Then use the injected env vars in subsequent commands.
### Pattern C: `infisical run --` wrapper

```bash
#!/usr/bin/env bash
set -euo pipefail

# Authenticate first — cron/headless context has no active Infisical session.
eval "$("$HOME/.local/bin/infisical-login")"

exec infisical run \
  --projectId "${INFISICAL_PROJECT_ID:-af3b8a09-35ab-4acc-b0ea-c4ef2201eb29}" \
  --env dev -- \
  python3 script.py "$@"
```
This is the cleanest pattern — secrets appear as env vars only to the wrapped process.
**Critical for cron/headless wrappers:** Always invoke `eval "$("$HOME/.local/bin/infisical-login")"` before `infisical run --`. Without exporting `INFISICAL_TOKEN` first, `infisical run --` in a headless cron environment attempts an interactive login flow that fails with `Unable to parse domain url`.

## Pitfalls

00. **A new terminal session has no Infisical login**: `infisical secrets set` / `run` then
   try an interactive login and fail (`Unable to parse domain url`). Run
   `eval "$("$HOME/.local/bin/infisical-login")"` first, or use the API pattern below, which
   only needs `~/.cache/infisical/token`. Secrets present: AMO_JWT_ISSUER / AMO_JWT_SECRET
   (Firefox add-on signing, AMO account jcrabapple).

0. **CLI v0.43 ignores `KEY=@/path` entirely and stores the literal string `@/path`** (verified 2026-10-13), and
   putting a value inline exposes it in argv. To set a secret without argv exposure, PATCH (existing) or POST (new)
   `https://app.infisical.com/api/v3/secrets/raw/<NAME>` from Python urllib with JSON body
   `{workspaceId, environment, secretPath: "/", secretValue}` and `Authorization: Bearer <~/.cache/infisical/token>`,
   then GET the same URL with `?workspaceId=...&environment=dev&secretPath=/` and compare in-process (never print).
   `secrets set` output can echo values in its table: send it to /dev/null.

1. **`@file` syntax is relative, not absolute, AND must NOT be wrapped in quotes.**
   The `infisical secrets set KEY=@file` form resolves paths relative to the current
   directory, not `$HOME`. Always use absolute paths.
   **Critical:** Wrapping the entire `KEY=@/absolute/path` in quotes prevents the CLI
   from parsing the `@` prefix, storing the literal string `@/path/to/file` as the
   secret value instead of the file contents.
   - ✅ `infisical secrets set "JSON_KEY=@~.hermes/secrets/file.json"` — OK
   - ❌ `infisical secrets set "\"JSON_KEY=@~path\""` — extra quoting breaks `@`
   - ❌ `infisical secrets set JSON_KEY=@~/.hermes/secrets/file.json` — tilde not expanded
   **Always verify after setting:** Read back and confirm it's file content, not a literal path:
   ```bash
   infisical secrets get JSON_SECRET --projectId $PROJECT_ID --env dev | head -c 100
   ```
   If it shows `@/home/...` instead of JSON, delete and re-set using the variable pattern:
   ```bash
   CONTENT=$(cat ~.hermes/secrets/file.json)
   infisical secrets set "JSON_KEY=$CONTENT" --projectId $PROJECT_ID --env dev
   ```

2. **Token expires in 30 days.** The cron job `2766f9d9fcc6` refreshes it weekly.
   If you see "No valid login session found", run `eval "$(infisical-login)"` manually.

3. **`infisical-env` skips multi-line values.** Secrets like JSON files (SOUNDiIZ_OPENAPI_JSON)
   cannot be exported as simple `KEY=VALUE`. Use `infisical run --` for commands that need them.

4. **Service tokens are read-only.** The original service token (`st.4bdf6c7f-...`) can read
   but not write. Machine Identity (Universal Auth) is required for write operations.

5. **Token cached at `~/.cache/infisical/token`.** If this file gets deleted, the next cron run
   re-authenticates automatically. No manual intervention needed.

7. **`infisical run --` in headless/cron wrappers requires prior auth.** Without `INFISICAL_TOKEN` exported via `eval "$("$HOME/.local/bin/infisical-login")"`, `infisical run --` tries an interactive CLI login which fails headless with `Unable to parse domain url`.

8. **Direct CLI login method name is `universal-auth`.** Passing `--method=oidc` or `--method=oauth` fails with `Invalid login method`. Explicit Machine Identity login via CLI flags uses:
   ```bash
   infisical login --method=universal-auth \
     --client-id="$INFISICAL_CLIENT_ID" \
     --client-secret="$INFISICAL_CLIENT_SECRET"
   ```

9. **Interactive CLI commands hang/fail in subshell/agent contexts.** Commands like `infisical login` or `infisical login --interactive` trigger a TUI prompt that fails in non-interactive terminals or subshells. Always use non-interactive options like `export INFISICAL_TOKEN=$(cat ~/.cache/infisical/token)` or `eval "$(infisical-login)"` rather than running bare interactive CLI commands. Pass `--silent` to clean up table formatting in script output.

10. **Verifying Cloudflare API tokens.** To verify a Cloudflare token stored in Infisical:
   ```bash
   curl -s "https://api.cloudflare.com/client/v4/user/tokens/verify" \
     -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN"
   ```

## Agent Vault (Future)

Infisical's Agent Vault feature brokers API access for AI agents without holding raw credentials.
Agent requests route through a Vault proxy that injects secrets before forwarding.
This eliminates credential exfiltration risk from prompt injection.
To activate: https://app.infisical.com → Agent Vault → configure providers.

## Patched Scripts (env-first, file-fallback)

All scripts that previously hardcoded `~/.hermes/secrets/` file reads have been patched to
check `os.environ.get()` first, falling back to the file. This means they work both with
Infisical injection (`infisical run --`) and standalone (file still exists as fallback).

| Script | Secret | Env Var |
|---|---|---|
| `fusion_query.py` | OpenRouter key | `OPENROUTER_API_KEY` |
| `mastodon_reports.py` | Mastodon token | `MASTODON_TOKEN` |
| `mastodon_signups.py` | Mastodon token | `MASTODON_TOKEN` |
| `mastodon_welcome.py` | Mastodon token | `MASTODON_TOKEN` |
| `weekly_stock_scan.py` | Finnhub + AgentMail | `FINNHUB_API_KEY`, `AGENTMAIL_API_KEY` |

Pattern used in each script:
```python
def load_token(env_var_name, fallback_path):
    token = os.environ.get(env_var_name)
    if token:
        return token
    try:
        with open(os.path.expanduser(fallback_path)) as f:
            return f.read().strip()
    except FileNotFoundError:
        return None

TOKEN = load_token("MASTODON_TOKEN", "~/.hermes/secrets/mastodon_token")
```

### `_load_env_key()` helper for cron scripts
For cron scripts that need to load multiple secrets and prefer to define them as global variables (e.g. `LASTFM_KEY`, `LASTFM_USER`), a `_load_env_key()` helper can be used to encapsulate the lookup logic.

```python
import os
import sys

def _load_env_key(key_name):
    env_path = os.path.expanduser("~/.hermes/.env")
    try:
        for line in open(env_path):
            k, _, v = line.strip().partition("=")
            if k == key_name:
                return v
    except FileNotFoundError:
        pass
    return os.environ.get(key_name, "")

LASTFM_KEY = _load_env_key("LASTFM_API_KEY")
LASTFM_USER = _load_env_key("LASTFM_USERNAME") or "jcrabapple"

if not LASTFM_KEY:
    print(f"ERROR: {key_name} not found in ~/.hermes/.env or env.")
    sys.exit(1)
```

## Files

- `~/.local/bin/infisical-login` — Auth helper (sources ~/.hermes/.env, writes token to cache)
- `~/.local/bin/infisical-env` — Export helper (fetches all secrets as shell exports)
- `~/.hermes/scripts/infisical_refresh.sh` — Token refresh script (called by cron weekly)
- `~/.cache/infisical/token` — Cached machine identity access token
- `~/.hermes/.env` — Contains `INFISICAL_CLIENT_ID`, `INFISICAL_CLIENT_SECRET`, `INFISICAL_PROJECT_ID`