---
name: code-review-routing
description: Use when reviewing code. Route to reviewer, not OpenRouter.
version: 1.0.0
---

# Code Review Routing

Jason's standing routing (updated 2026-10-29). Apply before firing any review:

| Task | Profile and model | Route |
|------|-------------------|-------|
| All code review — backend, frontend, accessibility, UX implementation, logic, bugs, refactors, diffs | `reviewer`, Gemini 3.8 Flash | Solstice through the profile's existing pin |

The default/main Kimi K3.1 Pro session orchestrates and assigns review cards to `reviewer` for nontrivial work. Small, localized, low-risk edits may be implemented and checked directly by the default model without delegated review; uncertain blast radius or validation means the work is nontrivial. Do not use per-card model/provider overrides. Reviewers receive original acceptance criteria, raw diff/files, and exact validation commands, not the implementer's self-report; they report findings only and do not edit. Implementation fixes return to `coder` (`kimi-for-coding` via Kimi Code), followed by `reviewer` re-review. The orchestrator independently verifies the final diff, tests/build, and git state.

Do not route coding reviews through OpenRouter by default, including frontend/design reviews. If the reviewer profile or Solstice is unavailable, report the blocker and ask before using a fallback. The direct CLI routes below are retained only for an explicit user request or an approved fallback; they are no longer the standing default.

## Legacy Route A — Gemini 3.8 Flash via agy (explicit request or approved fallback only)

### Verify availability (cheap, do first)
```bash
agy --version                # expect v1.1.24+
agy models | grep -i 3.8     # confirm gemini-3.8-flash-high present
```

### Model tiers
| Model | Use |
|-------|-----|
| `gemini-3.8-flash-high` | full reasoning — default for code review |
| `gemini-3.8-flash-medium` | faster, lighter reviews |
| `gemini-3.8-flash-low` | quick sanity checks / smoke tests |

Model tier (`-high/-medium/-low`) is SEPARATE from `--effort` (`low|medium|high`
reasoning effort). Use `-high` tier + `--effort high` for the deepest review.

### Headless invocation — two hard gotchas

```
agy -p '<prompt>' --model gemini-3.8-flash-high --dangerously-skip-permissions
```

Run via the terminal tool with **`pty=true` + `background=true` + `notify=true`**.

1. **`--dangerously-skip-permissions` is MANDATORY.** Without it, internal tool
   calls (file reads, bash) are silently denied in non-interactive mode — the CLI
   exits 0 with empty/incomplete output.
2. **stdout is suppressed outside a PTY.** `script` is NOT installed on this box,
   so use `pty=true` on the terminal tool, not `script -qec`. (`pty=true` forces
   `background=true` on this Hermes version.) Do NOT add `> review.out` to the
   command: the redirect makes stdout a file instead of the pty and the review
   text is lost. Read it afterwards with `process_manage(action="log")`.

### Read-only review mode
`--mode plan` makes agy read-only (no edits). Add `--add-dir` to point it at a repo:

```
agy -p 'Review the current uncommitted changes for bugs and regressions' \
    --add-dir /path/to/project \
    --model gemini-3.8-flash-high --mode plan --effort high \
    --dangerously-skip-permissions
```

### Feeding code
- **Small diff/snippet:** embed the code inline in the `-p` prompt.
- **Repo-level review:** use `--add-dir` and let agy read files/git itself.
- **Avoid piping `git diff | agy ...`**: with `pty=true` the stdin is the pty, not
  the pipe. Embed the diff in the prompt, or point at the repo with `--add-dir`.

### Timeouts
High-effort reviews run several minutes. Always `background=true` + `notify=true`,
then `process(wait)`. `--print-timeout` defaults to 5m and is Go-duration
syntax ("900" errors "missing unit", exit 2 + usage dump) — raise it with a
unit, e.g. `--print-timeout 20m`.

### agy can EDIT despite `--mode plan` (2026-09-10, PR #29 gate)
With `-p` + `--add-dir` + `--mode plan`, agy still checked out a branch and
left uncommitted edits in the working tree (the repo the live systemd
service runs from). It did NOT do this when run from /tmp with no `--add-dir`
and no repo access. Protocol for repo reviews:
1. Run from /tmp (not the repo), pass code inline via `-p`, NO `--add-dir`.
2. After any repo-access run: `git status --short` + reflog before trusting
   the tree; stash/diff the stray edits as reference if useful.
3. Never let its output end at "findings addressed" — plan-mode review must
   end at findings; re-fire if it drifted into implementing.

### Triage Gemini against the running code (2026-10-11, Phosphor build)
Gemini 3.8's framework knowledge lags: it flagged SvelteKit 3's real `refreshAll` export as a
"non-existent API crash" (HIGH) and claimed Drizzle `sql` templates crash on array interpolation
(they expand). It also flagged a mention-parser "corruption" whose output was correct. Before
dispatching any fix, check each runtime-behaviour premise against the installed package or a live
request; across three gates ~3 of 27 findings were false, the rest real and worth fixing. For delta
reviews, give it your own neutral list of what the diff claims to fix, never its prior verdict.

## Legacy Route B — Kimi K3 via OpenRouter (explicit request or approved fallback only)

Fully documented in the `kimi-k3-openrouter` skill. Key facts:

- Model: `moonshotai/kimi-k3` (1M ctx).
- **OpenRouter key is NOT in the default shell env** — pull with
  `eval "$(infisical-env)"` first (env eval'd in a foreground call does NOT
  propagate to `background=true` processes; write the key to a chmod-600 temp
  file and reference via `$(cat ...)` in background commands).
- **Reasoning tokens eat max_tokens** — use `max_tokens: 60000` plus
  `"reasoning": {"max_tokens": 16000}` and check `finish_reason` for `"length"`.
- Slow (2-10 min/call); fire in background with `notify=true`.
- ~50%+ of findings are false positives — triage is mandatory (the skill has the
  proven triage checklist).

## When NOT to use these
- Quick factual questions → `web_search`.
- Instant in-conversation feedback → just answer directly.
- Anything needing the review in-conversation without blocking → `delegate_task`
  subagents (each subagent can call either route).
