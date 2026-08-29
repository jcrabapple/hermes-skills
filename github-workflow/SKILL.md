---
name: github-workflow
description: "Working with GitHub from the agent — auth setup, PR lifecycle, code review, issues, and repo management. Covers both `gh` CLI (preferred) and git + curl fallbacks for machines without `gh`. Use when the user asks the agent to interact with GitHub repositories, pull requests, issues, reviews, releases, or Actions."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [GitHub, Pull-Requests, Code-Review, Issues, Repository-Management, CI/CD, gh-cli, Git, Automation]
    related_skills: [gh-cli, codebase-inspection, open-source-project-evaluation]
---

# GitHub Workflow (Agent)

Single umbrella for the agent's GitHub operations. Five sub-domains, each covered in a dedicated reference below. The `gh` CLI is preferred; `git` + `curl` fallbacks are provided for any host where `gh` isn't installed (immutable distros, locked-down machines, no-sudo servers).

For the **exhaustive `gh` CLI reference** (every subcommand, flag, and example), see the separate `gh-cli` skill — it covers the CLI surface in full. This skill is the **agent-pattern layer**: how the agent actually does GitHub work — auth detection, workflow recipes, review checklists, fallback patterns.

## Sub-domains

| Sub-domain | Reference | Trigger |
|---|---|---|
| **Auth setup** | [references/auth.md](references/auth.md) | "set up GitHub", "authenticate with GitHub", "my token isn't working", "I need to push to GitHub" |
| **Pull request workflow** | [references/pr-workflow.md](references/pr-workflow.md) | "open a PR", "merge a PR", "fix the CI failure", "branch and commit" |
| **Shelve vs delete a working copy** | [references/shelve-pr-working-copy.md](references/shelve-pr-working-copy.md) | "clean up this repo", "delete this orphan", "looks like scratch — remove it" — before deleting anything that *might* be an active PR branch |
| **Code review** | [references/code-review.md](references/code-review.md) | "review this PR", "review my changes", "leave inline comments", "approve / request changes", "what do you think of this PR" (second-opinion review) |
| **Issues** | [references/issues.md](references/issues.md) | "create an issue", "triage the backlog", "label and assign issues", "bulk-close stale stale" |
| **Repo management** | [references/repo-management.md](references/repo-management.md) | "create a repo", "fork and sync", "set up branch protection", "manage releases and secrets" |
| **Fork-and-extend** (fork a project, rebrand, add a feature on top) | [references/fork-sync-with-customizations.md](references/fork-sync-with-customizations.md) §"Fork-and-Extend" | "fork X and add feature Y", "build a new client based on Z", "fork and rebrand" |
| **Big-feature PR sequencing** | [references/big-feature-pr-sequence.md](references/big-feature-pr-sequence.md) | "open a tracking issue first", "split this into smaller PRs", "the change is too big for one PR" |

## Universal auth-detection snippet

All five sub-domains use the same shell snippet at the top to determine whether the agent should use `gh` or fall back to `git` + `curl`. It's included in every reference so each section is self-contained, but the canonical version lives in [references/auth.md](references/auth.md) §"Helper: Detect Auth Method".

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

These show up in every sub-domain:

- **No `gh` on immutable distros (Aurora, Silverblue, Kinoite)** — install `gh` inside a Fedora toolbox, share host keyring. See [references/auth.md](references/auth.md) §"Toolbox + Keyring Pitfall" and [references/repo-management.md](references/repo-management.md) §"Pitfall: gh not found on immutable distros".
- **Toolbox `git push` can't read keyring** — embed token in remote URL only for the duration of the push, then clean up. See [references/auth.md](references/auth.md) §"Toolbox + Keyring Pitfall".
- **Auth detection snippet assumes inside a git repo** — for `repo-management` outside a repo, use `gh repo view owner/repo` or pass `--repo owner/repo` explicitly.
- **Each sub-domain's `gh` commands can use `--repo owner/repo`** to operate on a different repository than the one implied by `origin`.
- **Big features (>500-700 LOC) want a tracking issue + PR sequence, not one mega-PR.** Open a [design-proposal issue](../templates/feature-proposal-issue.md) first; the upstream's CI auto-merges small focused PRs fast, and a multi-PR series lands where a single 3K-LOC PR stalls. See [references/big-feature-pr-sequence.md](references/big-feature-pr-sequence.md).
- **Read `.gitignore` + any pre-commit/secret-scan scripts before staging planning docs.** Upstreams vary on what counts as private workspace material; the right home for meta-discussion is the issue body, not a file in the repo. Same reference as above.

## Templates and scripts

| File | Purpose |
|---|---|
| [templates/bug-report.md](templates/bug-report.md) | Standard issue body for bug reports |
| [templates/feature-request.md](templates/feature-request.md) | Standard issue body for simple feature requests |
| [templates/feature-proposal-issue.md](templates/feature-proposal-issue.md) | Design tracking issue for multi-PR feature work (PR-sequence table + storage + OAuth + out-of-scope + questions) |
| [templates/pr-body-bugfix.md](templates/pr-body-bugfix.md) | PR body template for bug-fix PRs |
| [templates/pr-body-feature.md](templates/pr-body-feature.md) | PR body template for feature PRs |
| [scripts/gh-env.sh](scripts/gh-env.sh) | One-shot auth-detection + owner/repo export script (source it, use `$GH_OWNER` and `$GH_REPO`) |
| [references/review-output-template.md](references/review-output-template.md) | Standard markdown template for review summaries |
| [references/ci-troubleshooting.md](references/ci-troubleshooting.md) | Diagnose GitHub Actions failures |
| [references/conventional-commits.md](references/conventional-commits.md) | Commit message conventions reference |
| [references/github-api-cheatsheet.md](references/github-api-cheatsheet.md) | REST API quick reference |
| [references/fork-sync-with-customizations.md](references/fork-sync-with-customizations.md) | Full workflow for syncing a fork with local customizations |
| [references/big-feature-pr-sequence.md](references/big-feature-pr-sequence.md) | Multi-PR sequencing pattern for big features (tracking issue + PR sequence table + per-PR sizing rules + tripwire pitfalls) |

## When to use `gh-cli` instead

This skill is the **agent-pattern layer** — it tells you *how* to do GitHub work from a session. The `gh-cli` skill is the **comprehensive CLI reference** — it tells you *what* every `gh` subcommand and flag does. They compose:

- Need to know "what flag does `gh pr edit` accept?" → `gh-cli`
- Need to know "how do I do a PR review end-to-end from the agent?" → this skill, [references/code-review.md](references/code-review.md)
- Need to know "how do I run a `gh workflow run` and then poll the run status?" → both: `gh-cli` for the flag reference, this skill for the workflow pattern

## References (full sub-domain details)

- [references/auth.md](references/auth.md) — `gh` / HTTPS token / SSH key auth; toolbox-on-immutable-distros workarounds; auth-detection helper
- [references/pr-workflow.md](references/pr-workflow.md) — branch creation, commit, push, PR open, CI monitoring, auto-fix loop, merge
- [references/code-review.md](references/code-review.md) — local pre-push review, PR review (inline comments, formal approve/request-changes), review checklist
- [references/issues.md](references/issues.md) — create, view, edit, label, assign, comment, close/reopen, triage, bulk operations
- [references/repo-management.md](references/repo-management.md) — clone, create, fork, sync, view, edit settings, branch protection, secrets, releases, Actions, gists
- [references/fork-sync-with-customizations.md](references/fork-sync-with-customizations.md) — full workflow for syncing a fork with local customizations, **plus** the fork-and-extend pattern (rebrand-first → verify build → add feature) for "fork X and add Y" requests
- [references/big-feature-pr-sequence.md](references/big-feature-pr-sequence.md) — when the change is too big for one PR: tracking issue + PR sequence + per-PR sizing + tripwire pitfalls

## Related skills

- `gh-cli` — exhaustive `gh` CLI reference (every subcommand and flag)
- `codebase-inspection` — analyzing a repo's structure and code
- `open-source-project-evaluation` — evaluating OSS projects for adoption
- `hermes-agent` — main Hermes reference
