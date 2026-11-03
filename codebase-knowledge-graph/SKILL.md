---
name: codebase-knowledge-graph
description: Build a searchable knowledge graph of a codebase.
version: 0.1.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [Knowledge Graph, Codebase Analysis, Onboarding, Architecture, Code Navigation]
---

# Codebase Knowledge Graph (Understand-Anything)

Runs the Understand-Anything pipeline to turn a project into `knowledge-graph.json`: file, function, class, and config nodes, plus the edges between them, layers, and a guided tour, viewable in a local dashboard. It does not edit project source; its only writes are the data directory (`.ua/`, or legacy `.understand-anything/`) and the dashboard process. The structural side uses tree-sitter (deterministic); the semantic side (summaries, layers, tours) uses LLM subagents, so runs are costly on large repos.

Source: Egonex-AI/Understand-Anything (MIT; originally by Lum1104), `understand-anything-plugin/skills/*/SKILL.md`, `install.sh`. The plugin's commands are written for Claude Code and its slash syntax. Hermes install and invocation details are not confirmed in the source; see Prerequisites.

## When to Use

- "Map this codebase", "where do I start in this repo", "explain the architecture"
- Onboarding to an unfamiliar project, or an onboarding guide for teammates
- "Which parts handle auth?" style questions across a whole project
- Impact of uncommitted or branch changes: "what does this diff affect"
- Analyzing a Karpathy-pattern LLM wiki (`index.md` with wikilinks)

## Prerequisites

- Node.js >= 22 and pnpm >= 10 for the full pipeline (the source says to install these if `pnpm` is missing). The viewer needs only Node.js >= 18.
- Git repo for the project (the pipeline reads `git rev-parse HEAD` and uses diffs for incremental runs).
- Install the plugin for the host. The source's one-line installer covers `hermes` among its platforms:

```bash
curl -fsSL https://raw.githubusercontent.com/Egonex-AI/Understand-Anything/main/install.sh | bash -s hermes
```

  Installer clones to `~/.understand-anything/repo` and symlinks skills. Update with `./install.sh --update`; remove with `./install.sh --uninstall hermes`.
- Before the first full run, confirm the model budget with the user. The source warns the initial run can use significant tokens on large projects and suggests a token plan or a local model (for example Ollama).
- Local model option: the source says to point the platform at a local provider such as Ollama and follow that provider's integration guide. Not configured by this skill.

## How to Run

The commands are the plugin's skill names. Invoke them through the `terminal` tool only where a script call is needed. Otherwise run them as skill requests through the agent. Verify the exact invocation prefix on this host before relying on it. The source says Codex uses `$understand` and other platforms may need a plain-language request: "Use the understand skill to analyze this project."

If the prefix is not recognized, ask in plain language using the skill name.

## Quick Reference

| Command | Purpose |
|---|---|
| `/understand [path] [flags]` | Build or incrementally update `knowledge-graph.json` |
| `/understand-dashboard [project-path]` | Launch the interactive dashboard |
| `/understand-chat <question>` | Answer a question from the graph (grep-first, 1-hop edges) |
| `/understand-diff` | Impact analysis of current changes; writes `diff-overlay.json` |
| `/understand-explain <file or function>` | Deep dive on one file or function |
| `/understand-onboard` | Generate an onboarding guide for new team members |
| `/understand-domain` | Extract business domains, flows, and process steps (6th agent) |
| `/understand-knowledge <wiki path>` | Graph a Karpathy-pattern LLM wiki |
| `npx https://github.com/Egonex-AI/Understand-Anything/releases/latest/download/understand-anything-viewer.tgz <project-dir>` | Read-only viewer, no LLM, no install |

`/understand` flags:

| Flag | Effect |
|---|---|
| `--full` | Force full rebuild, ignore existing graph |
| `--auto-update` / `--no-auto-update` | Writes `autoUpdate` to `$UA_DIR/config.json`; auto-update runs on commit via post-commit hook |
| `--review` | Full LLM graph-reviewer instead of inline deterministic validation |
| `--language <code>` | Output language: `en` (default), `zh`, `zh-TW`, `ja`, `ko`, `ru`. Source also lists `es`, `fr`, `de`, `pt`, `ar` in the normalization map |
| `--exclude "glob,glob"` | Extra exclusions; highest priority; gitignore syntax incl. `!` |
| `<directory>` | Scope to a subdirectory (monorepos) |

Data directory: `.ua/` by default. If `.understand-anything/` exists, it stays in use.

## Procedure

1. **Install** (once per host): run the installer in the Prerequisites block. Restart the host afterward.
2. **Confirm scope and budget.** If the project has more than 100 files, the pipeline asks to confirm or scope down. Offer `/understand <subdirectory>` for large repos. Get a yes before a full run on a large project.
3. **Run the build**: `/understand`. Expect a `.understandignore` pause:
   - First run generates `$UA_DIR/.understandignore` from `.gitignore` and built-in defaults. Review it, uncomment exclusions, then confirm.
   - Language: if the conversation language is not English on the first run, the pipeline asks once to confirm. Answer it, or pass `--language <code>` up front.
4. **Phases** you will see reported: `[Phase 1/7]` scan, `[Phase 1.5/7]` batch, `[Phase 2/7]` analyze (up to 5 concurrent file-analyzer subagents, 20-30 files per batch), `[Phase 3/7]` assemble review, `[Phase 4/7]` architecture layers, `[Phase 5/7]` tour, `[Phase 6/7]` review, `[Phase 7/7]` save.
5. **Check the output**: `$UA_DIR/knowledge-graph.json`, plus `$UA_DIR/meta.json` written only after the fingerprint baseline succeeds.
6. **Open the dashboard**: `/understand-dashboard`. It launches only if final validation passed. Include the full tokenized URL it prints (`?token=...`). Without the token the dashboard shows a gate.
7. **Ask questions**: `/understand-chat <question>`. Diff review: `/understand-diff`, then `/understand-anything:understand-dashboard` shows the overlay.
8. **Re-run** `/understand` later. It is incremental: only changed files are re-analyzed, and `scan-result.json` is kept to skip re-scanning. Use `--full` to rebuild from scratch.
9. **Share (optional)**: commit `.ua/` (the source says `git add .gitattributes .ua/`). Teammates open the graph with the viewer, no LLM needed.

## Pitfalls

- **Worktree redirect.** Inside a git worktree, output redirects to the main repo root, because worktree data is destroyed with the session (issue #133). Set `UNDERSTAND_NO_WORKTREE_REDIRECT=1` only for a per-worktree graph.
- **Stale graph warnings are normal.** `/understand-chat` and `/understand-diff` compare `gitCommitHash` against project-scoped diffs. A hash mismatch alone is not stale if the project diff is empty. Ignore changes in the data directory itself.
- **Graph lags uncommitted work.** Changes not yet analyzed may be missing. The chat and diff skills warn about this and recommend `/understand`.
- **Partial graphs are saved on purpose.** A failed subagent is retried once, then skipped. The final report lists every skipped phase. A partial graph beats none, but check the warnings before trusting a layer or tour.
- **Batch naming matters for merges.** Analyzer output files must be `batch-<n>.json` or `batch-<n>-part-<k>.json`. Other names are silently dropped by the merge script. Only relevant if you hand-edit intermediate files.
- **`--language` is sticky.** It is saved to `$UA_DIR/config.json` and reused on later runs until changed.
- **Dashboard port.** If 5173 is in use, the next free port is picked. Use the URL the terminal prints.
- **Dashboard fast path can fail silently.** If the prebuilt viewer has no release asset for the installed version or no network, the skill falls back to the Vite dev server (needs pnpm install and a core build).
- **Token cost.** Initial runs are the expensive ones. The source cites about 157k tokens and ~158s for an incremental Phase 1 re-scan, avoided by keeping `scan-result.json`.
- **Plugin root.** Phase 0 searches several install locations (`~/.understand-anything-plugin`, `~/.agents/skills/understand`, clone paths). If none match, the pipeline stops and asks for the plugin install.
- **Destructive-action gates.** Intermediate dirs are moved into `.trash-<epoch>` instead of deleted. Trash older than 7 days is purged at the start of a later run.

## Verification

Run this through the `terminal` tool from the project root after `/understand` finishes. It proves the graph exists and is well-formed (the source documents `nodes[]` and `edges[]` at the top level):

```bash
python3 -c "import json,sys; g=json.load(open(sys.argv[1])); print('nodes', len(g['nodes']), 'edges', len(g['edges']), 'layers', len(g.get('layers',[])), 'tour', len(g.get('tour',[])))" .ua/knowledge-graph.json
```

A nonzero node count with layers and a tour means the run completed. If the file is missing, check `.understand-anything/` in case the legacy directory is in use, then re-run `/understand` and read the Phase warnings.
