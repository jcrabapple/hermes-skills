# model_routes: Pin Cheap Models for OpenAI-Compatible API Clients

Verified 2026-08-21 while wiring the Pebble Index ring to Hermes.

## The API server surface

- The Hermes API server (`platforms.api_server`, `enabled: true`, `extra.host/port`) exposes an **OpenAI-compatible** endpoint: `http://127.0.0.1:8642/v1/chat/completions`.
- Auth: `Authorization: Bearer <API_SERVER_KEY>` — key value lives in `~/.hermes/.env` (read by line-prefix match, never echo it).
- Response shape is standard OpenAI: `{"choices": [{"message": {"content": ...}}]}` — trivially consumed by any OpenAI client lib.
- Trivial round trip measured ~4.5s with the default model (deepseek-v4-pro), ~34K prompt tokens per call (the system prompt is large).

## The fallback trap

An unknown `model` string does **NOT** error. It silently falls back to the gateway **default** model. A generic OpenAI client that hardcodes `gpt-4` (or anything) therefore runs the default model at the default's price. This is by design for compatibility (source comment: existing deployments rely on unknown names falling back).

## Fix: model_routes

Under the api_server block:

```yaml
platforms:
  api_server:
    enabled: true
    extra:
      host: 0.0.0.0
      port: 8642
      model_routes:
        pebble-ring:            # any alias the client sends as `model`
          model: deepseek/deepseek-v4-flash
          provider: openrouter
```

## Adding routes safely

`hermes config set` handles **nested dotted keys** and creates new sub-blocks — verified:

```
hermes config set platforms.api_server.extra.model_routes.pebble-ring.model "deepseek/deepseek-v4-flash"
hermes config set platforms.api_server.extra.model_routes.pebble-ring.provider "openrouter"
```

Always back up first (`cp ~/.hermes/config.yaml ~/.hermes/config.yaml.bak-<date>`) and verify placement with `grep -n -B6 -A6 <alias> ~/.hermes/config.yaml`. **Warning:** the file contains TWO api_server-ish sections (a global one near line ~1106 and `platforms.api_server` near ~1881) — the route belongs under `platforms.api_server.extra`; confirm with grep before/after.

## Verification

Live probe with the alias:

```bash
curl -sS -m 120 -X POST http://127.0.0.1:8642/v1/chat/completions \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d '{"model":"pebble-ring","messages":[{"role":"user","content":"Reply with one word: pong"}]}'
```

The response reports the **routed** model (e.g. the flash alias), not `pebble-ring`. Route applies per-call via config hot-reload — probe before assuming a gateway restart is needed. If a restart IS done anyway, expect ~30s platform blips and dropped active sessions (mobile/web clients reconnect).
