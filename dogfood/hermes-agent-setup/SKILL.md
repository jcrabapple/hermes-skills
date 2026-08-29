---
name: hermes-agent-setup
description: Help users configure Hermes Agent — CLI usage, setup wizard, model/provider selection, tools, skills, voice/STT/TTS, gateway, and troubleshooting. Use when someone asks to enable features, configure settings, or needs help with Hermes itself.
version: 1.2.0
author: Hermes Agent
tags: [setup, configuration, tools, stt, tts, voice, hermes, cli, skills]
---

# Hermes Agent Setup & Configuration

Use this skill when a user asks about configuring Hermes, enabling features, setting up voice, managing tools/skills, or troubleshooting.

## Key Paths

- Config: `~/.hermes/config.yaml`
- API keys: `~/.hermes/.env`
- Individual secrets: `~/.hermes/secrets/`
- Skills: `~/.hermes/skills/`
- Hermes install: `~/.hermes/hermes-agent/`
- Venv: `~/.hermes/hermes-agent/venv/`

> **Centralized secrets management:** If you're using Infisical to manage API keys
> centrally, see the `infisical-secrets` skill. Hermes itself boots from `~/.hermes/.env`
> (which must exist for the gateway to start), but cron jobs and subagents can pull
> secrets from Infisical via `infisical run --` instead of holding duplicate copies.

## CLI Overview

Hermes is used via the `hermes` command (or `python -m hermes_cli.main` from the repo).

### Core commands:

```
hermes                          Interactive chat (default)
hermes chat -q "question"       Single query, then exit
hermes chat -m MODEL            Chat with a specific model
hermes -c                       Resume most recent session
hermes -c "project name"        Resume session by name
hermes --resume SESSION_ID      Resume by exact ID
hermes -w                       Isolated git worktree mode
hermes -s skill1,skill2         Preload skills for the session
hermes --yolo                   Skip dangerous command approval
```

### Configuration & setup:

```
hermes setup                    Interactive setup wizard (provider, API keys, model)
hermes model                    Interactive model/provider selection
hermes config                   View current configuration
hermes config edit              Open config.yaml in $EDITOR
hermes config set KEY VALUE     Set a config value directly
hermes login                    Authenticate with a provider
hermes logout                   Clear stored auth
hermes doctor                   Check configuration and dependencies
```

### Tools & skills:

```
hermes tools                    Interactive tool enable/disable per platform
hermes skills list              List installed skills
hermes skills search QUERY      Search the skills hub
hermes skills install NAME      Install a skill from the hub
hermes skills config            Enable/disable skills per platform
```

### Gateway (messaging platforms):

```
hermes gateway run              Start the messaging gateway
hermes gateway install          Install gateway as background service
hermes gateway status           Check gateway status
```

### Session management:

```
hermes sessions list            List past sessions
hermes sessions browse          Interactive session picker
hermes sessions rename ID TITLE Rename a session
hermes sessions export ID       Export session as markdown
hermes sessions prune           Clean up old sessions
```

### Other:

```
hermes status                   Show status of all components
hermes cron list                List cron jobs
hermes insights                 Usage analytics
hermes update                   Update to latest version
hermes pairing                  Manage DM authorization codes
```

## Setup Wizard (`hermes setup`)

The interactive setup wizard walks through:
1. **Provider selection** — OpenRouter, Anthropic, OpenAI, Google, DeepSeek, and many more
2. **API key entry** — stores securely in the env file
3. **Model selection** — picks from available models for the chosen provider
4. **Basic settings** — reasoning effort, tool preferences

Run it from terminal:
```bash
cd ~/.hermes/hermes-agent
source venv/bin/activate
python -m hermes_cli.main setup
```

To change just the model/provider later: `hermes model`

## Skills Configuration (`hermes skills`)

Skills are reusable instruction sets that extend what Hermes can do.

### Managing skills:

```bash
hermes skills list              # Show installed skills
hermes skills search "docker"   # Search the hub
hermes skills install NAME      # Install from hub
hermes skills config            # Enable/disable per platform
```

### Per-platform skill control:

`hermes skills config` opens an interactive UI where you can enable or disable specific skills for each platform (cli, telegram, discord, etc.). Disabled skills won't appear in the agent's available skills list for that platform.

### Loading skills in a session:

- CLI: `hermes -s skill-name` or `hermes -s skill1,skill2`
- Chat: `/skill skill-name`
- Gateway: type `/skill skill-name` in any chat

## Voice Messages (STT)

Voice messages from Telegram/Discord/WhatsApp/Slack/Signal are auto-transcribed when an STT provider is available.

### Provider priority (auto-detected):
1. **Local faster-whisper** — free, no API key, runs on CPU/GPU
2. **Groq Whisper** — free tier, needs GROQ_API_KEY
3. **OpenAI Whisper** — paid, needs VOICE_TOOLS_OPENAI_KEY

### Setup local STT (recommended):

```bash
cd ~/.hermes/hermes-agent
source venv/bin/activate
pip install faster-whisper
```

Add to config.yaml under the `stt:` section:
```yaml
stt:
  enabled: true
  provider: local
  local:
    model: base  # Options: tiny, base, small, medium, large-v3
```

Model downloads automatically on first use (~150 MB for base).

### Setup Groq STT (free cloud):

1. Get free key from https://console.groq.com
2. Add GROQ_API_KEY to the env file
3. Set provider to groq in config.yaml stt section

### Verify STT:

After config changes, restart the gateway (send /restart in chat, or restart `hermes gateway run`). Then send a voice message.

## Voice Replies (TTS)

Hermes can reply with voice when users send voice messages.

### TTS providers (set API key in env file):

| Provider | Env var | Free? |
|----------|---------|-------|
| ElevenLabs | ELEVENLABS_API_KEY | Free tier |
| OpenAI | VOICE_TOOLS_OPENAI_KEY | Paid |
| Kokoro (local) | None needed | Free |
| Fish Audio | FISH_AUDIO_API_KEY | Free tier |

### Voice commands (in any chat):
- `/voice on` — voice reply to voice messages only
- `/voice tts` — voice reply to all messages
- `/voice off` — text only (default)

## Enabling/Disabling Tools (`hermes tools`)

### Interactive tool config:

```bash
cd ~/.hermes/hermes-agent
source venv/bin/activate
python -m hermes_cli.main tools
```

This opens a curses UI to enable/disable toolsets per platform (cli, telegram, discord, slack, etc.).

### After changing tools:

Use `/reset` in the chat to start a fresh session with the new toolset. Tool changes do NOT take effect mid-conversation (this preserves prompt caching and avoids cost spikes).

### Common toolsets:

| Toolset | What it provides |
|---------|-----------------|
| terminal | Shell command execution |
| file | File read/write/search/patch |
| web | Web search and extraction |
| browser | Browser automation (needs Browserbase) |
| image_gen | AI image generation |
| mcp | MCP server connections |
| voice | Text-to-speech output |
| cronjob | Scheduled tasks |

## Installing Dependencies

Some tools need extra packages:

```bash
cd ~/.hermes/hermes-agent && source venv/bin/activate

pip install faster-whisper    # Local STT (voice transcription)
pip install browserbase       # Browser automation
pip install mcp               # MCP server connections
```

## Config File Reference

The main config file is `~/.hermes/config.yaml`. Key sections:

```yaml
# Model and provider
model:
  default: anthropic/claude-opus-4.6
  provider: openrouter

# Agent behavior
agent:
  max_turns: 90
  reasoning_effort: high    # xhigh, high, medium, low, minimal, none

# Voice
stt:
  enabled: true
  provider: local           # local, groq, openai
tts:
  provider: elevenlabs      # elevenlabs, openai, kokoro, fish

# Display
display:
  skin: default             # default, ares, mono, slate
  tool_progress: full       # full, compact, off
  background_process_notifications: all  # all, result, error, off
```

Edit with `hermes config edit` or `hermes config set KEY VALUE`.

## Gateway Commands (Messaging Platforms)

| Command | What it does |
|---------|-------------|
| /reset or /new | Fresh session (picks up new tool config) |
| /help | Show all commands |
| /model [name] | Show or change model |
| /compact | Compress conversation to save context |
| /voice [mode] | Configure voice replies |
| /reasoning [effort] | Set reasoning level |
| /sethome | Set home channel for cron/notifications |
| /restart | Restart the gateway (picks up config changes) |
| /status | Show session info |
| /retry | Retry last message |
| /undo | Remove last exchange |
| /personality [name] | Set agent personality |
| /skill [name] | Load a skill |

## Web Dashboard

A browser-based UI for managing Hermes — config editing, session browsing, analytics, cron, skills, and logs. All data stays local.

### Launch

```bash
hermes dashboard              # Opens at http://127.0.0.1:9119
hermes dashboard --no-open    # Don't auto-open browser
hermes dashboard --port 8080  # Custom port
```

**Note:** The command is `hermes dashboard`, NOT `hermes web` (some docs are outdated).

### Prerequisites

Web dependencies (fastapi, uvicorn) are usually included. If the dashboard fails to start:

```bash
cd ~/.hermes/hermes-agent && source venv/bin/activate
pip install hermes-agent[web]
```

### Frontend Build

The frontend is built from `~/.hermes/hermes-agent/web/`. If the dashboard serves a blank page or 404s on assets, rebuild:

```bash
cd ~/.hermes/hermes-agent/web
npm install
npm run build
```

Output goes to `hermes_cli/web_dist/` (not `web/dist/`).

### Dashboard Pages

| Page | What it does |
|------|-------------|
| Status | Live overview — agent version, gateway PID, connected platforms, active sessions |
| Config | Form-based config.yaml editor (150+ fields, organized by tab) |
| Keys | API key management (.env) with redacted previews |
| Sessions | Full-text search across session history, message viewer |
| Logs | Agent/errors/gateway logs with level filtering + live tailing |
| Analytics | Token usage, cache hit %, cost breakdowns (7/30/90 day) |
| Cron | Create/manage/pause/trigger scheduled jobs |
| Skills | Browse and toggle skills by category |

### Security

- Binds to `127.0.0.1` by default (local only)
- **No built-in auth** — never bind to `0.0.0.0` on untrusted networks
- CORS restricted to localhost origins

### REST API

The dashboard exposes a REST API for automation:
- `GET /api/status`, `GET /api/sessions`, `GET /api/config`
- `PUT /api/config`, `PUT /api/env` for updates
- `GET /api/analytics/usage?days=30`
- `POST /api/cron/jobs`, `GET /api/skills`, `PUT /api/skills/toggle`

### After .env Changes

Use `/reload` in an active CLI session to pick up new API keys without restarting.

## Auxiliary Models (Vision, Compression, Web Extract)

Hermes uses auxiliary models for tasks like image analysis, context compression, and web content extraction. These are configured separately from the main model.

### Config keys

```yaml
auxiliary:
  vision:
    provider: nanogpt        # Provider name
    model: alibaba/qwen3.6-27b
    base_url: https://nano-gpt.com/api/v1
    api_key: sk-...          # Must be set explicitly
    timeout: 120
  web_extract:
    provider: auto           # auto = use whatever's available
  compression:
    provider: auto
```

### Pitfall: vision model must actually support image input at the endpoint

When `auxiliary.vision.provider` is explicitly set (not `"auto"`), Hermes sends images **directly to that provider's API** — it does NOT fall through the auto-detection chain. The specified model must actually support the `image_url` content type at that provider's endpoint.

**Error symptom:** `No endpoints found that support image input` (HTTP 404 from the provider).

**Common mistake:** Setting `auxiliary.vision.provider` to the same provider as your main model, when the main model is text-only (e.g. reasoning models). Example: `mimo-v2.5` is a text-only reasoning model; the Xiaomi vision model is `mimo-v2-omni`.

**Diagnosis path:**
1. Check `auxiliary.vision` in config.yaml — confirm provider, model, and base_url
2. If the provider matches your main provider, check whether the model supports vision
3. Search the Hermes source for `_PROVIDER_VISION_MODELS` in `agent/auxiliary_client.py` — this dict maps providers to their known vision models
4. Search for `_PROVIDERS_WITHOUT_VISION` — providers whose endpoints don't accept images at all

**Fix options:**
```bash
# Option A: Switch to the correct vision model for that provider
hermes config set auxiliary.vision.model mimo-v2-omni  # (example for Xiaomi)

# Option B: Clear the explicit override, let auto-detection fall through to OpenRouter/aggregator
hermes config set auxiliary.vision.provider ""
hermes config set auxiliary.vision.model ""
hermes config set auxiliary.vision.base_url ""
```

**How auto-detection works (when provider is "auto" or empty):**
1. Main provider's vision model (via `_PROVIDER_VISION_MODELS` lookup)
2. OpenRouter (if OPENROUTER_API_KEY set)
3. Nous Portal (if authenticated)
4. Native Anthropic (if ANTHROPIC_API_KEY set)
5. Custom endpoint fallback

Setting an explicit provider skips this entire chain.

### Pitfall: auxiliary sections don't inherit from custom_providers

Setting `auxiliary.vision.provider` and `model` does NOT automatically pull `base_url` and `api_key` from a matching entry in `custom_providers`. You must set all four values explicitly:

```bash
hermes config set auxiliary.vision.provider nanogpt
hermes config set auxiliary.vision.model alibaba/qwen3.6-27b
hermes config set auxiliary.vision.base_url https://nano-gpt.com/api/v1
hermes config set auxiliary.vision.api_key <key>
```

When switching an auxiliary model to a different provider, always verify the `base_url` and `api_key` are correct — they may still be stale from the previous provider. Check with:

```bash
grep -A10 "auxiliary:" ~/.hermes/config.yaml
```

### Copying API keys from custom_providers

If the key is already in `custom_providers` and you don't want to duplicate it, you can extract and set it:

```bash
# Find the key from custom_providers
grep -A2 "name: NanoGPT" ~/.hermes/config.yaml | grep api_key

# Then use the raw key (not redacted) in:
hermes config set auxiliary.vision.api_key <raw_key>
```

If `hermes config set` won't accept the key format, edit directly: `hermes config edit`.


## Extended Reference

Load `references/extended-reference.md` when the task requires any of these advanced or less-common topics:

- Plugin Teardown
- Troubleshooting
- API Server Troubleshooting
- Discord Bot Not Responding (but gateway is running)

Keep the common operational path in this file; use the reference for the detailed continuation.
