---
name: secrets-management-infisical
description: Set up and manage API keys, tokens, and credentials using Infisical. Covers Cloud free-tier setup, CLI install on immutable Linux (Aurora/rpm-ostree), secret migration from scattered ~/.secrets files, the infisical run pattern for cron jobs and subagents, and the Agent Vault broker pattern for AI agents that should never hold raw credentials. Trigger when user asks to "set up a secrets manager", "centralize API keys", "infisical", "vault", "doppler alternative", "manage credentials", or wants to replace scattered secret files with a single source of truth. Also triggers on "migrate secrets to" / "move my api keys to" / "stop putting keys in .env files".
---

# Infisical Secrets Management

Infisical is the recommended choice for a solo developer / small-team secrets manager on Hermes: MIT-licensed, self-hostable, has a clean CLI (`infisical run -- <cmd>`), and uniquely offers **Agent Vault** — a broker pattern where AI agents send API requests through a proxy that injects credentials, so the agent itself never holds the raw key. That last feature matters because Hermes has cron jobs, subagents, and the last30days-style research skills that all touch third-party APIs.

## Decision tree: Cloud vs self-hosted

Always start the user on **Infisical Cloud free tier** unless they explicitly ask for self-hosted. Reasons:
- Free tier: 5 members, 1 project, unlimited environments — covers solo use
- Migration path Cloud→self-hosted is trivial (project export/import)
- The hard part is the workflow, not the hosting — get workflow right first
- `.bak` and `.old` files in their existing secrets dir tell you cleanup matters; Infisical's versioning + point-in-time recovery kills that class of problem

Trigger self-host only when they hit one of: >1 project needed (multi-client isolation), compliance requirement (SOC2/HIPAA), or data residency / air-gap.

## CLI install — the gotcha that bites every time

**The Infisical CLI ships from a SEPARATE repo from the main platform.** `Infisical/infisical` is the platform (Node.js + Go server). The CLI is `Infisical/cli`, versioned independently.

- Platform releases: `v0.162.x` (latest checked July 2026: `v0.162.2`)
- CLI releases: `v0.43.x` (latest checked July 2026: `v0.43.104`)
- **The main repo's release page has ZERO assets** — pointing users at `releases/latest/download/...` on the main repo 404s. Always use `Infisical/cli/releases/latest/`.

### Install on Aurora / Fedora immutable (rpm-ostree)

Do NOT use `rpm-ostree install infisical.rpm` for CLI binaries — it stages a deployment that requires a reboot to apply. For single-file binaries, the portable tarball is dramatically better:

```bash
curl -fsSL -o /tmp/infisical.tar.gz \
  "https://github.com/Infisical/cli/releases/latest/download/cli_$(curl -fsSL https://api.github.com/repos/Infisical/cli/releases/latest | jq -r .tag_name | tr -d v)_linux_amd64.tar.gz"
tar -xzf /tmp/infisical.tar.gz -C /tmp/cli-fresh
install -m 0755 /tmp/cli-fresh/infisical ~/.local/bin/infisical
# Bash completions
mkdir -p ~/.local/share/bash-completion/completions
cp -r /tmp/cli-fresh/completions/* ~/.local/share/bash-completion/completions/
```

No reboot, no layer churn, instantly reversible. `~/.local/bin` is already on PATH for most Hermes users.

### Verify
```bash
infisical --version    # should print version, not empty
```

If `which infisical` is empty after install, you placed the binary somewhere not on PATH. Check `echo $PATH | tr ':' '\n' | grep local/bin`.

## Recommended project structure (free tier)

One project, multiple environments:

```
Project: hermes-personal
├── dev    # cron jobs, local scripts, subagents
├── prod   # deployed services (Fly.io apps, Mastodon admin)
└── staging  # optional, only if user is testing multi-env behavior
```

The `dev` vs `prod` split gives observability (which env was that key accessed from?) without burning a project slot. If user needs per-client isolation later, that's the trigger to either upgrade to Pro or self-host.

## Migration pattern from scattered secret files

For users with `~/.hermes/secrets/*` or similar layouts:

1. **Inventory first** — `ls ~/.hermes/secrets/` and identify each file's purpose. Don't migrate `.bak` or `.old` files until you've verified the current value is in Infisical.
2. **Push secrets via CLI** (scriptable, reviewable):
   ```bash
   infisical secrets set AGENTMAIL_API_KEY="$(cat ~/.hermes/secrets/agentmail_api_key)" \
     --projectId <id> --envSlug dev
   ```
3. **Verify before deleting originals** — run the actual consuming script once with `infisical run -- <cmd>` and confirm it works. Then archive originals to `~/.hermes/secrets/.archive/` not delete outright. Keep `.bak` and `.old` files until you've used the migrated secret for at least one full cron cycle.

## The `infisical run` pattern

This is the killer feature for cron jobs:

```bash
# Before (direct file read)
mastodon_token=$(cat ~/.hermes/secrets/mastodon_token) python3 mastodon_script.py

# After (Infisical injection)
infisical run --projectId <id> --envSlug dev -- python3 mastodon_script.py
```

The CLI fetches secrets and exposes them as env vars to the wrapped command. Cold-start overhead is ~300ms (token validation + secret fetch) per the 2026 DevOpsBoys review — acceptable for cron jobs, not for hot-loop services.

For Hermes specifically: wrap cron job scripts in cronjob `prompt` or `script` fields with `infisical run -- ...` instead of having cron jobs read `~/.hermes/secrets/*` directly. This means rotating a key in Infisical updates all consumers on next run without any file edits.

## When there is no interactive session (machine identity, cron, agents)

`infisical login` performs a browser OAuth handoff, so it cannot complete in a
non-interactive shell, and the CLI's project reads can come back empty even when
machine-identity env vars are present. Before fighting it, check for a wrapper
that exports the environment into the shell:

```bash
type infisical-env || ls ~/.local/bin | grep -i infisical
```

On this host that wrapper exists, and the reliable pattern is:

```bash
eval "$(infisical-env 2>/dev/null)"
# now reference secrets as plain $VARS in the SAME command
curl -s --user "api:$MAILGUN_API_KEY" ...
```

Two rules that follow from it:

- **Export and consume in the same terminal call.** A separate or background
  shell never inherits a prior call's `export` — inline the `eval` into every
  command that needs the value.
- **Never print secret values.** Print prefixes, lengths, or a yes/no on
  presence (`[ -n "$VAR" ] && echo present`) so logs and chat stay clean.

### REST fallback when the CLI is not logged in

The machine identity works with no CLI and no browser handoff. Read
`INFISICAL_CLIENT_ID` / `INFISICAL_CLIENT_SECRET` from the shell env, exchange
them for a bearer token, then enumerate:

```python
r = requests.post("https://app.infisical.com/api/v1/auth/universal-auth/login",
                  json={"clientId": ..., "clientSecret": ...}, timeout=30)
H = {"Authorization": f"Bearer {r.json()['accessToken']}"}
projects = requests.get("https://app.infisical.com/api/v1/projects?limit=100",
                        headers=H).json()["projects"]
```

- `GET /api/v1/projects` returns `{"projects": [...]}`; each project carries its
  own `environments[].slug` (`dev` / `staging` / `prod`). Read the slugs from that
  response instead of guessing env names.
- `/api/v1/workspaces/{id}/folders` is removed (404). Don't spend calls on it.
- **A `200` with an empty secret list means the identity cannot SEE those
  secrets, not that they were never stored.** Permission scope filters the
  response silently, so an empty read is not evidence about the secret's
  existence. Say "this identity can't read that project" and ask the user —
  never report that a secret they believe they stored is missing.

**Kernel env trap:** identity vars are exported in the terminal shell but
`execute_code`'s kernel does not inherit them. Write the fetch script to a file
with `write_file` and run it via `terminal`; re-reading `os.environ` inside the
kernel only ever confirms the kernel can't see them.

### Validate the copy you already have before declaring a secret missing

When a service call fails on auth, the fastest verdict comes from probing the
credential you hold rather than hunting the secrets manager. Hit the service's
own auth endpoint with the stored token and read the status code:

- Deezer ARL (192-char hex cookie): `POST https://auth.deezer.com/login/arl?jo=p&rto=c&i=c`
  with header `Cookie: arl=<value>` → `200` live, `401 "Invalid Arl provided"` dead.
  Send it as a cookie in that query-param form; a JSON body returns
  `400 "unknown input provided, should be either p or c"`. Expired session cookies
  fail *silently* at the feature level (empty results, "no matches") rather than
  raising an auth error, so probe up front instead of inferring from symptoms.
- A rule that generalizes: an app's own stored copy of a cookie/OAuth token can be
  long-expired while the manager holds a fresher one. Probe both before concluding
  anything is missing; then update every stale copy, not just the one you needed.
- Downstream blast radius: session-cookie death breaks unrelated consumers of the
  same account (e.g. Music Assistant playback), so tell the user the full impact
  when you find one dead token.

### CLI gotchas (v0.43.104)

- The `secrets` subcommands use `--env dev`, NOT `--envSlug`. Passing
  `--envSlug` prints the help text instead of an error, which looks like a
  succeeded-with-banner. Also `--token` is not a flag on `secrets set` —
  machine-identity auth is picked up from the `INFISICAL_TOKEN` env var.
- The `infisical-env` wrapper's cached token can die mid-session; if
  `INFISICAL_TOKEN` comes back empty or CLI reads emit ANSI/login garbage,
  refresh with `eval "$(infisical-login)"` (creds come from `~/.hermes/.env`)
  before blaming the API. Verify any write with a read-back fingerprint, not
  the CLI's table output.

## Agent Vault — the broker pattern for AI agents

This is the unique-to-Infisical feature that matters for Hermes. Standard model: agent holds API key → agent makes API call. Risk: prompt injection can exfiltrate the key.

Agent Vault model: agent sends API request through Infisical proxy → proxy injects the secret → forwards to upstream API → returns response. The agent never holds the raw credential.

Currently (mid-2026) this is best suited for HTTP APIs where you can route through a proxy. For Hermes use cases:
- last30days research skill (Reddit/X/YouTube scrapers) — high prompt-injection surface
- AgentMail sending from subagents
- OpenRouter calls from research agents

To set up: configure a Vault proxy endpoint in Infisical Cloud → have the agent POST to the proxy instead of directly to the upstream API. Document the exact endpoint shape when wiring this in; the API has been evolving rapidly through 2025-2026.

## Quick reference

```bash
infisical login                    # browser OAuth, stores token in ~/.infisical/
infisical workspace                # show current workspace
infisical projects                 # list projects (need ID for run/secrets)
infisical projects create --name X # create new project
infisical secrets set KEY=val --projectId ID --envSlug dev
infisical secrets list --projectId ID --envSlug dev
infisical run --projectId ID --envSlug dev -- <command>
infisical export --projectId ID --envSlug dev > .env.dev   # debug-only, do not commit
```

## Verification checklist before declaring done

- [ ] `infisical --version` returns version (not empty)
- [ ] `infisical login` succeeds and persists across new shell sessions
- [ ] Created project visible via `infisical projects`
- [ ] At least one secret set AND retrieved via `infisical run -- env | grep SECRET_NAME`
- [ ] One real consumer (a cron job or subagent skill) successfully pulled a secret end-to-end
- [ ] Original secret files archived (not deleted) until the migrated secret has been used in production for at least one full cycle

## Two credential stores — Infisical vs the Hermes vault

Infisical holds API keys and service tokens that scripts and cron jobs consume.
It does NOT hold website passwords for browser logins — that is the Hermes
vault, and the two are not interchangeable. Reach for the right one:

- Site logins, cards, addresses → `browser_vault_list` → `browser_vault_fill`.
  A password pasted into chat is never typed, even when the user sends it
  themselves and it is correct. State the rule once, in one sentence, and move
  to a path that works — don't relitigate it and don't accept the secret.
- Site has no saved item → `browser_vault_save_login` prompts the user in their
  own UI. In headless / Discord / cron sessions it returns `prompt_unavailable`.
  Hand over the fix immediately instead of improvising a login: the user runs
  `hermes vault add`, or uses Desktop → Settings → Passwords & Logins. Once the
  item exists, the normal fill flow works from that same session.
- Say the gate out loud in the FIRST reply, before any discovery/curation work
  that depends on the login. Discovery can usually proceed in parallel with the
  user creating the vault item; presenting the block only after doing the rest
  of the job wastes their time twice.
- A third class of copy: secrets embedded in an app's own config or DB (e.g.
  Music Assistant's SQLite key `providers.deezer.values.arl_token`) are copies,
  not sources of truth. They go stale independently — validate, then update
  every copy, not just the one you happened to need.

## When NOT to use this skill

- User needs dynamic database credentials with auto-rotation → use Vault, not Infisical
- User needs secret-level RBAC for compliance → use Vault
- User is fully AWS-native and doesn't care about cost → AWS Secrets Manager is fine
- User only has 2-3 secrets and won't grow → a `.env` file with proper permissions is enough; don't over-engineer

## See also

- `references/cli-install-quirks.md` — detailed transcript of the install path that 404s, the two-repo split, and how to detect a stale prior install attempt before re-downloading
- `templates/migrate-hermes-secrets.sh` — copy and modify for batch-pushing `~/.hermes/secrets/*` files into Infisical as discrete secrets (auto-skips `.bak`/`.old`/JSON/empty, supports `--dry-run`)