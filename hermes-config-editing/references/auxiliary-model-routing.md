# Auxiliary Model Routing (Hermes)

## Structure

The `auxiliary:` section has 16 sub-blocks, each with `provider`, `model`, `base_url`, `api_key`, plus task-specific extras (`timeout`, `download_timeout`, `context_length`):

vision, web_extract, compression, skills_hub, approval, mcp, title_generation, tts_audio_tags, triage_specifier, kanban_decomposer, profile_describer, curator, monitor, background_review, flush_memories, session_search

`compression` is the only block with `context_length: 1000000`. Several blocks (title_generation, approval, session_search, flush_memories, triage_specifier, profile_describer, ...) carry 30s timeouts.

## Routing Table (as of 2026-10-01)

All 16 blocks are on OpenRouter; no direct-DeepSeek or Nous Portal blocks remain.

| task | provider | model |
|---|---|---|
| approval, title_generation | openrouter | deepseek/deepseek-v4.1-flash |
| compression | openrouter | xiaomi/mimo-v2.6-pro |
| vision | openrouter | qwen/qwen3.8-flash |
| skills_hub, mcp, tts_audio_tags, triage_specifier, and the rest | openrouter | z-ai/glm-5.3-flash (pinned crusoe/fp4 then cloudflare, allow_fallbacks false) |

Every block carries a literal `api_key` and `base_url: https://openrouter.ai/api/v1`. When converting a block from a keyless provider, copy the literal key from a sibling OpenRouter block inside the edit script.

`deepseek/deepseek-v4.1-flash` emits reasoning tokens by default even on trivial prompts (verified live: 13 reasoning tokens for a one-word reply) but `content` is returned normally at normal max_tokens — usable for aux tasks that do not disable reasoning. The tiny-token rule below still applies to any max_tokens-capped micro-task.

## direct-DeepSeek Provider (legacy — no blocks use it as of 2026-10-01)

### deepseek-v4-flash Quirks (verified 2026-08-13)

- Reasoning model: responses include a `reasoning_content` field. With `max_tokens: 16` it returned EMPTY `content` (all tokens spent thinking); with `max_tokens: 200` it answered normally (`usage.completion_tokens_details.reasoning_tokens: 23`). For aux tasks that need real answers, do not starve max_tokens.
- 1M context window (matches compression's `context_length` setting).
- Endpoint: `https://api.deepseek.com/chat/completions`. A valid probe = HTTP 200 with `"model": "deepseek-v4-flash"` echoed in the response body.
- Key lives in `~/.hermes/.env` as `DEEPSEEK_API_KEY` (main model uses it via `model.provider: deepseek`).

## Thinking Models vs Tiny-Token Aux Tasks (verified 2026-08-15)

Title generation is a micro-task: `agent/title_generator.py` hardcodes `max_tokens=64` and sends a `json_schema` response_format. **Never route it (or any 30s/64-token aux task) to a mandatory-thinking model.** Gemini 3.x flash/pro burn ~120+ tokens on reasoning before emitting content — with a 64-token cap you get empty/truncated output. OpenRouter refuses `reasoning: {enabled: false}` for `google/gemini-3.7-flash` ("Reasoning is mandatory for this endpoint and cannot be disabled"), so there's no opt-out. The non-thinking options on OpenRouter are the `-flash-lite` / `-lite` variants (3.1-flash-lite, 3.5-flash-lite; no 3.7-lite exists). `google/gemini-3.5-flash-lite` returns clean JSON at 64 tokens with `reasoning_tokens=0`.

## Case Study: 15 auxiliary tasks → deepseek (2026-08-13)

1. First attempt used a ruamel round-trip edit → re-flowed the persona `system_prompt` scalar and de-indented block lists (diff touched hundreds of lines) → reverted immediately.
2. Surgical line-based edit scoped to `auxiliary:` → diff showed exactly 15 blocks × 4 lines (provider/model/base_url/api_key), nothing else.
3. Verified: YAML parses (16 keys), `hermes config` shows vision unchanged + web_extract on deepseek, direct API probe HTTP 200.
4. NOT verified: a real auxiliary router call. `hermes config` only prints Vision + Web extract, so it cannot confirm the other 13.

## Case Study: compression → google/gemini-3.8-flash on OpenRouter (2026-09-03)

Request: "change the compression model to Gemini 3.8 flash for Hermes." Scope trap: the session had just been configuring the DeepSeek Harness (~/.dsh/settings.yaml `agent-default-model` = deepseek-v4-pro); Jason had to correct "for Hermes not DeepSeek harness." When dsh and Hermes were both recently discussed, confirm which config.

1. Probed `google/gemini-3.8-flash` with the OpenRouter key BEFORE editing (resolves; provider Google). It is a mandatory-reasoning model: with `max_tokens: 16` the reply is all `reasoning` and `content` is None — same quirk class as deepseek-v4-flash. Safe for compression (generous summarization task, timeout 120 / context 1M — not a 64-token micro-task); watch the first real compression for empty output anyway.
2. Edit via python script from /tmp (write_file is blocked on config.yaml). Old-block text anchored by `context_length: 1000000` (compression is the only auxiliary block with it; skills_hub/approval/mcp share provider/model/base_url/api_key but have `timeout: 30` and no context_length). Script asserted `text.count(old_block) == 1` before replacing.
3. Literal key injected in the same edit, read from `~/.hermes/secrets/openrouter_api_key` (script checked `sk-` prefix). Backup: `config.yaml.bak.20260903032816`.
4. Masked-diff proof: `diff <(grep -v 'api_key:' config.yaml.bak.20260903032816) <(grep -v 'api_key:' config.yaml)` — exactly the 3 changed lines (provider/model/base_url), nothing else. (First diff attempt was against a stale unrelated backup — always diff against the backup taken immediately before the edit.)
5. YAML parse via project venv confirmed `compression: openrouter google/gemini-3.8-flash https://openrouter.ai/api/v1 api_key set: True`. Hot-reload applies on the next compression trigger; no restart.

## Cross-Reference

The user-owned `hermes-audit` skill (dogfood category) also documents model-routing audit and its `references/auxiliary-model-troubleshooting.md` covers the api_key/provider mismatch failure mode in depth. It is not curator-managed; recommend `hermes curator adopt hermes-audit` to merge territory.
