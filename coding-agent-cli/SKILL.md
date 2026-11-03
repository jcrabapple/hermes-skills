---
name: coding-agent-cli
description: "Delegate coding tasks to external CLI-based coding agents — Claude Code (Anthropic), Codex (OpenAI), OpenCode, and Pi (pi.dev). Covers install, auth, two orchestration modes (one-shot print mode and interactive PTY via tmux), model/permission flags, cost control, parallel execution, and known pitfalls per CLI. Use when the user wants to delegate feature work, refactoring, PR review, or batch issue fixing to a headless coding agent."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Coding-Agent, Claude-Code, Codex, OpenCode, Pi, Anthropic, OpenAI, Delegation, PTY, TUI, CLI, Code-Review, Refactoring]
    related_skills: [hermes-agent, hermes-native-client, hermes-kanban-workflow]
---

# Coding Agent CLIs (External Delegation)

Single umbrella for delegating coding work to the four supported external CLI-based coding agents. Each has its own install, auth, CLI flags, quirks, and orchestration recipe — load the matching reference below.

| Agent | Vendor | Reference | When to pick |
|---|---|---|---|
| **Claude Code** | Anthropic | [references/claude-code.md](references/claude-code.md) | Default. Best test coverage, `--allowedTools` and `--json-schema` give structured output, `--from-pr` for PR review. Heavy memory + context caching. |
| **Codex CLI** | OpenAI | [references/codex.md](references/codex.md) | When you want OpenAI's coding model and the user already has Codex OAuth set up. `pty=true` is mandatory. |
| **OpenCode** | Open-source | [references/opencode.md](references/opencode.md) | Provider-agnostic; bring your own OpenRouter / Anthropic / Ollama key. OpenCode has `--from-pr`, parallel workdir, and a clean prompt-engineering surface. |
| **Pi** | pi.dev | [references/pi-dev.md](references/pi-dev.md) | Newest entry. TypeScript extension-based. Best when the user already uses Pi for terminal coding outside the agent. |

## Two orchestration modes (all four)

Every CLI exposes two ways to drive it from Hermes. Pick by use case.

### Mode 1 — One-shot / print mode (no PTY)

Bounded, non-interactive tasks. No dialog handling, no interactive REPL. Cleanest integration.

```python
# Claude Code
terminal(command="claude -p 'Add error handling to all API calls in src/' --allowedTools 'Read,Edit' --max-turns 10", workdir="/path/to/project", timeout=120)

# Codex
terminal(command="codex exec 'Add dark mode toggle to settings'", workdir="~/project", pty=True)

# OpenCode
terminal(command="opencode run 'Add retry logic to API calls and update tests'", workdir="~/project")

# Pi
terminal(command="pi -p 'Summarize this codebase'")
```

For Claude Code and Codex the print mode skips the workspace-trust and permission dialogs. OpenCode and Pi's `run`/`-p` modes are also dialog-free.

### Mode 2 — Interactive PTY via tmux (multi-turn)

For iterative work requiring multiple exchanges, slash commands, or live monitoring. Requires `pty=true` for any agent that uses a TUI. Use tmux so you can `capture-pane` for monitoring and `send-keys` for input.

```python
# Generic pattern (replace <agent> with claude / codex / opencode / pi)
terminal(command="tmux new-session -d -s <session> -x 140 -y 40")
terminal(command="tmux send-keys -t <session> 'cd /path/to/project && <agent>' Enter")
terminal(command="sleep 5 && tmux send-keys -t <session> 'Refactor the auth module to use JWT tokens' Enter")
# ...monitor with capture-pane, send follow-ups with send-keys
terminal(command="tmux send-keys -t <session> '/exit' Enter")
```

Always kill tmux sessions when done to avoid resource leaks.

## Universal patterns

### Parallel coding workers

Run N independent tasks in isolated workdirs or worktrees:

```python
# Each agent in its own tmux session
terminal(command="tmux new-session -d -s task1 -x 140 -y 40")
terminal(command="tmux send-keys -t task1 'cd /tmp/issue-101 && claude -p \"Fix issue #101\" --allowedTools \"Read,Edit\" --max-turns 10' Enter")
# ...repeat for task2, task3...
```

Use the kanban board to fan out: each card is one delegated task, the worker process is the kanban worker, the diff is the artifact. See [hermes-kanban-workflow](hermes-kanban-workflow) for the lifecycle.

### PR review pattern

All four can be driven from PR review tasks. Claude Code has `--from-pr N`, OpenCode has `opencode pr N`, Codex and Pi use a `git fetch` + checkout + diff flow.

### Cost & safety guardrails

- **Always set `--max-turns` and/or `--max-budget-usd`** in print mode to prevent runaway loops and unbounded spend
- **Use `--allowedTools`** to restrict capabilities (e.g. `Read,Edit` for reviews, `Read` for analysis-only)
- **Use `--bare` or `--strict-mcp-config`** in CI / scripted contexts to skip plugin and hook discovery
- **Set a timeout ≥ 120s** for the surrounding `terminal()` call — agent responses with multiple tool calls can take 60-120+ seconds

## Orchestrator + coder pattern (Opus plans, Sonnet codes via Claude Code)

Proven on a multi-hour Svelte/TS build. Use when Jason wants Opus as planner/orchestrator and Sonnet (or another Claude) as the coder.

1. **Auth on this machine:** `~/.hermes/.env` `ANTHROPIC_API_KEY` is empty; the working credential is `ANTHROPIC_TOKEN` (an `sk-ant-oat...` subscription OAuth token). Plain `claude -p` fails with "OAuth session expired". Pass it as `CLAUDE_CODE_OAUTH_TOKEN` and `unset ANTHROPIC_API_KEY`. Read it inside the runner script at runtime; never echo it or put it in a prompt.
2. **Model id:** `--model claude-sonnet-5-5` works even though Claude Code logs `[claude-code:unrecognized_model]` to stderr. Confirm via the stream-json `system` init line (`model` field) or `modelUsage` keys in the result, not the warning.
3. **Launch detached:** `systemd-run --user --unit=<name> --collect --setenv=HOME=$HOME /bin/bash runner.sh <task> <prompt-file>`. Tracked background terminal procs get SIGTERM'd at turn end; systemd units survive. Runner flags: `-p "$(cat prompt)" --model ... --effort high --permission-mode bypassPermissions --max-turns 400 --output-format stream-json --verbose > logs/<task>.jsonl 2> logs/<task>.err; echo $? > logs/<task>.exit`.
4. **Guardrails via repo `CLAUDE.md`** (writing it needs Jason's approval; the protected-file prompt can time out, so ask with clarify): never read/print secrets, never restart the production service or tunnel, test on a separate port, stop test sessions, no commits/branch changes, verification commands required in the final report.
5. **Spec file the coder reads** (`docs/PHASE1.md` style): concrete contracts, file layout, dependency allowlist, acceptance commands. Capture real payloads from the live system into a gitignored `dev/fixtures/` first; tell the coder those shapes are authoritative. This removed guesswork on wire types.
6. **Parallelize by disjoint directories** (e.g. gateway/ vs web/) and say so explicitly in each prompt ("another coder is changing X, don't touch it"). Sequential tasks that share files run one at a time.
7. **Monitor** with a small status script parsing the stream-json (tool_use names + last text + `result` subtype/cost/turns). Poll with `sleep N` in foreground terminal calls kept under the 420 s terminal timeout (use ~360 s).
8. **Review before commit, every task:** re-run check/test/build yourself, run the e2e suite on your own throwaway port (background terminal process, kill after), grep for secrets/home paths in new files, read the diff of security-sensitive code (static file serving, CSP, auth), verify claims the coder made about docs being wrong. The orchestrator commits, one commit per task, naming the coder model.
9. **Cost reference:** foundation task (~8.5k lines incl. tests, 97 turns) was about $5 and 25 minutes on Sonnet 5.5.
10. **Subscription spend cap:** the `ANTHROPIC_TOKEN` subscription can hit "You've hit your monthly spend limit ... session limit resets <time>". The run exits 1 after a few turns with `is_error: true` and the limit text as its last message; the stream-json `result` subtype still says `success`, so check `is_error` and the last text. Don't switch the coder to another provider (e.g. OpenRouter) on your own. Ask Jason whether to wait for the reset, raise the limit, or use another route. Check `git status` first, since an aborted run may leave partial edits.

## Per-CLI critical pitfalls

These show up often enough to call out at the umbrella level; full details in each reference.

- **Claude Code** — `--dangerously-skip-permissions` dialog defaults to "No, exit". Must send `Down` then `Enter`. `--max-budget-usd` minimum is ~$0.05. Print-mode prompts with multi-module generation often hang or silently fail — chunk the work and verify files were written.
- **Codex** — `pty=true` is mandatory. Sandbox can fail inside service contexts; use `--sandbox danger-full-access` from gateway. Must be inside a git repo (use `mktemp -d && git init` for scratch).
- **OpenCode** — `/exit` is NOT a valid command (opens agent selector instead). Use Ctrl+C (`\x03`) to exit the TUI. On Aurora, watch out for stale linuxbrew PATH cache.
- **Pi** — `--ignore-scripts` is required on `npm install -g`. Reasoning-effort support varies by model; check `--list-models` output. Context window caps with Ollama models (e.g. 16.4K out) — use the `context-mode` package for longer sessions.

## Cross-references between agents

Each reference includes a "Related skills" line and the original skill noted which peer agent to use when. The matrix:

| If you need… | Switch to | Why |
|---|---|---|
| Multi-model race for the same task | OpenCode with `--model provider/model` | Provider-agnostic; easy to swap |
| Cheapest simple task | Claude Code `--model haiku` or OpenCode with free-tier model | Cheapest reliable path |
| Long-running autonomous coding | Codex with `--yolo` or Pi with `--variant max` | Both have lower-friction autonomous modes |
| Strict code review from a single known-good model | Claude Code `--model sonnet` | Best review quality per token |

## When NOT to use these

- The user wants to *chat about* code or *understand* code — use `read_file`, `search_files`, or `delegate_task` to a subagent, not an external CLI
- The user wants small in-line edits in an existing session — use `patch` directly
- The user wants a quick yes/no on a code change — use the agent's own reasoning, not an external model
- The user is on a machine with no network access — these all require API access to their providers

## References (per-agent detail)

- [references/claude-code.md](references/claude-code.md) — full Claude Code CLI flags, slash commands, MCP, hooks, custom subagents
- [references/codex.md](references/codex.md) — Codex `exec` / `review` / sandbox modes, gateway caveats
- [references/opencode.md](references/opencode.md) — `run` / TUI, server, session continuation, provider setup
- [references/pi-dev.md](references/pi-dev.md) — Pi install, providers, packages, AGENTS.md, custom models
