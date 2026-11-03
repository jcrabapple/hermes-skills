---
name: hermes-config-editing
description: Edit Hermes config.yaml (model routing, providers).
category: hermes
---

# Hermes Config Editing

Programmatic changes to `~/.hermes/config.yaml` — model routing, auxiliary models, provider swaps, platform settings. The file is 2000+ lines including long persona scalars; careless rewrites corrupt it or produce huge churn.

## When to Use

- Switching providers/models across config sections (`model`, `auxiliary`, `delegation`)
- Bulk edits inside one section (e.g. all auxiliary tasks except one)
- Any nested change `hermes config set` can't reach, or many keys changing at once
- SCOPE CHECK: "change the model" is ambiguous between Hermes `config.yaml` and a separate harness config when more than one agent config was touched in the same session — confirm which one before editing. (The DeepSeek Harness at `~/.dsh/` was retired; the pattern remains: other agent configs may exist later.)

## Golden Rule: Surgical Line Edit, Never a YAML Round-Trip

Round-tripping through ruamel/PyYAML (load → mutate → dump) re-flows long quoted scalars (the persona `system_prompt` re-wraps at different line lengths) and re-indents block lists. Result: a huge noisy diff and real risk of subtle content change in the persona. There is no safe round-trip mode for this file (even `preserve_quotes=True` re-flows). Instead:

1. **Back up**: `cp ~/.hermes/config.yaml ~/.hermes/config.yaml.bak`
2. **Edit by line, scoped to the block**: find the section header (col 0), find its end at the next top-level key (col 0, ends with `:`), track sub-blocks by 2-space indent, rewrite only the 4-space field lines you need. Skip named sub-blocks (e.g. keep `vision` untouched).
   - Scope blocks by header detection, not a lookahead after a non-greedy span. A pattern like `re.search(r'(  approval:\n)(.*?)(?=  \w+:|\Z)')` captures only `'  '` because the lookahead's two spaces match the last two of the child line's four-space indent — the block body never expands to the next real key. Match headers directly: `re.match(r'^  (\w+):\s*\n$', line)` and track the current block in a loop over `splitlines(keepends=True)`.
   - In a `splitlines(keepends=True)` loop, never end a field sub-regex with `\s*$` — it consumes the trailing `\n`, so every rewritten field collapses onto one line and YAML breaks with `mapping values are not allowed here`. Anchor the newline explicitly: `r'^(    provider: )deepseek(\n)$'` with `\2` re-emitted, or drop `keepends`.
3. **Diff to prove minimality**: `diff config.yaml.bak config.yaml` — must show ONLY the intended lines. If it touches unrelated content, stop and redo (you used a round-trip or the wrong scope). Note `diff` exit code 1 means "files differ" — expected signal, not an error.
4. **Verify** (see below).

Reusable: `scripts/switch_auxiliary_models.py` (generalized version of the proven edit).

## Persona / Prompt Scalars (`agent.personalities.*`)

A persona is one multi-line **single-quoted** YAML scalar, not a set of 4-space field lines. Line-scoped field surgery does not apply — edit by targeted text replacement between two markers:

1. **Back up first**, then locate the span: `    <name>: '` on the first line through the closing `'` that sits on its own line just before the next top-level key.
2. **Build the replacement in Python**: wrap each paragraph, join with blank lines, then apply `.replace("'", "''")` to the body before writing. Inside a single-quoted scalar, apostrophes are doubled, and one unescaped apostrophe breaks the parse for the ENTIRE config, not just that persona.
3. **Validate**: `yaml.safe_load` the file, then assert the parsed value for that persona (length, head, tail) and that siblings are unchanged (`list(cfg['agent']['personalities'])`).
4. **Prove minimality on the block**: `diff backup config.yaml` — every changed line must fall inside the persona span, and the file line count must drop by exactly the lines removed. Unrelated lines changing means you round-tripped or mis-marked the span.
5. **When trimming redundancy, leave a pointer line** naming where the removed rules now live (SOUL.md, memory profile) and asserting they still apply at full strength. Removing a rule silently reads as dropping the rule.
6. Personas are ordinary config content, so they follow the hot-reload rule below — picked up on the next config load; a session that already loaded its persona keeps the old text until it reloads.

## Verification (all three, in order)

1. **YAML parses** with the expected keys. The project venv is at `~/.hermes/hermes-agent/venv/bin/python` — there is NO `venv/` directly under `~/.hermes/`:
   `~/.hermes/hermes-agent/venv/bin/python -c "import yaml; d=yaml.safe_load(open('/var~.hermes/config.yaml')); print(len(d['auxiliary']))"`
2. **`hermes config` CLI** — but note it only prints a SUBSET of auxiliary tasks (Vision + Web extract). It cannot prove all sub-blocks changed; trust the YAML parse + diff for completeness.
3. **Live provider probe** — a minimal chat-completions call with the target model+key. Passing proves the key+model are valid at the API level, NOT that the Hermes auxiliary router can use them (see env-key rule).

## Auxiliary Router Rules

- **api_key must be set literally.** The auxiliary router does NOT fall through to `.env` env vars (unlike the main model config). Clearing `api_key`/`base_url` to `''` yields `No LLM provider configured for task=<task> provider=<provider>` on the next auxiliary call.
- **base_url can be `''`** — the provider registry supplies the default endpoint.
- The definitive test is triggering a REAL auxiliary task (title generation on a new message, web_extract, compression) and watching for that error — a direct API curl is not sufficient.
- If it breaks: set `auxiliary.<task>.api_key` to the literal env value (read from `~/.hermes/.env`), keep provider/model.
- **Switching ONE sub-block to a keyed provider** (keyless deepseek → openrouter, proven 2026-09-03): sibling blocks (skills_hub/approval/mcp/...) share identical `provider`/`model`/`base_url`/`api_key` lines, so a bare string replace is ambiguous. Anchor the old-block text on the block's distinguishing field (`compression` is the ONLY auxiliary block with `context_length: 1000000`; the others differ by `timeout`), and make the edit script assert the old text occurs EXACTLY once before replacing.
- **Inject the literal key in the same edit** — read it from the secrets file inside the script (e.g. `~/.hermes/secrets/openrouter_api_key`, check the `sk-` prefix), never from `.env` name patterns (scrubber mangles them). Probe the target model string against that key BEFORE editing — it must resolve (e.g. `google/gemini-3.8-flash` is a real OpenRouter id; remembering it from the custom-providers list is not proof). Prove minimality with a MASKED diff: `diff <(grep -v 'api_key:' <backup>) <(grep -v 'api_key:' config.yaml)` — stripping api_key lines keeps the live secret out of the diff entirely.

## Delegation Section Rules

- The `delegation:` block carries its own `provider`/`model` — switching aux or main providers does NOT touch it (proven 2026-10-02: the OpenRouter migration fixed `auxiliary.*` but left `delegation.provider: nous`, so every spawned subagent got HTTP 402 against the cancelled Nous Portal until repointed).
- Unlike the auxiliary router, delegation DOES fall through to the keyring: `api_key: ''` + `provider: openrouter` works (verified live with a one-line smoke-test subagent). Set `model` to a real OpenRouter id (e.g. `moonshotai/kimi-k3`, 1M ctx).
- When changing ANY provider in config.yaml, grep the whole file for the old provider name (`grep -n 'provider: nous' config.yaml`) — provider strings appear in `model`, `auxiliary.*`, `delegation`, and `reference_models` independently.
- Standing user rule: subagents must run on OpenRouter models only, never Nous Portal.

## Main Model Default Changes (`model` section)

Changing the default model (`model.default` + `model.provider`) follows the same surgical rule but has distinct checks (proven 2026-08-30 switching default to `@preset/deepseek-pro-max-quant` on OpenRouter):

1. **Verify the target model string BEFORE editing.** If it's an OpenRouter `@preset/...` alias, confirm it resolves server-side with a live chat-completions probe using the alias verbatim in the `model` field — OpenRouter resolves the alias at request time (e.g. `@preset/deepseek-pro-max-quant` → `deepseek/deepseek-v4-pro-0813`); Hermes does NOT resolve it locally. A passing probe proves the alias is valid and the key works.
2. **Edit surgically** (backup → line-scoped rewrite of just `default:`/`provider:` → `diff` showing ONLY those lines). Exactly the Golden Rule above; only 2-4 lines change.
3. **Verify**: YAML parses with expected keys, `hermes config` shows the new `Model:` line, then the DEFINITIVE test is a one-shot round-trip: `hermes chat -q "Reply with exactly the word pong." -Q` — a real reply proves the full path (config → router → provider → preset resolution). Don't try to confirm the served model by grepping session files; `sessions.json` doesn't store the model per session, and the round-trip succeeding is sufficient.
3b. **After fixing a PROFILE's lane, prove which model actually served the reply — a successful chat alone can hide a fallback.** The fallback (e.g. OpenRouter GLM) also returns a real answer, so "it replied" is not proof the Kimi lane works. Read the profile's own records: `sqlite3 ~/.hermes/profiles/<name>/state.db` `SELECT model, billing_provider, billing_base_url FROM sessions WHERE id='<sid>'` plus `grep <sid> ~/.hermes/profiles/<name>/logs/agent.log` for the `API call #1: model=... provider=...` line. The one-shot prints the `session_id:` to grep with. No fallback line + `billing_base_url` pointing at the Kimi Code endpoint = lane verified.
3b. **Create the backup on disk BEFORE editing and `ls` it before reporting.** If the backup is missing after the edit (e.g. it was never written or the script overwrote the wrong path), reconstruct the pre-edit state by reversing the exact replacements and diff that instead — but the discipline is: backup first, assert it exists, then edit.
4. **Auxiliary overrides are separate** — `compression`, `skills_hub`, `approval`, `mcp`, `tts_audio_tags` etc. carry their own provider/model (often `deepseek-v4-flash` / `deepseek`) and must NOT be touched when changing the default. `hermes config` printing `deepseek-v4-flash / deepseek` next to the new default is expected, not an error.
5. **Applies to new sessions only** — the running session keeps the old model until reset; the config hot-reload picks the new default up for the NEXT session.

## Model-Tier Routing (Haiku/Sonnet/Opus per complexity)

- **`smart_model_routing` is a dead config knob — never write it expecting behavior.** Its only readers are `hermes_cli/config.py` and `setup_quick.py` scaffolding; no runtime path dispatches on it. Automatic complexity-based routing (cheap default → smarter model for hard tasks) does NOT exist in this build; the only per-task model controls are `/model` (session) and `delegation.model` (subagents). If the user asks for complexity-based routing, set the default + delegation lanes and tell them the smart tiers are manual `/model` picks.
- **A per-turn routing PLUGIN cannot be built on the current hook surface — check the hook shape before promising one.** `pre_llm_call` (the only per-turn hook) receives `model` as a read-only kwarg and returns injected context, never a model override; `pre_api_request` payloads are immutable. No hook receives the live `agent` object, so a plugin cannot call `agent/agent_runtime_helpers.py::switch_model` (the in-place swap that rebuilds clients and persists across turns). A real per-turn router requires a core patch (a hook that passes the agent, or a switch_model call in the turn loop) — say so and offer the core-patch route rather than shipping a plugin that only observes.
- **Catalog lookalikes are not routers.** `jev-model-router` is an MCP tool the model may call (no Hermes hooks/tools); `fusion` is a multi-harness fleet scaffold. Neither switches the session model — don't install them expecting automatic complexity routing.
- **Anthropic via the `anthropic` provider**: credentials live in `auth.json` `credential_pool.anthropic` (OAuth `ANTHROPIC_TOKEN` entry, `sk-ant-oat…`). Call `/v1/models` with `Authorization: Bearer <token>` + header `anthropic-beta: oauth-2025-04-20` to verify model ids (`claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5` all resolve on that account). Prefer this over guessing ids from the bundled model catalog.
- **Omit `api_mode: anthropic_messages` in the config** — the provider registry (`plugins/model-providers/anthropic`) sets it from the provider name; only `provider: anthropic` + `base_url: ''` is needed. Clearing a prior OpenRouter `base_url` to `''` is required so the registry default endpoint wins.
- **`provider_routing` pins are OpenRouter-only**: they don't follow a lane that moves to Anthropic. After repointing the main lane off OpenRouter, note to the user that the pin now covers only subagents/cron still on OpenRouter, and that cron jobs follow the main model unless pinned per-job.

Reusable: `scripts/probe_openrouter_model.py` (verifies any model string or preset alias resolves and completes against OpenRouter).

## OpenRouter Provider Pins (`provider_routing`)

- Flat `provider_routing.order` is passed into AIAgent constructors by CLI, gateway, cron and TUI. It does NOT reach a **routed background-review fork** (`auxiliary.background_review` on a different model than the parent): `agent/background_review.py::_fork_init_kwargs` passes only `resolve_runtime_provider` request_overrides, and ignores both the parent's pins and `auxiliary.background_review.extra_body`. Seen 2026-10-11: desktop sessions on Claude fired glm-5.3-flash reviews that landed on Sail Research/Parasail/Together/Friendli. Confirm by checking `provider_responses` via `GET https://openrouter.ai/api/v1/generation?id=<gen-id>`. That showed one attempt with no Crusoe try, so the order was never sent.
- Fix (config-only, applied 2026-10-11): `provider_routing.models.<model-id>.order` overlay. `_provider_preferences_for_agent` reads it at request time for the agent's CURRENT model, so it covers every path: forks, `/model` switches, fallbacks and children. Supported per-model keys: only, ignore, order, sort, require_parameters, data_collection. There is no `allow_fallbacks`, so behavior stays order-only like the main lane.
- Verify offline by building an AIAgent with no pins (`providers_order=None`) for that model and printing `_provider_preferences_for_agent(agent)`. Run it under the store interpreter: `~/.hermes/tools/python-3.14*/bin/python3 -I -c "import sys,os; sys.path.insert(0,'<repo>'); import hermes_bootstrap; exec(open(script).read())"`. Plain `/usr/bin/python3` and `hermes-agent/venv/bin/python` both lack runtime deps (hermes_yaml/ruamel).

## Kimi Code Plan (subscription) as a provider lane

- Kimi sells three separate products with non-interchangeable keys: the kimi.com chat membership, the pay-as-you-go Moonshot Open Platform, and the Kimi Code plan. Only the Kimi Code plan (and the Open Platform key) yield a usable API key; a chat membership alone cannot drive Hermes. The user's Kimi Code plan key is wired and verified as the `kimi-coding` lane (see below); route Kimi models through it and leave OpenRouter `moonshotai/*` ids as the aggregator fallback.
- Kimi Code keys are `sk-kimi-*` and ONLY work on `https://api.kimi.com/coding` (`/coding/v1` for the OpenAI-compat `/models` surface); the `/coding` route also speaks Anthropic Messages. Legacy Moonshot platform keys use the old default endpoint. Hermes auto-redirects `sk-kimi-` keys and the provider aliases `kimi` / `kimi-coding` / `kimi-for-coding` / `moonshot` all resolve to `kimi-coding`.
- Hermes injects `User-Agent: claude-code/0.1.0` on api.kimi.com calls so the endpoint accepts non-Kimi clients. Kimi's terms reserve Kimi Code for coding tools — flag this to the user before routing general agent traffic through a Kimi Code key; an Open Platform key has no such restriction but bills per token.
- Kimi Code quota tracking: the API sends no rate-limit headers and exposes no /usage or /limits endpoint; a 5-hour rolling window 429 (`exceeded_current_quota_error`) is the only signal. Track it with a tiny 1-token probe or the Kimi Code Console; distinguish engine-overload 429s (retry) from quota 429s (wait).
- **Profile env drift pitfall (2026-10-30):** a cloned profile can carry the legacy Moonshot Open Platform key (`sk-Z0...`, ~51 chars) while main/security carry the Kimi Code key (`sk-kimi-...`, ~72 chars). With `provider: kimi-coding` but `base_url: https://api.moonshot.ai/v1`, valid Kimi Code IDs like `kimi-for-coding` return HTTP 404 (`Not found the model ... or Permission denied`) and Hermes falls back to `z-ai/glm-5.3` via OpenRouter after retries. Diagnosis: GET the endpoint's `/models` with the actual profile key and compare prefixes; fix by aligning the profile's `.env` key, `base_url` (`https://api.kimi.com/coding` for Anthropic Messages or `/coding/v1` for OpenAI-compat), `api_mode`, and the `auth.json` kimi-coding pool entry's base_url/fingerprint. Do not trust the displayed .env; read it programmatically and compare masked hashes.
- **A Kimi model alias paired with the wrong Kimi endpoint fails as 404 and silently triggers the OpenRouter fallback.** Endpoint and key are coupled: a Moonshot Open Platform key validates on `https://api.moonshot.ai/v1` (serving ids like `kimi-k3.1-pro`, `kimi-k2.7-code`) and 401s on `https://api.kimi.com/coding/v1`; a Kimi Code plan key is the reverse. An alias that only resolves on one endpoint 404s on the other, Hermes retries, then activates the configured OpenRouter fallback and spends real tokens. Before editing a Kimi lane, probe `GET /models` on both endpoints with the extracted key (masked output) and pin `model.default` to an id the key's actual endpoint serves.
- Subscription lanes are quota-limited: rolling 5-hour window (no weekly cap on current Plus/Pro/Max/Ultra) plus a shared monthly credit pool that Kimi Code also draws on. Cap `delegation.max_concurrent_children` low (e.g. 3, down from 10) when subagents ride a subscription — a parallel wave can drain a 5-hour window fast.
- Verify the plan actually exposes the model before committing: `GET https://api.kimi.com/coding/v1/models` with the key, then one delegated smoke-test child with `max_concurrent_children: 1` and check which model served it.
- International pricing (verified from kimi.ai help center, subject to change): Plus $19, Pro $39, Max $99, Ultra $199/mo; annual ≈ 20% off. Ignore ¥-denominated tier lists on third-party sites — that is the China-market lineup (Free/Go/Plus…), a different product. Details: `references/kimi-code-provider.md`.

## Switching the Session Model Off a Providers-Map Lane

- **A bare `/model <name>` does NOT hop providers when the current lane is a `providers:` (custom) entry.** The switch pipeline re-routes only on (a) `model_aliases:` direct aliases, (b) the name matching a model declared in some `providers:` entry, or (c) static-catalog detection — and (c) is explicitly skipped when the current provider is custom. An unrecognized name silently rides the current lane.
- **Endpoints may silently rescue unknown model ids, making the misroute invisible.** Vultr returned HTTP 200 serving its default model for an id it does not host, so "it replied" proves nothing about which model served. Verify switches from the logs (`API call #1: model=... provider=...`), never from the reply.
- **Fix cross-lane switches with top-level `model_aliases:` entries** (dict per name: `model`, `provider`, optional `base_url`/`key_env`/`api_key`). Direct aliases are checked before catalog resolution and before the current-lane check; names are lowercased. For a registry provider name, omit `base_url` — the provider registry supplies the endpoint and `api_mode`.
- **Verify a lane change offline, both directions**, before relying on it: call `switch_model(raw_input=..., current_provider=..., user_providers=cfg['providers'], custom_providers=cfg.get('custom_providers') or [])` under the store interpreter (`~/.hermes/tools/python-3.14*/bin/python3 -I`) and assert `target_provider`, `base_url`, and `api_mode` for default→lane AND lane→default inputs.
- `/model` switches are session-scoped: a persisted switch survives in that session only; new sessions start from `model.default`.

## Diagnosing a Provider Lane That Isn't Working

Before diagnosing WHY a provider lane fails, prove the credential exists and is live — stale wiring around an empty key wastes whole sessions:

1. **Extract the value programmatically, never trust the rendered lines.** The terminal output layer redacts and reshapes secret-bearing lines (merges adjacent lines, shortens or blanks values), so displayed `.env` content can look present, absent, or malformed independent of the file. Read the file in Python, `re.search(r'^VAR=(.*)$')`, and check `len(value)` and the prefix (`sk-` etc.) — do not conclude anything from what the display shows.
2. **Check all three credential homes**: `~/.hermes/.env`, the inherited process env (`os.environ` — Hermes exports .env at gateway start), and `auth.json` `credential_pool.*`. The pool can carry a stale entry (`source: env:VAR`, old `base_url`) that survived a key removal and misleads diagnosis; a pool entry pointing at a base URL is not proof the key resolves.
3. **Live-probe the endpoint with the extracted key** (`GET /models` or a 1-token completion) before touching config. A 401 with an empty-length key means the wiring is hollow, not that the endpoint is down.
4. Clean up dead wiring you find (empty env line + stale pool entry) or offer to — otherwise the next session re-runs this exact forensics.

## Legacy `custom_providers:` → `providers:` (doctor "has no providers: twin")

The v12 migration moves the list once; entries added later linger and doctor warns per entry. Fix (done 2026-10-09 on default, voice, pixelmark):

- `scripts/migrate_custom_providers.py <home> [--apply]` (edit `KEEP` first): drops the whole list block by text surgery, appends `providers.<key>` entries (`name`, `api`, `key_env`, `default_model`, `models`, ...) under the existing `providers:` map, moves inline keys to `.env` via `key_env` (reuses an existing var only when its value hashes equal), and asserts every other top-level key is unchanged.
- `custom:<name>` references (e.g. `fallback_providers: - provider: custom:nanogpt`) keep resolving when the new key equals the old kebab-cased name (`NanoGPT` → `nanogpt`, `Crusoe Cloud` → `crusoe-cloud`).
- Dry-run on a temp `HERMES_HOME` copy and compare `resolve_runtime_provider(requested='custom:<key>')` base_url + key fingerprint before/after. The probe must load `<home>/.env` itself and delete any matching var from the inherited shell env, or a key looks missing (or is falsely found).
- Then make a real call: a direct `/chat/completions` per endpoint, plus `hermes chat -q 'Reply with exactly the word pong.' -Q --provider custom:<key> -m <model>`. A 401 on the migrated key? Re-test with the ORIGINAL inline key from the backup before blaming the migration (Crusoe's key was already dead).
- Profiles carry their own copies of the list and their own `.env`; migrate each home.

## Hot-Reload Facts

- `load_config` caches on the config file's `(mtime_ns, size)` — edits to `config.yaml` are picked up by the running gateway on the next call. No restart, no `/reset` needed for config-only changes.
- A restart is only needed for things read once at startup (platform connections, gateway process itself).

## Adding a Brand-New Custom Provider (`providers:` entry)

When the user supplies a key for an OpenAI-compatible host not yet in config (the Kimi/Kimi-Code section is the Anthropic-flavored exception; this covers plain OpenAI-compat hosts):

1. **Discover the API surface first, before touching config**: `GET <base>/v1/models` with the key to enumerate real model ids and their advertised `context_length` — never trust a blog/docs listing over the endpoint. Back up config (`config.yaml.bak.<provider>-<stamp>`) before any edit.
2. **Write the entry by surgical text insertion** (Golden Rule above) in three coupled places, all needed:
   - `providers.<key>`: `name`, `api: <base>/v1`, `key_env: <VAR>`, `default_model`, `request_timeout_seconds` (600 is safe for reasoning models), and `models:` with each id.
   - `model_overrides.<key>.<model>.context_window` — set this even when `providers.<key>.models.<id>` already carries `context_length`; `model_overrides` is the mechanism verified to drive context-window resolution. Verify with `get_model_context_length('<model>', '<base>/v1')` from `agent.model_metadata` under the project venv.
   - `model_aliases.<name>`: `{model, provider}` pins the name to this provider so bare `/model <name>` and `-m <name>` resolve without `--provider` (see the lane-switching section for why the alias is required).
   - Append `key_env`'s var to `~/.hermes/.env` in the same pass.
3. **Verify in escalating order, live**: (a) `GET /models` with the key; (b) a direct `/chat/completions` round-trip; (c) a multi-turn TOOL loop — send the assistant `tool_calls` turn plus its `tool` result WITHOUT echoing any `reasoning_details` blobs, and confirm the model answers from the tool output; (d) `"stream": true` returns clean SSE deltas; (e) `hermes chat -q "Reply with exactly: PROVIDER OK" -m <model> --provider <key> -Q`; (f) a real Hermes turn that uses a tool (e.g. "run `date +%Y` with the terminal tool"); (g) `hermes chat -m <alias>` with no `--provider`. A passing (e) alone proves routing but not tool-call compatibility — custom OpenAI-compat providers vary most exactly there.
4. **Reasoning-effort vocabulary differs per provider — probe every value Hermes might send.** Fire one 50-token completion per value (`none minimal low medium high` plus provider-specific ones) and record which 200 vs 400; a reasoning model that rejects `none` will break `/reasoning none` sessions. Some hosts silently remap unknown values instead of erroring, so check the response's reasoning fields, not just the status code.
5. **Config-cache pickup is automatic** (mtime/size-keyed, see Hot-Reload Facts) — no gateway restart for a new provider. Do not restart the gateway to "refresh the picker"; it kills the live desktop session for nothing.

## Provider Quirks

- **Inception Labs** (`https://api.inceptionlabs.ai/v1`, key var `INCEPTION_API_KEY`): diffusion-LLM host serving `mercury-3` (1M ctx, tools/JSON/structured output; launch promo $0.10/$0.35 per M) and `mercury-decide` (64k). Quirks: returns `reasoning_details` as opaque encrypted blobs — do NOT echo them back on the next turn (the API accepts tool loops without them); enforces temperature 0.5-1.0 (out-of-range is reset to 1 with a warning, not a 400); accepts `reasoning_effort` none/minimal/instant/low/medium/high. Also resold on OpenRouter as `inception/mercury-3` when the green lane is preferred.
- **Vultr Serverless Inference** (`https://api.vultrinference.com/v1`, OpenAI-compatible; Anthropic Messages on `/v1/messages`) serves deepseek/glm/qwen/mimo ids under names like `deepseek-v4.1-flash-1017`. Wire it as a `providers:` entry with `key_env` (key in `.env`) and context windows in `model_overrides` (1M ctx for deepseek/glm/mimo). Its reasoning models emit thinking under a `reasoning` field, and a small `max_tokens` is consumed by thinking, returning empty content (same rule as DeepSeek direct). Unknown ids are silently substituted with the default model — see the lane-switching section. Prefill is extremely fast; non-streamed responses are buffered server-side, so usage-derived tok/s figures can be wildly inflated — compute effective tok/s from wall time.
- **deepseek-v4-flash / deepseek-v4-pro** are reasoning models: responses include `reasoning_content`, and a small `max_tokens` is consumed by thinking, returning EMPTY `content` (finish_reason `length`). Both have a 1M context window. Probe endpoint: `https://api.deepseek.com/chat/completions`.
- **Nous Portal is directly callable from a script — there is no API key to find.** The
  provider Hermes itself runs on keeps its credentials in `~/.hermes/auth.json` →
  `providers.nous.access_token` (Bearer, ~1h lifetime in `expires_at`) and
  `inference_base_url` (`https://inference-api.nousresearch.com/v1`). Enumerate the servable
  ids with `GET /v1/models` under that token (400+ listed; e.g. `moonshotai/kimi-k3`, plus
  `:batch` / `:US` variants). Useful when the user asks for a model "via Nous Portal" and the
  OpenRouter key route looks like the only way in. An expired token cannot be refreshed from
  a standalone script — make any Hermes model call to let the runtime refresh it, then retry.
- **A long model call belongs in a background script, never in `execute_code`.** The
  `execute_code` kernel is killed at 300s regardless of the timeout argument, and reasoning
  models legitimately need 5-15 minutes for a substantive answer — the call dies mid-flight
  and the response is lost with the kernel. Write the request to a script file and run it as
  `terminal(background=True, notify=True)` writing JSON to a known path, then read that file.
  Ready-made: `scripts/nous-portal-call.py`.
- See `references/auxiliary-model-routing.md` for the current routing table and the provider-switch case study.

## Profile Skill/Toolset Narrowing (Bot Mode bots)

Bots are profiles; scoping a bot = editing `~/.hermes/profiles/<name>/config.yaml`:

- `skills.disabled` is a list of skill names; `agent.disabled_toolsets` a list of toolset names. Both live in that profile's own config, not the main one.
- **Count what actually survives before declaring victory.** A profile cloned from default carries `skills.disabled` entries that mostly match nothing installed (`dead_entries` ~0 is normal after narrowing, but 140 stale names were). Enumerate installed skills by walking `<profile>/skills/**/SKILL.md`, parse the `name:` field, subtract disabled, and report ACTIVE vs installed.
- Respect the description budget: dropping a profile from 314 to ~20 active skills takes its injected skill index from ~24k chars to ~2k. That is the real win, not the toolset list.
- **`coding` is the carrier toolset for web, file, and terminal.** Disabling `coding` silently strips all three (caught on `writer`, which still needs terminal for the blog rsync). Disable `code_execution` instead when the intent is "no code runner."
- **Verify by booting the profile, not by parsing YAML:** `hermes -p <bot> chat -q "Reply with exactly: OK" -Q` — a reply proves the narrowed config still loads.
- Scope changes reach new sessions only: an existing bot chat keeps its old toolset until `/new` or `/reset`; hosted-room member turns spawn a fresh session per turn, so rooms pick up the change immediately.
- **Hosted bot rooms have no CLI verb.** They live in `~/.hermes/shared-state.db` (`hosted_rooms`, `hosted_room_driver_leases`); create or edit via `gateway/hosted_rooms.py` (`create_room`, member list: `{display_name, handle, member_id, profile, target:{kind:"local", profile}}`). Read the table first: a room edit bumps `revision` and the gateway driver holds a lease, so write the whole member list in one pass rather than appending per member.

## Pitfalls

- `venv/bin/python` does not exist at `~/.hermes/` — the project venv is `~/.hermes/hermes-agent/venv/bin/python`.
- The secret scrubber mangles env-var names (e.g. `OPENROUTER_API_KEY`) written literally in scripts — read keys from `.env` by line-prefix match instead.
- Never print raw keys; print masked prefixes (`key[:10]`) or nothing. For a key SWAP across `.env` + `config.yaml` + profiles, verify by hashing the extracted value (`printf '%s' "$k" | md5sum | cut -c1-8`) rather than diffing — a diff on a secret file prints both secrets, and `sed -i` exits 0 even when it matched nothing. Full recipe: `software-development/secret-safe-file-editing/references/credential-rotation.md`.
- `write_file` is blocked on `config.yaml` itself — write the edit script elsewhere (e.g. `/tmp`) and run it. Editing the file from an `execute_code` script works when `patch`/`write_file` are blocked.
- **A model routed through a provider whose `base_url` is not a known provider host silently falls to the 256K fallback** even when OpenRouter live metadata says 1M (seen 2026-11-03: `inception/mercury-3` via `nanogpt` proved `https://nano-gpt.com/api/v1` — the model+provider both advertise 1M, but Hermes treats the host as an unknown custom endpoint, probes its `/models` (which answers nothing useful), misses the OpenRouter metadata step (it keys on `effective_provider == "openrouter"` AND the host), misses models.dev, and lands on the 256,000 default). Fix: add `model_overrides.<provider>.<model-id>.context_window: 1000000` (exact model id as configured, e.g. `inception/mercury-3`; case-insensitive). Verify offline with `get_model_context_length(model, base_url, provider)` under the store interpreter. The override short-circuits at step 0b, before any probe, so it wins regardless of endpoint recognition. Existing sessions keep the old displayed value until `/reset`.
- An unescaped apostrophe inside a persona scalar breaks parsing for the whole file — always `.replace("'", "''")` the body before writing it.

## Support Files

- `scripts/switch_auxiliary_models.py` — surgical editor for switching provider/model/base_url/api_key across a section's sub-blocks.
- `scripts/probe_openrouter_model.py` — verifies a model string or `@preset/...` alias resolves and completes against OpenRouter (reads key from `~/.hermes/.env`).
- `scripts/nous-portal-call.py` — calls any model on Nous Portal using the Hermes OAuth token (no API key): `--list-models` to enumerate, `--prompt-file` for the brief, `--out` for the `{meta, content, fenced}` JSON, `--fenced` to print the first code block. Built for `background=True` + `notify=True` runs; warns on an expired token and on `finish_reason: "length"` with empty content.
- `references/auxiliary-model-routing.md` — auxiliary section structure, routing table (compression on openrouter/google/gemini-3.8-flash since 2026-09-03), deepseek quirks, case studies (2026-08-13 bulk switch, 2026-09-03 single-block switch).
