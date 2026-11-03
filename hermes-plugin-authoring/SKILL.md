---
name: hermes-plugin-authoring
description: "Create, structure, and publish Hermes Agent plugins — custom tools, image gen backends, memory providers, and other extensions. Covers plugin.yaml, register(), sub-module organization, check_fn, after-install.md, env var prompts, and git-based distribution."
version: 1.0.0
author: Jason Crabtree
metadata:
  hermes:
    tags: [plugins, hermes-agent, authoring, packaging, distribution]
    related_skills: [hermes-agent-skill-authoring, tool-creation]
---

# Hermes Plugin Authoring

## Overview

Hermes Agent supports a plugin system for extending functionality without editing core code. Plugins can register tools, image generation providers, memory backends, context engines, platform integrations, and more. Plugins live in `~/.hermes/plugins/` and are auto-discovered at session start.

This skill covers the full lifecycle: creating the files, registering functionality, packaging for distribution, and publishing via `hermes plugins install`.

## When to Use

- You need custom tools that don't belong in the Hermes core repo
- You're wrapping an external API as a set of Hermes-native tools
- You want to provide an image gen backend (Flux, DALL-E, etc.) as a plugin
- You've built something useful locally and want to share it as `hermes plugins install owner/repo`
- You're developing a plugin locally and need the symlink workflow

**Don't use for:** Authoring SKILL.md files (use `hermes-agent-skill-authoring`). Adding a tool to Hermes core (that's done in `tools/` directory via PR).

## Plugin Directory Structure

```
~/.hermes/plugins/<plugin-name>/
├── plugin.yaml              # Manifest — REQUIRED
├── __init__.py              # register() function — REQUIRED
├── image_gen.py             # Sub-module for organization (optional)
├── tools.py                 # Sub-module for organization (optional)
├── after-install.md         # Shown after `hermes plugins install` (optional)
├── .env.example             # Copied to real name on install if missing (optional)
└── README.md                # Public docs for the repo (optional, for GitHub)
```

### For bundled (in-repo) plugins, the path is:

```
<hermes-agent-repo>/plugins/<category>/<name>/
```

Bundled plugin categories: `model-providers/`, `image_gen/`, `memory/`, `platforms/`, `context_engine/`, `observability/`, etc.

## plugin.yaml Manifest

```yaml
name: my-plugin              # Lowercase, hyphens, used as plugin identifier
version: 1.0.0
description: "What this plugin does — one or two sentences."
author: Your Name
kind: standalone              # standalone | backend | memory | context_engine | platform
requires_env:
  - MY_API_KEY                # Simple string format (backwards-compatible)
```

### Rich requires_env format (recommended for distributable plugins):

```yaml
requires_env:
  - name: MY_API_KEY
    description: "API key for the service"
    url: "https://example.com/get-api-key"
    secret: true               # Prompts with getpass (masked input)
```

The installer (`hermes plugins install`) checks `requires_env` against `~/.hermes/.env` and prompts for any missing values. The rich format shows description and signup URL during install.

### kind values:

| kind | What it registers | Example |
|------|------------------|---------|
| `standalone` | Tools, platforms, or anything via register() | Tool plugins |
| `backend` | An image gen provider backend | Image gen plugins |
| `memory` | A memory provider plugin | memory/ plugins |
| `context_engine` | A context engine plugin | context_engine/ plugins |

A `standalone` plugin can register tools AND image gen providers in the same `register()` — these registration paths are independent.

## __init__.py — The register() Function

The plugin's `__init__.py` is loaded by Hermes at every session start. It must export a `register()` function that receives a `ctx` object:

```python
from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


def register(ctx: Any) -> None:
    """Register everything this plugin provides."""
    # Register tools — one per ctx.register_tool() call
    ctx.register_tool(
        name="my_tool",
        toolset="my-plugin",      # Group name shown in tool listings
        schema={
            "name": "my_tool",
            "description": "What this tool does",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query",
                    },
                },
                "required": ["query"],
            },
        },
        handler=lambda args, _h=_my_function, **_kw: _h(**args),
        check_fn=lambda: bool(os.getenv("MY_API_KEY")),   # Conditional registration
        requires_env=["MY_API_KEY"],
    )

    # Register image gen provider
    ctx.register_image_gen_provider(MyImageGenProvider())
```

### ctx.register_tool() parameters:

| Parameter | Required | Description |
|-----------|----------|-------------|
| `name` | yes | Tool name (lowercase, underscores) |
| `toolset` | yes | Group name for /tools listing |
| `schema` | yes | OpenAI-compatible JSON Schema for the tool |
| `handler` | yes | Callable that receives kwargs, returns string |
| `check_fn` | no | Callable returning bool — tool only registers if True |
| `requires_env` | no | List of env var names — tool gating |
| `disabled_by_default` | no | Tool exists but needs explicit enable |

### The check_fn Pattern

`check_fn` gates tool registration at session start. The canonical pattern:

```python
def _check_fn() -> bool:
    return bool(os.getenv("NANOGPT_API_KEY"))

ctx.register_tool(..., check_fn=_check_fn)
```

This means the tool simply doesn't exist in the session if the API key isn't set — cleaner than runtime errors.

### Handler function contract

Tool handlers must accept keyword arguments (from the schema properties) and return a **string** — typically JSON:

```python
import json

def _my_tool_handler(query: str, limit: int = 10) -> str:
    try:
        result = some_api_call(query=query, limit=limit)
        return json.dumps({"success": True, "data": result})
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})
```

## Sub-Module Organization

For large plugins (10-50KB+), split into separate Python files to keep things maintainable:

```
__init__.py     ← Minimal — just register() with imports
image_gen.py    ← ImageGenProvider subclass, model catalog, config helpers
tools.py        ← Tool handler functions + JSON schema dicts + TOOLS list
```

`__init__.py` imports from sibling modules:

```python
from .image_gen import register_image_gen_provider
from .tools import TOOLS, TOOLSET

def register(ctx):
    register_image_gen_provider(ctx)
    for name, schema, handler in TOOLS:
        ctx.register_tool(name=name, toolset=TOOLSET, schema=schema,
                          handler=lambda args, _h=handler, **_kw: _h(**args),
                          check_fn=_check_fn,
                          requires_env=["MY_API_KEY"])
```

### Export pattern for tools.py

Export a `TOOLS` list that `__init__.py` iterates over:

```python
# tools.py
TOOLS: list[tuple[str, dict, callable]] = [
    ("tool_name", SCHEMA_DICT, _handler_function),
    ...
]
```

## Registering skills from a plugin

`ctx.register_skill(...)` ships a reference skill with the plugin so routing can load it on demand.
Keep the description within the routing budget (~57-60 chars), starting with "Use when", and put no
workflow summary inside it — the description is the router's only signal. The body should point at
CLI usage, safety rules, and interpretation rather than duplicating the plugin README.

Before planning a hook-based plugin, read `hermes_cli.plugins.VALID_HOOKS` (and its inline
contracts): hooks exist only for events with real fire-sites, and there is no cron run/delivery
hook — to reshape cron delivery, change the job's `deliver`/`--failure-deliver` fields instead.

## after-install.md

Displayed by `hermes plugins install` after cloning. Should cover:

1. Setting required env vars (if not prompted automatically)
2. Enabling the plugin: `hermes plugins enable <name>`
3. Restarting the gateway: `hermes gateway restart`
4. Verification steps: `hermes tools` or test commands
5. What the plugin provides (table of tools/features)
6. Optional advanced configuration

## .env.example

Auto-copied to `.env` on install if the real file doesn't exist. Comment format:

```bash
# Required: API key for this plugin
# Get one at https://example.com/api-keys
MY_API_KEY=your-key-here

# Optional: Override default endpoint
# MY_BASE_URL=https://api.example.com
```

## Publishing to GitHub

### Local development workflow

```bash
# Symlink for live development without reinstalling
ln -sf ~/projects/my-plugin ~/.hermes/plugins/my-plugin
# Enable in config.yaml, restart gateway
```

### Create the repo

```bash
cd ~/projects/my-plugin
git init
git add -A
git commit -m "Initial commit: my Hermes plugin"
gh repo create my-org/my-plugin --public --push
```

### Install from GitHub

```bash
hermes plugins install my-org/my-plugin
```

This resolves to `https://github.com/my-org/my-plugin.git`, clones it to `~/.hermes/plugins/my-plugin/`, reads `plugin.yaml`, prompts for env vars, shows `after-install.md`, and asks to enable.

### Rich requires_env in plugin.yaml for marketplace readiness

```yaml
requires_env:
  - name: NANOGPT_API_KEY
    description: "NanoGPT API key for all tools and image generation"
    url: "https://nano-gpt.com/api"
    secret: true
```

When present, `hermes plugins install` will:
1. Check if `NANOGPT_API_KEY` is already set in `~/.hermes/.env`
2. If not, prompt the user with the description and URL
3. If `secret: true`, mask the input with getpass
4. Save to `.env` automatically

## ImageGenProvider Interface

To create an image gen backend plugin, subclass `ImageGenProvider` from `agent.image_gen_provider`:

```python
from agent.image_gen_provider import (
    DEFAULT_ASPECT_RATIO,
    ImageGenProvider,
    error_response,
    resolve_aspect_ratio,
    save_b64_image,
    success_response,
)

class MyImageGenProvider(ImageGenProvider):
    @property
    def name(self) -> str:
        return "my-provider"              # Config key: image_gen.provider

    @property
    def display_name(self) -> str:
        return "My Provider"               # UI display name

    def is_available(self) -> bool:
        return bool(os.getenv("MY_API_KEY"))

    def list_models(self) -> list[dict]:
        return [{"id": "model-id", "display": "Model Name", ...}]

    def get_setup_schema(self) -> dict:
        return {
            "name": "My Provider",
            "badge": "paid",              # "paid" | "free" | "subscription"
            "tag": "Description",
            "env_vars": [{"key": "MY_API_KEY", "prompt": "...", "url": "..."}],
        }

    def generate(self, prompt: str, aspect_ratio: str = DEFAULT_ASPECT_RATIO,
                 **kwargs) -> dict:
        # Call API, return success_response() or error_response()
        ...
```

The `generate()` method must return one of:
- `success_response(image=path_or_url, model=..., prompt=..., aspect_ratio=..., provider=..., extra=...)`
- `error_response(error=..., error_type=..., provider=..., ...)`

## How Hermes Discovers Plugins

The plugin scanner walks `~/.hermes/plugins/` recursively:

```
~/.hermes/plugins/<name>/plugin.yaml         ← Top-level plugin
~/.hermes/plugins/<category>/<name>/plugin.yaml  ← Categorized plugin
```

Both are found. The `plugins.enabled` config list uses the name from `plugin.yaml`.

When running from source (development), bundled plugins at `<repo>/plugins/` are also discovered.

### Bridging Pip-Installed Provider Packages

When a memory provider, context engine, or backend is distributed as a standalone pip package (e.g. `mnemosyne-hermes`), installing it into Hermes' venv is necessary but not sufficient for auto-discovery. Hermes' directory discovery (`discover_memory_providers()`) specifically scans `~/.hermes/plugins/<name>/` for directory modules containing `__init__.py` and `plugin.yaml`.

To bridge a pip-installed provider package into Hermes:

1. Install the package into Hermes' dedicated venv:
   ```bash
   ~/.hermes/hermes-agent/venv/bin/pip install <package-name>
   ```
2. Create a bridge directory under `~/.hermes/plugins/`:
   ```bash
   mkdir -p ~/.hermes/plugins/<provider-name>
   ```
3. Add `plugin.yaml`:
   ```yaml
   name: <provider-name>
   description: "Description of the provider"
   kind: memory  # or backend, context_engine
   ```
4. Add `__init__.py` re-exporting the provider class or module:
   ```python
   from <package_module> import <ProviderClass>

   __all__ = ["<ProviderClass>"]
   ```
5. Verify recognition:
   ```bash
   hermes memory status  # or hermes status
   ```

## Installing and rolling out a plugin you did not write

Authoring is half the lifecycle; consuming someone else's plugin safely is the other
half. Third-party plugins run inside the gateway process with the same tool access the
agent has, and some of them can gate tool calls or rewrite model context. So adoption is
a staged rollout, not one `install` + `enable`.

0. **Source-review BEFORE installing, from a scratch clone, not the install target.** Clone the repo
   into the scratch dir and read it first: grep the tree for outbound-network calls (`httpx`,
   `requests`, `urllib`, raw `socket`), file writes/`unlink` targets, `environ` reads, and
   `subprocess`/`eval`/`exec`. The question to answer for each hit: does it touch only its own
   plugin-data dir and only the documented external service? Note any in-process patching of Hermes
   modules (`tools.registry.registry._generation`-style) — that is legitimate but is the thing to name
   in the report and to suspect after Hermes upgrades. If the plugin is ALREADY installed, do the same
   review against `~/.hermes/plugins/<name>`, then verify the local tree matches upstream: `git fetch`,
   `git diff --stat HEAD origin/master` — a tree with an empty diff is identical even when HEAD is a
   merge commit ahead, so no reinstall is needed; confirm with `diff -r --exclude=.git` against the
   scratch clone. Finish with `hermes plugins doctor <name>` (imports and registers; prints tool/hook
   counts).
1. **Review the tree, then freeze the commit you reviewed.** `hermes plugins install
owner/repo` clones the DEFAULT BRANCH HEAD, which is not necessarily the tree you read.
After install: `git -C ~/.hermes/plugins/<name> checkout <sha>`. Reviewing a tagged
release while running main is the classic mismatch.
2. **Read every scanner flag before overriding it.** The install-time scanner prints
CAUTION/blocked findings and needs `--force` to proceed. Sensitive tokens (`printenv`,
`rm`) appearing inside a plugin's own read-only/SKIP allowlist are false positives: that
list names commands the plugin BYPASSES, not commands it invokes. Open the flagged file,
read the cited lines, then re-run with `--force` — and tell the user what was flagged and
why you overrode it, because a future scan report will mention it again.
3. **Set safe defaults BEFORE enabling, not after.** For any plugin that can gate or
rewrite context, first install means: pre-tool gate OFF, context engine off or shadow,
curation not applying. An enforcing gate on an unfamiliar extension can block real work
with no receipts to justify it — observe first, grant authority later.
4. **Restart the gateway, then prove registration with a live probe.** `hermes plugins
list` showing `enabled` proves discovery, not registration — `check_fn` can silently drop
every tool (pitfall 9), and a gateway that never restarted serves the old module set.
The end-to-end proof is one fresh session:

   ```bash
   hermes chat -q "Call the <plugin_tool> tool once. Then reply with exactly: <field>=... from its output."
   ```

   Grep the transcript for a value only the real implementation can emit — a provenance
   field (`transport=local-telemetry`), a version, a mode. A model can invent a plausible
   answer; it cannot know the plugin's internal provenance string without executing it.
   No such value in the output means registration is unproven, so check
   `hermes gateway status` and the plugin's `check_fn` instead of trusting the prose.
5. **Check the version gate BEFORE promising an install.** `requires_hermes` (and other
   `requires_*` specs) is enforced twice: at `hermes plugins install` time, and again at
   loader import time (`plugins_loader.py` records the plugin as failed and skips it).
   `hermes plugins validate` only checks that the spec PARSES — it passes even when the
   spec is unsatisfied, so a clean validate is not compatibility evidence. `--force` does
   not bypass an unsatisfied version spec. Run `hermes plugins doctor <name>` before
   enable: that is the command that actually imports and registers, and it prints
   `0 tool(s), 0 hook(s)` for dashboard-only plugins, which is a PASS, not a failure.
6. **When the version gate blocks but everything else checks out, install manually.**
   `git clone --depth 1 <url> ~/.hermes/plugins/<name>`, then `hermes plugins adopt
   <name>` (reads the git origin, writes the provenance row, makes it a tracked git
   install), then edit the manifest's `requires_hermes` spec to match the running version
   — keep the original as `plugin.yaml.orig`. Re-run doctor to confirm discovery, import,
   and registration. `hermes plugins update` will restore the upstream manifest and
   re-break registration (possibly with a dirty-tree conflict), so re-apply the patch or
   get the host onto the required version after each update.
7. **Promote behavior changes on a schedule.** See
   `references/third-party-plugin-rollout.md` for the observe -> review -> advisory
   staircase, the install recipe, and the cron watchdogs that implement it.
   See `references/herald-push.md` for the herald-push plugin + Herald Android client
   integration (ntfy push, phone tools, dashboard-only registration).

## Common Pitfalls

1. **Using `kind: backend` when you also want to register tools.** A plugin's `kind` is metadata for categorization, not a constraint. Use `kind: standalone` for mixed plugins, or just use any value — the `register()` function can call `ctx.register_tool()` AND `ctx.register_image_gen_provider()` regardless.

2. **Handler closure bug with lambda.** The standard pattern `lambda args, _h=handler: _h(**args)` captures `_handler` by value. Without the default argument, all tools would call the last handler in the loop. ALWAYS use the default-arg capture pattern. Additionally, Hermes passes extra kwargs (like `task_id`) to handlers — the lambda **must** accept `**_kw` or `**kwargs` to absorb them, otherwise you get `TypeError: got an unexpected keyword argument 'task_id'`. Correct pattern:
   ```python
   handler=lambda args, _h=handler, **_kw: _h(**args),
   ```

3. **Hardcoded paths in distributable plugins.** Use `os.path.expanduser("~/.hermes/...")` instead of hardcoded `/home/user/...` paths. Or better, use Hermes' `get_hermes_home()` from `hermes_constants`.

4. **Forgetting `from __future__ import annotations`.** Not strictly required, but convention in Hermes plugins for forward compatibility with newer Python type syntax.

5. **Plugin loaded but tools not showing.** Check: (a) is `NANOGPT_API_KEY` set in `~/.hermes/.env` and loaded into the gateway process? (b) did you run `hermes gateway restart`? (c) is the plugin in `plugins.enabled` in config? (d) did a new session start after enabling?

6. **after-install.md not showing on `hermes plugins install`.** The file must be at the root of the cloned repo directory, named exactly `after-install.md`.

7. **`.env.example` not auto-copied.** The installer only copies `.example` files if the target file doesn't already exist. The target filename strips one extension: `config.yaml.example` → `config.yaml`.

8. **Cross-harness plugins with nested `.hermes-plugin/` layout.** Multi-agent plugins (e.g., `obra/superpowers`) often place `plugin.yaml` inside `.hermes-plugin/` instead of the root. Hermes' plugin manager reports a warning ("doesn't contain plugin.yaml... may not be a valid Hermes plugin") yet clones it to `~/.hermes/plugins/<name>`. To make it fully discoverable and recognized as a `git` source, flatten by symlinking or copying the manifest and entry point to the root:
   ```bash
   cd ~/.hermes/plugins/<name>
   ln -sf .hermes-plugin/plugin.yaml plugin.yaml
   ln -sf .hermes-plugin/__init__.py __init__.py
   ```
   Then verify discovery with `hermes plugins list --plain` (source should show `git` and status `enabled`).

9. **Plugin name clashes with bundled plugin.** User plugins shadow bundled plugins. If you name yours `nanogpt`, it won't conflict with anything unless Hermes ships a `nanogpt` plugin later.

9. **check_fn causing tools to silently not register.** If `check_fn` returns False, the tool simply doesn't appear in the session. There's no warning. Debug by temporarily removing the `check_fn` or adding a log in the function.

10. **`hermes gateway restart` kills the current session.** The restart stops the gateway process, which terminates the running Hermes session. Any in-flight tool calls are lost, and you'll see "Command interrupted" in the session output. After restart, start a **new session** to test plugin changes. Set `timeout >= 30` when running `hermes gateway restart` from a foreground terminal call.

11. **Cross-harness plugins hide their Hermes manifest in `.hermes-plugin/`.** Plugins that support many agents (Claude, Cursor, Codex, Kimi, Pi...) ship a `.hermes-plugin/plugin.yaml` + `.hermes-plugin/__init__.py` subdirectory (e.g. `obra/superpowers`). Hermes' scanner does **not** look there — it only finds `plugin.yaml`/`plugin.yml` or portable `plugin.json` at the plugin root. Result: `hermes plugins install owner/repo` prints "doesn't contain plugin.yaml, plugin.json, or __init__.py... may not be a valid Hermes plugin" yet still clones + enables it, and the plugin appears in `hermes plugins list` (version read from `package.json` or an accidental category-scan of `.hermes-plugin/plugin.yaml`) without ever loading. **Fix:** flatten by symlinking the two files to the plugin root, then verify with `hermes plugins list --plain` (source should flip to `git`): `cd ~/.hermes/plugins/<name> && ln -sf .hermes-plugin/plugin.yaml plugin.yaml && ln -sf .hermes-plugin/__init__.py __init__.py`. Confirm the load by importing the module and calling `register()` against a stub `ctx` that records `register_skill`/`register_hook` calls.

## Reference: NanoGPT Worked Example

See `references/nanogpt-worked-example.md` for a complete real-world example: the `jcrabapple/hermes-nanogpt` plugin that ships 15 tools + an image gen backend through a single `register()` function. This is the HTTP-API reference implementation.

## Reference: ADB Tools Worked Example

See `references/adb-tools-worked-example.md` for the subprocess-based pattern: the `hermes-adb` plugin that wraps the local `adb` binary. Covers binary discovery with fallback chains, `check_fn` gating on binary existence, optional device targeting with auto-detection, file-producing tools (screenshot capture/pull/cleanup), and logcat filter expression handling. This is the subprocess/local-binary reference implementation.

See `references/nanogpt-tools-plugin.md` for the specific nanogpt-tools plugin conventions (file location, auth headers, schema naming, 4-step checklist for adding new tools, and the API endpoint discovery pattern).

See `references/kagi-tools-worked-example.md` for a subprocess/CLI-wrapping worked example: the `kagi-tools` plugin that wraps `kagi-cli` locally (not HTTP). Covers tiered auth gating (3 credential levels via `check_fn`), CLI binary PATH handling for systemd, output-format variation between subcommands, and credential provisioning during install.

## Plugin Code Changes Require Gateway Restart

Plugins are loaded into the gateway process at session start. Patching `__init__.py` or any plugin source file **will not take effect** until `hermes gateway restart` runs. During local development, even clearing `__pycache__/` won't help — the running process already has the old module imported.

```bash
# After editing plugin source:
hermes gateway restart
# Then start a new session to test
```

If you're mid-session and discover a plugin bug, you can patch the source and note that the fix requires a restart — the current session won't see it.

**Activating from a session that itself runs inside the gateway** (a kanban worker or orchestrator
card): never restart in-process — the restart kills the worker before its completion report is
delivered. Schedule the restart detached from outside the gateway process instead
(`systemd-run --user --on-active=10m hermes gateway restart`), give it enough delay for the
completion notification to land, and tell the user the restart time and that a new session is
required afterward.

## Adding a New Tool to an Existing Plugin

When a plugin already exists (e.g., `nanogpt-tools` with 15 tools), adding a new tool requires exactly 4 edits:

1. **Add the handler function** in `__init__.py` (or `tools.py` if split). Follow the existing pattern: `_check_key()` guard, build payload, `requests.post()`, `_tool_success()`/`_tool_error()` return.

2. **Add the schema dict** (e.g., `LINKEDIN_SCHEMA`). Place it near related schemas. Include `name`, `description`, `parameters` with types and descriptions, and `required`.

3. **Add to the registration list** in `register()`. Append a tuple `("tool_name", SCHEMA, _handler)` to the `tools` list.

4. **Update `plugin.yaml` description** to mention the new capability.

5. **Verify**: `python3 -c "import __init__; print('OK')"` in the plugin dir, then restart gateway.

### Discovery pattern for new API endpoints

When adding a tool for a newly-discovered API endpoint:

```python
# Probe with empty/minimal payloads to discover required params
import json, urllib.request, urllib.error
for path in ["/api/v1/newservice", "/api/v1/newservice/profile", ...]:
    req = urllib.request.Request(base + path, data=b'{}', headers={...}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"{path}: {resp.status}")
    except urllib.error.HTTPError as e:
        # 400 = endpoint exists, missing params (good!)
        # 404 = endpoint doesn't exist
        print(f"{path}: HTTP {e.code} - {e.read().decode()[:200]}")
```

A 400 with a descriptive error message tells you the required parameters. Then send a real payload to discover the response schema.

## Verification Checklist

- [ ] `plugin.yaml` exists at plugin root with valid YAML
- [ ] `__init__.py` exists with a `def register(ctx)` function
- [ ] Plugin compiles: `python3 -c "import py_compile; py_compile('__init__.py')"`
- [ ] `requires_env` vars are documented in `.env.example`
- [ ] After installing, `hermes tools` shows the plugin's tools
- [ ] A live probe (`hermes chat -q "Call the <tool> ..."`) shows the tool EXECUTING and
      emitting a plugin-internal value — being listed is not proof of registration
- [ ] After installing, `hermes plugins list` shows the plugin
- [ ] All handler functions return `json.dumps(...)` strings, not plain dicts
- [ ] Handler closure uses `_h=handler` default-arg capture AND `**_kw` to absorb extra kwargs like `task_id`
- [ ] No hardcoded user paths (use `os.path.expanduser` or `get_hermes_home()`)
- [ ] `after-install.md` is present if you want post-install instructions
- [ ] Git repo is public (for `hermes plugins install owner/repo`)
