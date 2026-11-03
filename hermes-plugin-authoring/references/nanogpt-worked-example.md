# NanoGPT Plugin — Worked Example

The `jcrabapple/hermes-nanogpt` repo on GitHub is a reference-quality example of a complete Hermes plugin distribution. This document captures key architectural decisions and implementation patterns from it.

## Structure

```
hermes-nanogpt/
├── plugin.yaml          ← name: nanogpt, kind: standalone
├── __init__.py          ← register() — wires image gen + 15 tools
├── image_gen.py         ← NanoGPTImageGenProvider (9 models)
├── tools.py             ← 15 tool implementations + JSON schemas
├── after-install.md     ← Post-install setup guide
├── .env.example         ← Template with comments
└── README.md            ← Public docs
```

## Key Pattern: Single register() Does Two Things

```python
def register(ctx):
    # Image gen provider
    ctx.register_image_gen_provider(NanoGPTImageGenProvider())

    # 15 tools
    for name, schema, handler in TOOLS:
        ctx.register_tool(
            name=name, toolset="nanogpt", schema=schema,
            handler=lambda args, _h=handler, **_kw: _h(**args),
            check_fn=lambda: bool(os.getenv("NANOGPT_API_KEY")),
            requires_env=["NANOGPT_API_KEY"],
        )
```

One `kind: standalone` plugin registering both a backend provider and tools — confirms there's no exclusivity constraint.

## Rich requires_env

```yaml
requires_env:
  - name: NANOGPT_API_KEY
    description: "NanoGPT API key for all tools and image generation"
    url: "https://nano-gpt.com/api"
    secret: true
```

The `secret: true` field triggers masked input via `getpass` during `hermes plugins install`.

## TOOLS Export Pattern (tools.py)

```python
TOOLS: list[tuple[str, dict, callable]] = [
    ("nanogpt_web_search", WEB_SEARCH_SCHEMA, _nanogpt_web_search),
    ("nanogpt_web_extract", WEB_EXTRACT_SCHEMA, _nanogpt_web_extract),
    # ... 15 total
]
```

`__init__.py` iterates this list. Clean separation between schema definitions, handler implementations, and registration logic.

## ImageGenProvider Subclass

```python
class NanoGPTImageGenProvider(ImageGenProvider):
    @property
    def name(self) -> str: return "nanogpt"

    def is_available(self) -> bool:
        return bool(os.getenv("NANOGPT_API_KEY"))

    def generate(self, prompt, aspect_ratio=DEFAULT_ASPECT_RATIO, **kwargs):
        # Uses OpenAI-compatible /v1/images/generations endpoint
        # Handles: b64_json response, URL response, errors, timeouts
        # Returns success_response() or error_response()
```

## Tool Local Development Workflow

```bash
ln -sf ~/projects/hermes-nanogpt ~/.hermes/plugins/hermes-nanogpt
# Then add to plugins.enabled in config.yaml
# Restart gateway
```

## GitHub Repo

- **URL:** https://github.com/jcrabapple/hermes-nanogpt
- **Install:** `hermes plugins install jcrabapple/hermes-nanogpt`
- **License:** MIT
