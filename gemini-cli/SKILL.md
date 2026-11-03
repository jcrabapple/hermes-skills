---
name: gemini-cli
description: Delegate coding tasks to Gemini CLI (Google's open-source AI agent). Use for building features, refactoring, code review, and task automation. **⚠️ Free tier OAuth was sunsetted July 2026 — requires GEMINI_API_KEY or paid subscription now.**
version: 1.0.0
author: Hermes Agent
license: Apache-2.0
metadata:
  hermes:
    tags: [Coding-Agent, Gemini, Google, Code-Review, Refactoring, PTY, Automation]
    related_skills: [claude-code, codex, opencode]
---

# Gemini CLI — Hermes Orchestration Guide

Delegate coding tasks to [Gemini CLI](https://geminicli.com) (Google's open-source AI agent) via the Hermes terminal. **As of July 2026, the free-tier OAuth (personal Google account) is sunsetted — and as of June 18, 2026, consumer subscriptions (Google AI Pro/Ultra) no longer work either.** Google migrated consumer subscription access to the Antigravity family: **use the `antigravity-cli-pitfalls` skill (`agy`) instead for subscription-quota delegation.** Gemini CLI now only works with a `GEMINI_API_KEY` (paid API billing) or a Gemini Code Assist Standard/Enterprise (workspace) license.

## Prerequisites

- **Install:** `npm install -g @google/gemini-cli`
- **Auth (REQUIRED):** Set `GEMINI_API_KEY` env var for API billing, or use a Google account with Gemini Code Assist Pro. **Personal Google account OAuth no longer works for the free tier** — attempts will fail with `IneligibleTierError: This client is no longer supported for Gemini Code Assist for individuals`.
- **Version check:** `gemini --version`
- **Update:** `npm update -g @google/gemini-cli`

## Two Orchestration Modes

### Mode 1: Headless / Print Mode (`-p`) — Non-Interactive (PREFERRED for most tasks)

Headless mode runs a one-shot task and exits. No PTY needed. Cleanest integration.

```python
terminal(command="gemini -p 'Add error handling to all API calls in src/'", workdir="/path/to/project", timeout=120)
```

**When to use headless mode:**
- One-shot coding tasks (fix a bug, add a feature, refactor)
- CI/CD automation and scripting
- Structured data extraction with `--output-format json`
- Piped input processing (`cat file | gemini -p "analyze this"`)
- Any task where you don't need multi-turn conversation

**Headless mode auto-approves file operations** in default mode. No interactive dialogs.

### Mode 2: Interactive PTY via tmux — Multi-Turn Sessions

Interactive mode gives you a full conversational REPL. **Requires tmux orchestration.**

```python
# Start a tmux session
terminal(command="tmux new-session -d -s gemini-work -x 140 -y 40")

# Launch Gemini CLI inside it
terminal(command="tmux send-keys -t gemini-work 'cd /path/to/project && gemini' Enter")

# Wait for startup, then send your task
terminal(command="sleep 5 && tmux send-keys -t gemini-work 'Refactor the auth module to use JWT tokens' Enter")

# Monitor progress
terminal(command="sleep 15 && tmux capture-pane -t gemini-work -p -S -50")

# Send follow-up tasks
terminal(command="tmux send-keys -t gemini-work 'Now add unit tests for the new JWT code' Enter")

# Exit when done
terminal(command="tmux send-keys -t gemini-work '/quit' Enter")
```

**When to use interactive mode:**
- Multi-turn iterative work (refactor → review → fix → test cycle)
- Tasks requiring human-in-the-loop decisions
- Exploratory coding sessions

## Headless Mode Deep Dive

### Structured JSON Output

```python
terminal(command="gemini -p 'Analyze auth.py for security issues' --output-format json", workdir="/project", timeout=120)
```

Returns a JSON object with:
```json
{
  "response": "The analysis text...",
  "stats": {
    "models": {
      "gemini-2.5-pro": {
        "api": { "totalRequests": 2, "totalErrors": 0, "totalLatencyMs": 5053 },
        "tokens": { "prompt": 24939, "candidates": 20, "total": 25113, "cached": 21263 }
      }
    },
    "tools": {
      "totalCalls": 1,
      "totalSuccess": 1,
      "byName": {
        "google_web_search": { "count": 1, "success": 1, "durationMs": 1881 }
      }
    },
    "files": {
      "totalLinesAdded": 12,
      "totalLinesRemoved": 3
    }
  }
}
```

Parse the response with jq:
```python
terminal(command="gemini -p 'List all functions' --output-format json | jq -r '.response'", workdir="/project", timeout=60)
```

### Piped Input

```python
# Pipe a file for analysis
terminal(command="cat src/auth.py | gemini -p 'Review this code for bugs'", timeout=60)

# Pipe multiple files
terminal(command="cat src/*.py | gemini -p 'Find all TODO comments'", timeout=60)

# Pipe command output
terminal(command="git diff HEAD~3 | gemini -p 'Summarize these changes'", timeout=60)

# Pipe and combine with -p flag (stdin is appended)
terminal(command="cat schema.sql | gemini -p 'Generate a migration script for this schema change'", timeout=60)
```

### File & Directory Context

```python
# Include all files in the current directory
terminal(command="gemini -p 'Analyze the project structure and suggest improvements' --all-files", workdir="/project", timeout=120)

# Include specific directories
terminal(command="gemini -p 'Refactor the API layer' --include-directories src/api,src/models", workdir="/project", timeout=120)
```

## CLI Flags Reference

### Essential Flags

| Flag | Alias | Effect |
|------|-------|--------|
| `--prompt` | `-p` | Non-interactive headless mode |
| `--model` | `-m` | Model selection (see below) |
| `--output-format` | `-o` | Output format: `text` (default), `json` |
| `--debug` | `-d` | Enable debug/verbose logging |
| `--all-files` | `-a` | Include all files in workspace context |
| `--include-directories` | — | Comma-separated additional dirs |

### Model Selection

| Alias | Model | Best For |
|-------|-------|----------|
| `auto` | Gemini 2.5 Pro (or 3 preview) | Default — complex reasoning |
| `pro` | Gemini 2.5 Pro | Complex multi-step coding |
| `flash` | Gemini 2.5 Flash | Fast, balanced tasks |
| `flash-lite` | Gemini 2.5 Flash Lite | Simple queries, speed priority |

```python
# Use flash for speed
terminal(command="gemini -p 'Quick bug check' -m flash", timeout=30)

# Use pro for complex reasoning (default)
terminal(command="gemini -p 'Architect a microservices migration' -m pro", timeout=180)
```

### Approval & Safety

| Flag | Effect |
|------|--------|
| `--approval-mode default` | Prompts for confirmation on file changes (interactive only) |
| `--approval-mode auto_edit` | Auto-approves file edits, prompts for shell commands |
| `--approval-mode yolo` | Auto-approves everything (fastest, most dangerous) |
| `--approval-mode plan` | Read-only planning mode, no execution |
| `--sandbox` | Run in sandboxed container environment |

**For headless mode, use `--approval-mode yolo` when you want Gemini to execute freely:**
```python
terminal(command="gemini -p 'Fix all linting errors in src/' --approval-mode yolo", workdir="/project", timeout=120)
```

### Session Continuation

```python
# Resume most recent session
terminal(command="gemini -p 'Continue the refactoring' --resume latest", workdir="/project", timeout=120)

# List available sessions
terminal(command="gemini --list-sessions", workdir="/project", timeout=30)
```

### Session Management (Interactive)

| Command | Effect |
|---------|--------|
| `gemini -r "latest"` | Continue most recent session |
| `gemini -r "latest" "query"` | Continue session with new prompt |
| `gemini -r "<session-id>" "query"` | Resume specific session |

## GEMINI.md — Project Context File

Gemini CLI auto-loads `GEMINI.md` from the project root for persistent context. Create one to give Gemini project knowledge:

```markdown
# Project: My API

## Architecture
- FastAPI backend with SQLAlchemy ORM
- PostgreSQL database, Redis cache
- pytest for testing with 90% coverage target

## Key Commands
- `make test` — run full test suite
- `make lint` — ruff + mypy
- `make dev` — start dev server on :8000

## Code Standards
- Type hints on all public functions
- Docstrings in Google style
- No wildcard imports
```

**Hierarchy (higher priority first):**
1. `.gemini/GEMINI.md` — project-level, git-tracked
2. `~/.gemini/GEMINI.md` — user-level, global

## MCP Integration

Add external tool servers:

```python
# Add a stdio MCP server
terminal(command="gemini mcp add github npx @modelcontextprotocol/server-github", timeout=30)

# Add an HTTP MCP server
terminal(command="gemini mcp add myserver http://localhost:3000 --transport http", timeout=30)

# List configured servers
terminal(command="gemini mcp list", timeout=10)

# Remove a server
terminal(command="gemini mcp remove github", timeout=10)
```

## Extensions

```python
terminal(command="gemini extensions install https://github.com/user/ext.git", timeout=60)
terminal(command="gemini extensions list", timeout=10)
terminal(command="gemini extensions update my-ext", timeout=30)
```

## Parallel Gemini Instances

Run multiple independent Gemini tasks simultaneously:

```python
# Task 1: Fix backend
terminal(command="tmux new-session -d -s task1 -x 140 -y 40 && tmux send-keys -t task1 'cd ~/project && gemini -p \"Fix the auth bug in src/auth.py\" --approval-mode auto_edit' Enter", background=False)

# Task 2: Write tests
terminal(command="tmux new-session -d -s task2 -x 140 -y 40 && tmux send-keys -t task2 'cd ~/project && gemini -p \"Write integration tests for the API endpoints\" --approval-mode yolo' Enter", background=False)

# Monitor all
terminal(command="sleep 30 && for s in task1 task2; do echo '=== '$s' ==='; tmux capture-pane -t $s -p -S -5 2>/dev/null; done", timeout=60)
```

## Practical Examples

### Code Review
```python
terminal(command="cat src/auth.py | gemini -p 'Review this authentication code for security issues'", workdir="/project", timeout=60)
```

### Generate Commit Messages
```python
terminal(command="git diff --cached | gemini -p 'Write a concise commit message'", workdir="/project", timeout=30)
```

### Batch Code Analysis
```python
terminal(command="for file in src/*.py; do echo \"=== $file ===\"; cat \"$file\" | gemini -p 'Find potential bugs' --output-format json | jq -r '.response'; done", workdir="/project", timeout=300)
```

### Log Analysis
```python
terminal(command="grep 'ERROR' /var/log/app.log | tail -20 | gemini -p 'Analyze these errors and suggest fixes'", timeout=60)
```

### Release Notes
```python
terminal(command="git log --oneline v1.0.0..HEAD | gemini -p 'Generate release notes'", workdir="/project", timeout=60)
```

## Rules for Hermes Agents

1. **Prefer headless mode (`-p`) for single tasks** — cleaner, no tmux needed, structured output
2. **Use tmux for multi-turn interactive work** — the only reliable way to orchestrate the TUI
3. **Always set `workdir`** — keep Gemini focused on the right project directory
4. **Use `--output-format json`** when you need to parse results programmatically
5. **Use `--approval-mode yolo`** for automated tasks where Gemini needs to execute commands
6. **Use `--approval-mode plan`** for read-only analysis/review tasks
7. **Use `-m flash`** for fast simple tasks; `-m pro` (default) for complex reasoning
8. **Pipe content** instead of having Gemini read files when you just need analysis of known content
9. **Monitor tmux sessions** — use `tmux capture-pane -t <session> -p -S -50` to check progress
10. **Clean up tmux sessions** — kill them when done: `tmux kill-session -t <name>`
11. **Report results to user** — after completion, summarize what Gemini did and what changed

## Gemini CLI vs Claude Code / Codex

| Feature | Gemini CLI | Claude Code | Codex |
|---------|-----------|-------------|-------|
| Free tier | ❌ Sunsetted July 2026 | ❌ | ❌ |
| Context window | 1M tokens | 200K tokens | 128K tokens |
| Piped input | ✅ native | ✅ native | ❌ |
| JSON output | ✅ `--output-format json` | ✅ `--output-format json` | ❌ |
| Sandbox mode | ✅ `--sandbox` | ❌ | ✅ |
| Plan mode | ✅ `--approval-mode plan` | ✅ `/plan` | ❌ |
| MCP support | ✅ native | ✅ native | ❌ |
| Git required | ❌ | ❌ | ✅ |
| Subscriptions | API key or Pro | Anthropic Pro | OpenAI |

## Pitfalls & Gotchas

1. **`--prompt` flag is required for non-interactive** — positional arguments default to interactive mode in TTY
2. **Piped input without `-p` still works** — stdin without TTY auto-enters headless mode
3. **`--yolo` is deprecated** — use `--approval-mode yolo` instead
4. **`gemini -i "query"`** executes and continues interactively — useful for follow-ups
5. **Free tier rate limits** — 60 requests/min, 1000/day with personal Google account. Pro subscription increases these
6. **GEMINI.md auto-loaded** — if you don't want project context, use `--approval-mode plan` or work outside the project dir
7. **JSON output includes stats** — useful for tracking token usage; filter with `jq '.response'`
8. **Session resume needs same directory** — `--resume latest` finds the most recent session for the current working directory
9. **Free tier sunsetted (July 2026)** — Google OAuth with a personal Google account returns `IneligibleTierError: This client is no longer supported for Gemini Code Assist for individuals`. You must use `GEMINI_API_KEY` or a Pro subscription. If you see this error, do not retry with OAuth — switch to API key auth.
