---
name: github-workflow-big-feature-pr-sequence
description: "Multi-PR sequencing pattern for big features: tracking issue + PR-sequence table + per-PR sizing rules + tripwire pitfalls. Use when the change is too big for one reviewable PR (>500-700 LOC), or when the upstream auto-merges small focused PRs fast."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [GitHub, Pull-Requests, Issues, Open-Source, Contribution-Pattern]
    related_skills: [github-workflow]
---

# Big Feature: PR Sequence Pattern

When the change you're proposing to a third-party upstream is too
big for one reviewable PR (>500-700 LOC, multiple logical layers, or
spans schema + auth + connector + wiring), **open a tracking issue
first with a PR sequence table**, then submit the PRs in that order.
The tracking issue is the canonical design doc; each PR body links
back to it.

This pattern works especially well on repos whose CI auto-merges
small focused PRs fast. The open-source `hermes-health-apollo`
plugin, for example, merged 8 PRs in one day at <2 min each — a
3,000-LOC mega-PR would have stalled, 8 × 400-LOC PRs each merged
individually. The same pattern applies to any upstream that uses
branch protection + auto-merge + a short CI loop.

The full issue body template lives in
[templates/feature-proposal-issue.md](../templates/feature-proposal-issue.md).
The load-bearing part is the PR-sequence table:

| # | Title | What it adds | LOC | Depends on |
|---|---|---|---:|---|
| 1 | `feat(x): add y schema` | <one-line description> | ~120 | — |
| 2 | `feat(x): add y auth` | <one-line description> | ~400 | #1 |
| 3 | `feat(x): add y connector` | <one-line description> | ~700 | #1, #2 |
| ... | | | | |

The `Depends on` column makes the ship order unambiguous; the
`LOC` column forces you to size honestly before opening the first PR.

## When to use this pattern

- The change touches **>500-700 LOC** of new code
- The change spans **multiple logical layers** (schema + auth +
  connector + wiring + analysis)
- The change adds a **new provider / source / backend** that
  mirrors existing ones
- The upstream's CI **auto-merges small focused PRs fast** — see
  the concrete check below
- You need **design sign-off** before writing 3,000 lines of code
  that might miss the mark

### Concrete check: is this upstream auto-merge-friendly?

Don't guess. Run a 30-second check against the upstream's recent PR
history. If the numbers say "small PRs land fast," a multi-PR series
will get reviewed; if not, you'll get one mega-PR bouncing for
weeks.

```bash
# Median PR size + median time-to-merge over the last 20 merged PRs
gh pr list --repo OWNER/REPO --state merged --limit 20 \
  --json number,additions,mergedAt,createdAt \
  | jq '[.[] | {
      additions,
      hours_to_merge: ((.mergedAt | fromdate) - (.createdAt | fromdate)) / 3600
    }]
    | {n: length, median_loc: (map(.additions) | sort | .[length/2]),
        median_hours: (map(.hours_to_merge) | sort | .[length/2])}'
```

Green light: **median <300 LOC AND median <24h to merge.** That was
`hermes-health-apollo` on the day the worked-example issue was
opened — 8 PRs merged in one day, all under 300 LOC, all under 2
minutes. Multi-PR series is the right call.

Yellow light: median <500 LOC but days to merge. Maintainer reviews
manually, not a hard blocker, but expect each PR to bounce 1-2
times.

Red light: median >1000 LOC, or multi-day merges, or worse — PRs
sitting open with no review. Multi-PR is still possible but slow
down the cadence and bundle more together.

## Pre-flight: surface load-bearing design decisions

Before drafting the design issue, identify the **3-5 decisions that
cannot be made by reading the upstream's code alone** and ask the
human to pick. This is what saves the multi-PR series from
churning — if the human says "use a key-value table for daily
metrics" on day one, the schema PR ships; if the agent picks
silently and the human disagrees on day four, you throw away
schema PR + connector PR + half the wiring.

Use the `clarify` tool with multiple-choice questions (4 options,
each one a real alternative the agent could implement). Common
load-bearing decisions for "add a new X to upstream Y":

1. **API / data source** — "which upstream API(s)?". For a
   wearable / health / data provider: primary vs opt-in secondary
   vs both. The answer changes the auth scope, the connector
   module count, and the rate-limit story.
2. **Storage model** — "how do we represent the new provider's
   data alongside the existing one?". Common shapes:
   - **Parallel tables** (`<provider>_*` mirrors existing
     `<existing>_*`) — clean separation, easy per-source
     provenance, but cross-provider views need UNION
   - **Extend existing tables** (add a `source` column, COALESCE
     on read) — invasive, single source of truth
   - **Generic key-value** (`(day, source, metric, value)`) —
     flexible, kills the typed interface for new providers
   Ask which one matches the project's tolerance for
   schema churn.
3. **Auth flow** — "new OAuth client vs reuse existing vs
   delegate to a plugin you already have running locally?". This
   is the most underrated decision. Some platforms (Google
   especially) require separate clients for separate scope groups
   on unverified apps, so the answer is often forced anyway.
   Surface it before designing the auth PR.
4. **Sequencing** — "issue-first vs PR-first vs fork-wip".
   - **Issue-first** (default for auto-merge-friendly upstreams):
     tracking issue, then PRs in order, one lands before the next
   - **PR-first** (when the upstream merges anything small without
     discussion): skip the issue, ship the schema PR, see if it
     lands
   - **Fork-wip** (large uncertainty about the design): build
     everything in a fork, then break it up after it works
     end-to-end
5. **What NOT to migrate** — out of scope, explicitly. The agent's
   default is to do the safest, most additive thing. Sometimes the
   human wants the invasive refactor. Ask.

Cap the question batch at 5 — past that, the human starts skimming.
Make every option a real implementation choice the agent would
actually ship, not strawmen.

## When NOT to use this pattern

- The change is a **single small bugfix** or **one-file refactor** —
  one PR, not a sequence
- The upstream **requires one atomic PR per change** (rare but some
  mono-repo projects prefer it)
- You're **adapting to a fast-moving target** where the design might
  shift between PRs (then a single PR is safer; you rebase once)
- The change is **mostly deletions** (refactors). Single PR, even if
  1500 LOC, because the review cost is the diff not the size

## Rules of thumb for sizing the PRs

- **≤700 LOC per PR** — anything bigger and reviewers bounce
- **≤15 min review time** — if a PR can't be skimmed in one coffee,
  split it
- **Schema PR first** (no behaviour change, just `_migrate` SQL)
- **Auth PR second** (new OAuth flow + token persistence, no API
  calls yet)
- **Connector PRs third** (the actual sync / fetch logic, one per
  upstream API)
- **Wiring PR fourth** (`sync_now`, onboarding, CLI subcommand,
  default schedule)
- **Feature/analysis PR fifth** (anything that consumes the new data
  — feature flags, query routing, new analysis packs)
- **Docs PR last** (README section, no code change)
- **Test PR may be its own PR or scattered through** — match the
  upstream's convention; some projects want tests with each PR,
  others want a final test sweep

Don't try to do all of this in one branch. Each PR is its own
branch, gets reviewed (or auto-merged) independently, and references
the same tracking issue via `Closes #N` or `Refs #N`.

## Pitfall: Read .gitignore + tripwire scripts before staging planning docs

Before writing any design doc, plan, context file, or scratch notes
into a cloned upstream repo, read its `.gitignore` AND any pre-commit
/ pre-push / CI tripwire scripts. Upstreams vary on what counts as
"private workspace material" that shouldn't be committed:

- Apollo-style repos ignore `docs/`, `.context/`, `.omx/`,
  `docker/`, `plans/`, `.private/`, `.local/`, `scratch/`, and a
  `scripts/secret_scan.py` actively rejects tracked paths in those
  directories.
- Most Python projects ignore `.venv/`, `__pycache__/`, `*.db`,
  `*.pem`, `*token*.json`, `*credential*.json`.
- Some projects use `.cruft/` or `.scratchpad/` for throwaway work.

**The correct home for meta-discussion is the GitHub issue body, not
a file in the repo.** The issue body has its own version control, is
searchable, and is the natural place for a tracking issue that
prefaces a PR series. If you really do need a long-form design doc
that lives alongside the code, propose a new directory (e.g.
`proposals/`) in the issue and ask the maintainer before writing it.

**Detection:** if you `git status` after writing a planning file and
the file is in a directory that starts with `.` or matches a known
ignore pattern, move the content into the issue body or
`/tmp/<name>.md` immediately. Don't even `git add` it — the
tripwire can run on the staged-files list and fail the commit
mid-edit, which is annoying if you've already written 10KB of
design content.

## Pitfall: `git push` to a fork times out over HTTPS — switch to SSH

When pushing a fork-only branch (the kind this pattern creates),
`git push https://github.com/<you>/<repo>.git <branch>` can hang
for the full 240s timeout on some networks — including the
agent's Aurora host. The clone worked fine over HTTPS, the API
calls work fine over HTTPS, but the push is a different code path
and is the one that dies. Symptoms:

- `git ls-remote <remote>` works (returns refs in <2s)
- `curl https://api.github.com` works (<50ms)
- `git push` hangs at `Writing objects: 100%` for the full timeout
- Switching to SSH push completes in <2s

The fix is a one-liner per remote:

```bash
# Permanent for this clone
git remote set-url <remote> git@github.com:<you>/<repo>.git

# Or one-shot via env var
GIT_SSH_COMMAND='ssh -i ~/.ssh/id_ed25519' git push <remote> <branch>
```

Verify SSH key is registered: `ssh -T git@github.com` should print
`Hi <you>! You've successfully authenticated, but GitHub does not
provide shell access.`

This is **only a problem for fork push URLs**, not the upstream
remote you cloned from. The fork remote is the one that gets
created by `gh repo fork --remote`, and it defaults to HTTPS.

## Pitfall: design-doc draft file in the repo

Same family as the tripwire pitfall above but worth calling out
separately: even if you avoid the `docs/` / `plans/` /
`.context/` directories, the `secret_scan.py` (or equivalent)
tripwire can reject tracked files by glob pattern. Apollo's
scanner blocks `*secret*.json`, `*token*.json`,
`*credential*.json`, `*.pem`, `*.key`, `*.map`, `*.geojson`,
`*.gpx`, `*.kml`, `*.fit`, `*.tcx` — any tracked file matching
those globs fails the push. If a draft design doc happens to
mention "OAuth token" with a literal placeholder, the scanner
can flag it. Solution: draft into `/tmp/<feature>-proposal.md`,
not into the repo, until the issue body is the canonical home.

## Workflow

1. **Fork the repo** to your own user/org (so you can push branches
   that PR against upstream).
2. **Write the design issue** to a local file like
   `/tmp/<feature>-proposal.md` — never into the upstream's `docs/`,
   `plans/`, or other ignored directory.
3. **Open the tracking issue** on upstream with the body from
   [templates/feature-proposal-issue.md](../templates/feature-proposal-issue.md).
   Wait for a maintainer ack (or skip if the upstream is fast-moving
   and merges small PRs without discussion).
4. **Branch per PR** off upstream/main. Each branch is a clean
   fork of main + only the changes for that PR.
5. **Open PRs in order**, each one referencing the tracking issue
   with `Closes #N` (if the PR fully resolves a sub-concern) or
   `Refs #N` (if it depends on but doesn't close the issue).
6. **Watch CI** per PR. Re-push to fix. Some PRs may bounce and
   need a follow-up commit; that's fine, it's why "≤15 min review
   time" matters.
7. **Don't merge your own PRs** unless the upstream explicitly
   allows it. Wait for the maintainer (or their auto-merge) to
   land each one before opening the next in the sequence — this
   keeps the chain coherent and surfaces design drift early.

## Worked example

A real instance of this template is the [Google Health / Fitbit
connector proposal for `hermes-health-apollo`][example] — 8 PRs,
~3,100 LOC, additive-only schema, separate OAuth from existing
Workspace scopes. Issue body opens with the same
`Why → TL;DR → PR table → storage → OAuth → out of scope →
validation → questions` flow.

[example]: https://github.com/Infinite-Labs-AI/hermes-health-apollo/issues/9

The same shape works for any "add a new X to upstream Y" where
X has its own data model, auth flow, and connector module.
