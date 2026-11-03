# MCP, sessions and agent wiring

## Session model

`craft-anything-cli mcp` serves MCP over stdin/stdout and keeps one session alive: open targets,
the private browser, evidence and unknowns persist across calls until the process exits. This is the
only way to do open-then-inspect work (a website, an Electron page, a debug session).

```bash
craft-anything-cli mcp                     # Essentials + enabled toolsets
craft-anything-cli mcp --all-tools         # every tool listed at once
craft-anything-cli mcp --deep --allow-run --project ~/work/x.cany --inbox ~/work/x/inbox
```

Verified: a default server advertises **29** tools: the Essentials set plus `rebuild_check`,
`list_toolsets` and `enable_toolset`. Grow it in-session:

```text
tools/call list_toolsets {}
tools/call enable_toolset {"name": "browser"}
```

Protocol `2025-06-18`; `initialize` → `notifications/initialized` → `tools/call`. Tool results come
back as `content[0].text` (JSON string) plus `structuredContent`. `doctor`'s `mcp:self-test` check
proves the server answers before you debug a client.

## CLI is not a session

Each `craft-anything-cli <tool>` run is its own process and its own session. Consequences:

- A page opened by `web-site-open` is gone by the next command; you get
  `no website is open` with a fix pointing at MCP or `rebuild`.
- Tools that need a target want the path passed to them (`native-strings-find <path> --pattern ...`),
  not inherited from a previous `core-target-open`.
- A `--project <folder>.cany` is the exception that survives: evidence, findings, unknowns and the
  journal live in that folder, so multi-command studies work as long as every command carries the
  same `--project`.

## Connecting agent apps

```bash
craft-anything-cli setup --client hermes --dry-run    # paths, backups, skill files; writes nothing
craft-anything-cli setup --client hermes --yes
craft-anything-cli setup --all-detected --yes
craft-anything-cli setup --client codex --yes --no-skill
craft-anything-cli uninstall                          # remove entries and the installed skill
```

`--client` is repeatable. Known ids seen in `doctor`: `claude_code`, `claude_desktop`, `codex`,
`cursor`, `gemini_cli`, `opencode`, `hermes`, `antigravity`, `omp`, `pi`. Setup backs each config
file up, registers the MCP server, and installs Craft Anything's own skill into every detected
skills folder (`~/.claude/skills`, `~/.agents/skills`, `~/.hermes/skills`, `~/.gemini/config/skills`).
On a Hermes profile that already has a hand-written skill for this tool, pass `--no-skill` so it does
not install a second copy.

## Approvals and the inbox

The MCP entry `setup` writes starts the server with no app attached, so there is no approval card.
A tool that needs consent returns `consent_required` and nothing runs. Two ways through: start the
build from the app, or add `--allow-run` to the entry's args (every code-running tool is then treated
as allowed, and only for an agent you trust).

With `--inbox <folder>`, `core_person_ask` and `core_action_approve` post question and approval
cards that the desktop app answers; `core_person_ask` gives up after 30 minutes and tells the agent
to use its best judgement.

## Claude Code as the builder

Craft Anything runs the person's own unmodified `claude`, headless:
`claude -p <task> --output-format stream-json --verbose`, `--resume <session>` to continue a project,
`--mcp-config` + `--strict-mcp-config` for its own tool server, `--permission-prompt-tool
mcp__craft-anything__core_action_approve`, `--disallowedTools AskUserQuestion` (questions go through
`core_person_ask` instead). Opus 5.5 at high effort unless configured. Preflight is `claude auth
status`; when signed out the run stops with "open a terminal and run `claude auth login`".

Deep mode pre-allows read-only tools (`Read`, `Glob`, `Grep`) and the MCP tools; Clean room pre-allows
only `TodoWrite`, so reads go through the approval tool, which refuses the original's folder and
site (the project folder excepted). Edits inside `app/` and a fixed build-command list (`npm install`,
`npm run build`, `cargo build`…) are allowed; dev servers are refused because they never exit.

If a build stops at `MCP tool mcp__craft-anything__core_action_approve … not found` with an MCP log
blaming an executable called `stdio`, the MCP command did not start. That is Claude Code's wording for any
command that fails to launch, not a config field. Check that `craft-anything-cli` runs.

## Codex

`codex exec` is non-interactive with approval policy `never`, so any tool not marked read-only is
refused before Craft Anything sees it (`requires approval, but approval policy is never`). Setup
writes `~/.codex/config.toml` (`$CODEX_HOME/config.toml` if set) with an approval override for
`rebuild_start` only; the file is backed up as `config.toml.craft-anything.backup`. Upstream has not
verified Codex on a real install, and it does not resume.

## AI backends

```bash
craft-anything-cli ai list
craft-anything-cli ai detect      # finds Claude Code, and OPENROUTER_API_KEY / ANTHROPIC_API_KEY
craft-anything-cli ai add ...
```

Agent CLIs are builders. API backends (Anthropic, OpenAI, OpenRouter, local OpenAI-compatible) answer
questions and analyse targets today; they build through Craft Anything's own loop with `transcript.json`
kept per project, but no live API build has been run upstream. `chat --backend <name>` picks one for a
single question.
