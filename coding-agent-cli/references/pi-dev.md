---
name: coding-agent-cli-pi-dev
description: >
  Install, configure, and use pi.dev (Pi Coding Agent) — a terminal-based
  coding harness with extensions, skills, prompt templates, and themes.
  Use when the user mentions pi.dev, "pi coding agent", `pi` CLI, or wants
  to set up a new terminal coding agent alongside Hermes.
triggers:
  - pi.dev
  - pi coding agent
  - pi install
  - pi config
  - pi packages
  - "@earendil-works/pi-coding-agent"
---

# Pi Coding Agent (pi.dev)

Pi is a minimal terminal coding harness — a coding agent CLI in the same class
as Claude Code, Codex CLI, and Gemini CLI. It's designed for extensibility via
TypeScript extensions, skills, prompt templates, themes, and npm packages.

## Installation

Pi is installed globally via npm. It ships with its own bundled Node.js runtime
on some platforms.

```bash
# npm install (preferred)
npm install -g --ignore-scripts @earendil-works/pi-coding-agent

# curl installer (Linux/macOS)
curl -fsSL https://pi.dev/install.sh | sh
```

**Verify:** `pi --version`

## Directory Layout

| Path | Purpose |
|---|---|
| `~/.pi/agent/settings.json` | Global settings (provider, model, packages, UI) |
| `~/.pi/agent/models.json` | Custom model/provider definitions |
| `~/.pi/agent/auth.json` | API keys and subscription tokens (0600 perms) |
| `~/.pi/agent/AGENTS.md` | Global project instructions (equivalent to CLAUDE.md) |
| `~/.pi/agent/npm/` | User-scoped npm packages (installed extensions) |
| `~/.pi/agent/sessions/` | Session history |
| `.pi/settings.json` | Per-project settings (overrides global) |
| `.pi/npm/` | Project-scoped npm packages |
| `AGENTS.md` / `CLAUDE.md` | Per-project instructions (loaded from cwd and parents) |

## Provider & Model Configuration

### Auth File (`~/.pi/agent/auth.json`)

```json
{
  "anthropic": { "type": "api_key", "key": "sk-ant-..." },
  "openai": { "type": "api_key", "key": "sk-..." },
  "openrouter": { "type": "api_key", "key": "$OPENROUTER_API_KEY" }
}
```

Key field supports: shell commands (`"!command"`), env interpolation (`"$VAR"`), escapes (`"$$"`).

### Custom Models (`~/.pi/agent/models.json`)

Simple providers (Ollama, local servers) — minimal model entries:

```json
{
  "providers": {
    "ollama": {
      "baseUrl": "http://localhost:11434/v1",
      "api": "openai-completions",
      "apiKey": "ollama",
      "models": [
        { "id": "qwen3.5:397b-cloud" },
        { "id": "qwen3-coder-next:cloud" }
      ]
    }
  }
}
```

Cloud providers with full model metadata — needed for reasoning models,
vision, cost tracking, and compatibility flags:

```json
{
  "providers": {
    "neuralwatt": {
      "baseUrl": "https://api.neuralwatt.com/v1",
      "api": "openai-completions",
      "apiKey": "$NEURALWATT_API_KEY",
      "models": [
        {
          "id": "moonshotai/Kimi-K2.6",
          "name": "Kimi K2.6",
          "reasoning": true,
          "input": ["text", "image"],
          "contextWindow": 262144,
          "maxTokens": 65536,
          "cost": { "input": 0.69, "output": 3.22, "cacheRead": 0, "cacheWrite": 0 },
          "compat": {
            "supportsDeveloperRole": false
          }
        }
      ]
    }
  }
}
```

**Model fields reference:**
| Field | Type | Purpose |
|---|---|---|
| `id` | string | Model ID sent to the API (must match provider's model name) |
| `name` | string | Display name in Pi UI |
| `reasoning` | bool | Whether model supports thinking/reasoning |
| `input` | string[] | Input modalities: `"text"`, `"image"` |
| `contextWindow` | int | Total context window in tokens |
| `maxTokens` | int | Max output tokens |
| `cost` | object | Per-million-token pricing: `input`, `output`, `cacheRead`, `cacheWrite` |
| `compat` | object | Compatibility flags (see below) |

**`compat` flags:**
- `supportsDeveloperRole` — `false` if API needs `"system"` role instead of `"developer"`
- `supportsReasoningEffort` — supports `reasoning: { effort }` style
- `maxTokensField` — override field name (default `"max_completion_tokens"`)
- `requiresToolResultName` — tool results need `name` field
- `thinkingFormat` — `"qwen"` for top-level `enable_thinking: true`
- `cacheControlFormat` — `"anthropic"` for Anthropic-style cache markers

### Supported Providers (via env vars or auth.json)

Anthropic, OpenAI, DeepSeek, Google Gemini, Mistral, Groq, Cerebras, xAI,
OpenRouter, Hugging Face, Fireworks, Together AI, Xiaomi MiMo, Kimi, MiniMax,
Azure OpenAI, Amazon Bedrock, Google Vertex AI, Cloudflare AI Gateway/Workers AI.

**Subscription login** (OAuth): `/login` inside Pi for ChatGPT Plus/Pro, Claude Pro/Max, GitHub Copilot.

### Settings (`~/.pi/agent/settings.json`)

Key fields: `defaultProvider`, `defaultModel`, `defaultThinkingLevel`,
`theme`, `quietStartup`, `compaction` (enabled, reserveTokens, keepRecentTokens),
`retry` (enabled, maxRetries, baseDelayMs), `shellCommandPrefix`.

Project settings (`.pi/settings.json`) override global; nested objects merge.

## Essential Packages for Development

Install via `pi install npm:<package>`. Installed packages are tracked in
`settings.json` under `packages` array.

### Recommended for Python/Web Dev

| Package | Purpose | Install |
|---|---|---|
| `pi-web-access` | Web search, URL fetch, GitHub clone, PDF, YouTube | `pi install npm:pi-web-access` |
| `pi-lens` | Real-time code feedback via LSP, linters, formatters, type-checking | `pi install npm:pi-lens` |
| `pi-simplify` | Reviews changed code for clarity and maintainability | `pi install npm:pi-simplify` |
| `pi-subagents` | Delegate tasks to sub-agents, parallel execution | `pi install npm:pi-subagents` |
| `context-mode` | Saves ~98% context window, sandboxed execution, FTS5 KB | `pi install npm:context-mode` |
| `pi-mcp-adapter` | MCP (Model Context Protocol) adapter for tool servers | `pi install npm:pi-mcp-adapter` |

### Management

```bash
pi config        # TUI to enable/disable package resources per-project
pi list          # List installed packages
pi remove npm:X  # Uninstall a package
pi update        # Update pi and installed extensions
```

## Global AGENTS.md (`~/.pi/agent/AGENTS.md`)

Create this file to set project-wide instructions. Pi loads instructions from:
1. `~/.pi/agent/AGENTS.md` (global)
2. `AGENTS.md` or `CLAUDE.md` from parent and current directories

Use `/reload` inside Pi or restart after changes.

### Recommended Global AGENTS.md for Python/Web Dev

See `references/agents-md-template.md` for a complete template covering Python
(uv, pytest, type hints, pathlib), web dev (TypeScript, Vite, Tailwind), and
code quality conventions.

## CLI Usage Patterns

```bash
# Interactive mode
cd /project && pi

# One-shot prompt
pi -p "Summarize this codebase"

# Pipe input
cat README.md | pi -p "Summarize this text"

# Continue previous session
pi -c

# Browse and resume sessions
pi -r

# Named session
pi --name "Refactor auth module"

# With files
pi @README.md "Summarize this"
pi @screenshot.png "What's in this image?"

# Non-interactive with structured output
pi -p "List functions" --mode json

# Switch model
pi --model "claude-sonnet-4" --provider anthropic
```

## In-Session Commands

- `/login` — authenticate with providers
- `/model` or Ctrl+L — switch model
- Shift+Tab — cycle thinking level
- `@` — fuzzy-search files to include
- `!command` — run shell, output sent to model context
- `!!command` — run shell, output NOT sent to model
- `/resume`, `/new`, `/tree`, `/fork`, `/clone` — session management
- `/settings` — edit settings
- `/reload` — reload AGENTS.md and skills

## Pitfalls

- **Ollama cloud models** need the full `model-name:cloud` suffix (e.g. `qwen3.5:397b-cloud`)
- **`--ignore-scripts`** is required on npm install — Pi doesn't need install scripts
- **AGENTS.md precedence** — project-level files don't replace global, they stack
- **Package audit warnings** — low-severity npm audit warnings are common and benign; don't chase them
- **Context window** — with Ollama models capped at 128K/16.4K out, enable `context-mode` package for longer sessions
- **Thinking levels** — not all models support thinking; check `--list-models` output for the `thinking` column
- **API key redaction** — `write_file` and `terminal` tools auto-redact secrets in both output AND file content. Never try to write API keys directly through these tools. Instead: (1) set the key as an env var (`export KEY="..."` in `~/.bashrc` — user must do this manually), (2) reference it in `auth.json` via `$ENV_VAR` interpolation. Pi resolves the env var at runtime.
