# Delegation runtime env: api_key must be literal in config.yaml

Symptom: `delegate_task` subagents die on their FIRST tool call with
`HTTP 401: Missing Authentication header`, while the main model keeps
working normally. Happened 2026-08-29 (kimi-k3 via OpenRouter): both
assessment subagents of a dual-agent critique batch failed in ~1s.

Root cause: the `delegation` section of `~/.hermes/config.yaml` does NOT
inherit the shell/daemon environment. `hermes config get delegation.api_key`
returned `''` even though `OPENROUTER_API_KEY` was present in the shell
(via `infisical-env`). The main model works because its config path reads
env; the delegation runtime sends whatever literal key is in config.

Fix:
```
eval "$(infisical-env)" && hermes config set delegation.api_key "$OPENROUTER_API_KEY"
```
Secret is stored in config.yaml (0600). This is a live config change —
`hermes config set` persists it; no restart needed for the delegation
section on the next spawn.

Preflight before any large multi-subagent dispatch:
```
hermes config get delegation.api_key | head -c 12   # expect sk- prefix
eval "$(infisical-env)"
curl -s https://openrouter.ai/api/v1/key -H "Authorization: Bearer $OPENROUTER_API_KEY" | head -c 200
```
The curl confirms the key itself is valid (401 on the key endpoint = key
problem; 401 on subagent spawn with a valid key = delegation.api_key
missing in config). A missing key is NOT a balance problem — that surfaces
as 402, not 401 "Missing Authentication header".

Related: the auxiliary router has the identical rule (see SKILL.md
"Auxiliary Router Rules"). Config edits: `hermes config set` for single
keys, never a YAML round-trip on config.yaml.
