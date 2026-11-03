---
name: github-workflow
description: "Use for any GitHub work: auth, PRs, issues, reviews, repos, gh CLI."
version: 1.2.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [GitHub, Pull-Requests, Code-Review, Issues, Repository-Management, CI/CD, gh-cli, Git, Automation]
    related_skills: [github-issue-to-pr, codebase-inspection, open-source-project-evaluation]
---

# GitHub Workflow (Agent)

The one GitHub skill on this machine. It absorbed the standalone `gh-cli` reference skill and replaces the bundled `software-development/github` skill (disabled in `config.yaml` `skills.disabled` on 2026-09-27; this copy is a diverged superset of it). The `gh` CLI is preferred; `git` + `curl` fallbacks are provided for any host where `gh` isn't installed (immutable distros, locked-down machines, no-sudo servers).

Two layers:
- **Agent-pattern layer** (this file + the sub-domain references): how the agent actually does GitHub work — auth detection, workflow recipes, review checklists, fallback patterns.
- **CLI reference layer** ([references/gh-cli.md](references/gh-cli.md) + `gh-cli-extended-reference.md` + `gh-cli-contents-api.md`): every `gh` subcommand, flag, and example.

On this machine: `gh` is authed via the keyring (account jcrabapple). Use bare `gh`; `/tmp/gh-token` no longer exists and `GITHUB_TOKEN=$(cat /tmp/gh-token)` silently yields empty results.

## Core discipline (applies to every workflow)

- Preflight once per session: `gh auth status`. If it fails, go to `references/auth.md` before anything else.
- Prefer `gh` over raw REST; drop to `gh api` only for endpoints the porcelain lacks (the cheatsheet lists them).
- Never report CI green without checking `gh pr checks` yourself; never claim merged without verifying `state,mergedAt`.
- Read full context before writing: `gh issue view --comments` / `gh pr view --comments`. Decisions live in threads, not titles.
- Sweep for duplicates before creating anything: `gh pr list --search` / `gh issue list --search`.
- Every claim about remote state (CI, merge, release, issue state) is backed by a fresh `gh` read, never memory.

## Sub-domains

| Sub-domain | Reference | Trigger |
|---|---|---|
| **Auth setup** | [references/auth.md](references/auth.md) | "set up GitHub", "authenticate with GitHub", "my token isn't working", "I need to push to GitHub" |
| **Pull request workflow** | [references/pr-workflow.md](references/pr-workflow.md) | "open a PR", "merge a PR", "fix the CI failure", "branch and commit" |
| **Issue → verified PR** | [references/issue-to-pr.md](references/issue-to-pr.md) (full loop: `github-issue-to-pr` skill) | "fix issue #N and open a PR", "carry this issue through" |
| **Shelve vs delete a working copy** | [references/shelve-pr-working-copy.md](references/shelve-pr-working-copy.md) | "clean up this repo", "delete this orphan", "looks like scratch — remove it" — before deleting anything that *might* be an active PR branch |
| **Code review** | [references/code-review.md](references/code-review.md) | "review this PR", "review my changes", "leave inline comments", "approve / request changes", "what do you think of this PR" (second-opinion review) |
| **Issues** | [references/issues.md](references/issues.md) | "create an issue", "triage the backlog", "label and assign issues", "bulk-close stale", "plan out X and open an issue on <repo>" (source-grounded design proposal §) |
| **Repo management** | [references/repo-management.md](references/repo-management.md) | "create a repo", "fork and sync", "set up branch protection", "manage releases and secrets" |
| **Fork-and-extend** (fork a project, rebrand, add a feature on top) | [references/fork-sync-with-customizations.md](references/fork-sync-with-customizations.md) §"Fork-and-Extend" | "fork X and add feature Y", "build a new client based on Z", "fork and rebrand" |
| **Big-feature PR sequencing** | [references/big-feature-pr-sequence.md](references/big-feature-pr-sequence.md) | "open a tracking issue first", "split this into smaller PRs", "the change is too big for one PR" |
| **Upstream contribution sweep** (study a repo, file fixes, propose features, track it) | [references/upstream-contribution-sweep.md](references/upstream-contribution-sweep.md) | "study this repo and contribute", "find bugs to fix upstream", "file the issues you found", "what could we contribute to X", "keep an eye on it" |
| **Open-sourcing a private repo** | [references/open-sourcing-private-repo.md](references/open-sourcing-private-repo.md) | "make this repo public", "open source this project", "publish this to GitHub" — audit, scrub, docs, CI, publish |
| **Exact `gh` flags / subcommands** | [references/gh-cli.md](references/gh-cli.md) | "what flag does `gh pr edit` accept?", any gh syntax question |
| **Contents API (edit files without a clone)** | [references/gh-cli-contents-api.md](references/gh-cli-contents-api.md) | "update a file in the repo directly", `PUT /repos/{owner}/{repo}/contents/{path}` |

## Universal auth-detection snippet

All sub-domains use the same shell snippet to decide between `gh` and `git` + `curl`. The canonical version lives in [references/auth.md](references/auth.md) §"Helper: Detect Auth Method"; `scripts/gh-env.sh` is the sourceable form.

```bash
# Try gh first, fall back to git + curl
if command -v gh &>/dev/null && gh auth status &>/dev/null; then
  echo "AUTH_METHOD=gh"
elif [ -n "$GITHUB_TOKEN" ]; then
  echo "AUTH_METHOD=curl"
elif [ -f ~/.hermes/.env ] && grep -q "^GITHUB_TOKEN=" ~/.hermes/.env; then
  export GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" ~/.hermes/.env | head -1 | cut -d= -f2 | tr -d '\n\r')
  echo "AUTH_METHOD=curl"
elif grep -q "github.com" ~/.git-credentials 2>/dev/null; then
  export GITHUB_TOKEN=$(grep "github.com" ~/.git-credentials | head -1 | sed 's|https://[^:]*:\([^@]*\)@.*|\1|')
  echo "AUTH_METHOD=curl"
else
  echo "AUTH_METHOD=none"
fi

# Resolve owner/repo from the git remote (used by every curl example)
REMOTE_URL=$(git remote get-url origin)
OWNER_REPO=$(echo "$REMOTE_URL" | sed -E 's|.*github\.com[:/]||; s|\.git$||')
OWNER=$(echo "$OWNER_REPO" | cut -d/ -f1)
REPO=$(echo "$OWNER_REPO" | cut -d/ -f2)
```

## Cross-cutting pitfalls

- **No `gh` on immutable distros (Aurora, Silverblue, Kinoite)** — install `gh` inside a Fedora toolbox, share host keyring. See [references/auth.md](references/auth.md) §"Toolbox + Keyring Pitfall" and [references/repo-management.md](references/repo-management.md) §"Pitfall: gh not found on immutable distros".
- **Toolbox `git push` can't read keyring** — embed token in remote URL only for the duration of the push, then clean up. See [references/auth.md](references/auth.md) §"Toolbox + Keyring Pitfall".
- **Auth detection snippet assumes inside a git repo** — for `repo-management` outside a repo, use `gh repo view owner/repo` or pass `--repo owner/repo` explicitly.
- **Any `gh` command can take `--repo owner/repo`** to operate on a different repository than the one implied by `origin`.
- **Rebase only when you can name what the rebase buys** (unmergeable conflict, explicit maintainer request). "Stale with master" is not a reason when the remote already merged master in.
- **Big features (>500-700 LOC) want a tracking issue + PR sequence, not one mega-PR.** Open a [design-proposal issue](templates/feature-proposal-issue.md) first; a multi-PR series lands where a single 3K-LOC PR stalls. See [references/big-feature-pr-sequence.md](references/big-feature-pr-sequence.md).
- **Preserve the file's line endings when patching a PR clone.** `Path.read_text()`/`write_text()` (and many editors) normalize CRLF to LF, which turns a three-line edit into a whole-file diff a maintainer will reject. Detect `\r\n` first, replace on the raw text, write with `newline=""`/`write_bytes`, and re-check `git diff --stat` before committing; revert `package-lock.json` churn from a local `npm install` the same way.
- **Read `.gitignore` + any pre-commit/secret-scan scripts before staging planning docs.** The right home for meta-discussion is the issue body, not a file in the repo.
- **Verify each PR branch independently before opening the PRs.** A feature branch that passes the full gate does NOT imply its split PR branches pass: each branch is a different combination of commits (a PR branch may lack a helper its tests call, or carry a dependency drop). Cut each PR branch on upstream master — never off the feature branch, which carries every other PR's commits — then in a separate checkout (worktree or second clone) run the touched modules' tests plus a compile of every platform target the feature ships on (a shared-module change can break web/desktop builds the feature gate never ran). Automate the per-branch loop as a background script that logs per branch and writes a summary line per branch (`<branch> gradle-exit=<n>`) before reporting.
- **Watch the CI run for THIS commit, not "the latest run."** `gh run list --limit 1` can return the previous push's run while the new one is still queued, and `gh run watch` then reports "already completed with success" against the wrong SHA — a false green. Resolve the id by commit: `gh run watch $(gh run list --commit $(git rev-parse HEAD) --json databaseId --jq '.[0].databaseId') --exit-status`.
- **Run `gh release create`/`upload` from inside the repo working tree** (or pass `-R owner/repo`). Outside a git repo gh cannot resolve the repository — it dies with "failed to run git: fatal: not a git repository" — which silently leaves the release without its package assets while the notes and tag look fine.
- **Sanitize `/` out of any filename derived from a branch name.** A per-branch log path like `push/1-data-layer.log` makes the shell's `>` redirect fail on the missing directory, Gradle never runs, and the summary reports a phantom `gradle-exit=1` indistinguishable from a real build error. Use `${branch//\//_}`, and have the per-branch step assert its log file exists before appending a result line.

## Templates and scripts

| File | Purpose |
|---|---|
| [templates/bug-report.md](templates/bug-report.md) | Standard issue body for bug reports |
| [templates/feature-request.md](templates/feature-request.md) | Standard issue body for simple feature requests |
| [templates/feature-proposal-issue.md](templates/feature-proposal-issue.md) | Design tracking issue for multi-PR feature work |
| [templates/pr-body-bugfix.md](templates/pr-body-bugfix.md) | PR body template for bug-fix PRs |
| [templates/pr-body-feature.md](templates/pr-body-feature.md) | PR body template for feature PRs |
| [scripts/gh-env.sh](scripts/gh-env.sh) | One-shot auth-detection + owner/repo export script (source it, use `$GH_OWNER` and `$GH_REPO`) |
| [scripts/git-credential-token.py](scripts/git-credential-token.py) | Git credential helper that serves a token (auth fallback) |
| [references/review-output-template.md](references/review-output-template.md) | Standard markdown template for review summaries |
| [references/ci-troubleshooting.md](references/ci-troubleshooting.md) | Diagnose GitHub Actions failures |
| [references/conventional-commits.md](references/conventional-commits.md) | Commit message conventions reference |
| [references/github-api-cheatsheet.md](references/github-api-cheatsheet.md) | REST API quick reference |

## References (full sub-domain details)

- [references/auth.md](references/auth.md) — `gh` / HTTPS token / SSH key auth; toolbox-on-immutable-distros workarounds; auth-detection helper
- [references/pr-workflow.md](references/pr-workflow.md) — branch creation, commit, push, PR open, CI monitoring, auto-fix loop, merge
- [references/upstream-contribution-sweep.md](references/upstream-contribution-sweep.md) — "study this repo and contribute" sweep: baseline, per-fix branches/PRs, first-contribution CI gate, contract-surface diff for feature ideas
- [references/issue-to-pr.md](references/issue-to-pr.md) — issue → verified PR delivery loop (from the bundled github skill)
- [references/code-review.md](references/code-review.md) — local pre-push review, PR review (inline comments, formal approve/request-changes), review checklist
- [references/issues.md](references/issues.md) — create, view, edit, label, assign, comment, close/reopen, triage, bulk operations
- [references/repo-management.md](references/repo-management.md) — clone, create, fork, sync, view, edit settings, branch protection, secrets, releases, Actions, gists
- [references/fork-sync-with-customizations.md](references/fork-sync-with-customizations.md) — syncing a fork with local customizations, plus the fork-and-extend pattern
- [references/big-feature-pr-sequence.md](references/big-feature-pr-sequence.md) — tracking issue + PR sequence + per-PR sizing + tripwire pitfalls
- [references/gh-cli.md](references/gh-cli.md) — exhaustive `gh` CLI reference (absorbed `gh-cli` skill); overflow in `gh-cli-extended-reference.md`

## Related skills

- `github-issue-to-pr` — carry an issue to a verified PR with honest CI state
- `codebase-inspection` — analyzing a repo's structure and code
- `open-source-project-evaluation` — evaluating OSS projects for adoption
- `hermes-agent` — main Hermes reference
