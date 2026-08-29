# Shelving an Active PR Working Copy

When a local git clone looks "orphaned" but might be an active PR branch with
uncommitted work, **do not delete it**. Verify, then either resume or shelve.
This is the pattern when:

- Cleaning up `~/projects/inspect/`, `~/scratch/`, or similar eval/scratch dirs
- The user says "delete this old repo" or "clean up"
- The directory name suggests it's old/throwaway
- You see `M` (modified) files in `git status`
- The branch name looks feature-specific (`feat/*`, `fix/*`, `wip/*`)

## Step 1: Verify It's Actually Orphaned (4 commands, ~5 seconds)

Run all four before deciding. Each one catches a different false-positive:

```bash
cd <suspected-orphan-repo>
git status --short                          # uncommitted edits?
git branch --show-current                    # on a feature branch?
git log -1 --oneline                         # recent commit?
git remote -v                                # fork or upstream?
```

**Decision matrix:**

| Signal | Means | Action |
|---|---|---|
| `git status` clean, `branch` = `main`/`master`, no forks | Truly orphan | Safe to delete |
| `git status` shows `M`, `branch` is feature name, fork exists | **Active PR working copy** | Stop. Ask user. |
| Clean tree but on `feat/*` with WIP commits ahead of upstream | PR-ready but unmerged | Stop. Ask user. |
| Status clean, `main`, but upstream has unmerged PRs | Either merged or abandoned | Check PR status on GitHub |

## Step 2: If Active — Shelve, Don't Delete

A shelve preserves four things: branch, uncommitted WIP, remotes, and a
resurrection note. The reverse operation is two commands.

```bash
# Save uncommitted edits as a named stash
git stash push -u -m "shelved-$(date +%Y-%m-%d): <summary of files>"

# Verify clean
git status --short   # should print nothing

# Move out of active projects tree (your scratch/eval dir)
mv <repo-path> ~/archive/<repo-name>-pr<N>

# Write a RESURRECT.md so future-you knows what this is
cat > ~/archive/<repo-name>-pr<N>/RESURRECT.md <<'EOF'
# <Repo> — PR #<N> Shelved

**Date shelved:** <date>
**Branch:** `<branch>`
**Last commit:** `<sha> <subject>`
**Remote fork:** <fork-url>
**Upstream:** <upstream-url>
**PR:** <pr-url>

## Why it's shelved
<one-paragraph context — e.g. "Apollo plugin was uninstalled; this branch
adds the google_health + fitbit schema that PR #10 was working on. With the
plugin gone, the schema has no consumer locally — but the upstream maintainer
may still want the contribution.">

## What's preserved
- All commits on `<branch>` (intact locally + on fork)
- Uncommitted edits stashed as `stash@{0}`: <file list>

## To resurrect
\`\`\`bash
cd ~/archive/<repo-name>-pr<N>
git checkout <branch>      # already there
git stash pop              # brings back the WIP edits
\`\`\`
EOF
```

## Step 3: Don't Push WIP to the Fork Automatically

Resist the temptation to `git push` the stash as a WIP commit to preserve
work-in-progress on the fork. Reasons:

- Pollutes the fork's history with a "shelving" commit that has to be cleaned
  up before the PR can land
- WIP commits often fail the upstream's CI (lint, type-check, tests), which
  marks the PR as failing even if the underlying feature is fine
- The user's fork may be reviewed by others — a "this is shelved" commit
  confuses them

The stash + local RESURRECT.md is the right granularity. If the user *does*
want to push WIP, they'll say so.

## When Deletion IS Right

- `git status` clean, on `main`/`master`, no forks, no open PRs (verify with
  `gh pr list --repo OWNER/REPO --state open`)
- The user explicitly says "delete it, I don't care" with no qualifier
- The repo is a fresh clone you made yourself in this session for a one-shot
  task

When in doubt, ask. "This is your `feat/google-health-schema` PR working
copy with uncommitted WIP and a fork on GitHub — do you want me to shelve or
delete?" is a 10-second question that prevents an hour of `git reflog`
recovery.

## Related

- See `pr-workflow.md` for the normal open-PR-and-merge lifecycle
- See `big-feature-pr-sequence.md` for splitting large PRs into sequenced
  smaller ones (relevant if the WIP is a stalled mega-PR)