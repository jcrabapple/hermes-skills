# Driving agy against a branch or PR (not the working tree)

Recipe for a code review whose head lives on another ref. Companion to the
pitfalls in SKILL.md (plan mode is not a shell sandbox; long answers need the
artifact file).

## 1. Ground-truth the tree BEFORE writing the prompt

```bash
git branch --show-current && git status --short --branch
git fetch origin && git log --oneline -1 origin/<head-branch>
```

Never assert state you have not just verified (branch, cleanliness, test
results). agy will silently correct a false premise — typically by checking out
the branch itself — and then the prompt no longer describes what was actually
read, so the findings cannot be mapped back to a tree.

## 2. Target the right code — three options

| Option | Use when | Action |
|---|---|---|
| Let agy check it out | tree state does not matter to you | name the head branch and `origin/<base>`; agy runs `git checkout` itself. Confirm `git branch --show-current` afterwards. |
| Explicit refs | safest; tree untouched | "Review `git diff origin/<base>...origin/<head>`; read files with `git show <ref>:<path>`" |
| Detached worktree | tree must stay put, or reviews run concurrently | `git worktree add --detach /tmp/<name>-review origin/<head>`, then `--add-dir /tmp/<name>-review` |

`git show <ref>:<path> | sed -n 'A,Bp'` and `git grep -n '<pattern>' <ref> -- <path>`
read code at a ref with no checkout — the same commands serve your own
verification pass.

### Large diffs: embed the diff, do not let agy explore (2026-09-14, PR #40 gate)
Repo-access explore-mode reviews (`--add-dir <worktree>` + "generate the diff
yourself") burned the full 25m twice in a row and produced NO artifact — agy
kept reading files and running experiments instead of writing the report.
Pattern that worked first try:
1. Dump the diff with extra context, omitting bulk data files:
   `git diff -U8 <base>..<head> -- ':!*.txt' ':!data/*' > /tmp/x.diff` (kept a
   9.9k-line diff at a reviewable 1.2k lines).
2. Assemble prompt + full diff into one file and launch with
   `-p "$(cat /tmp/prompt.txt)"` from /tmp — the file sidesteps Linux's ~128KB
   per-argument limit, and NO `--add-dir` means there is nothing to explore.
3. Prompt must demand: "Your FIRST action must be to write the full report to
   /tmp/report.md; do not read files, run git/pytest, or explore; mark
   UNVERIFIED instead of investigating" — so even a timeout leaves the
   artifact. Feed prior-pass findings in as confirm/challenge/extend items.
4. `--print-timeout 12m` is plenty in this mode (explore mode needed 25m and
   still failed).

## 3. Launch in the background, review in parallel

```bash
git diff origin/<base>...origin/<head> > /tmp/<name>.diff
```

```bash
agy -p '<prompt>' \
  --add-dir /tmp/<name>-review \
  --model gemini-3.8-flash-high --mode plan --effort high \
  --print-timeout 25m \
  --dangerously-skip-permissions 2>&1; echo "AGY_EXIT=$?"
```

`terminal(background=true, notify=true)`, then `process_manage` wait/poll. Do
not block: read `/tmp/<name>.diff` yourself while it runs. agy is a second
opinion, and your own read is what lets you triage its findings instead of
relaying them unchecked.

## 4. Prompt template (bug-fix / reliability change)

```
You are reviewing <PR or branch> for <project> (<stack>). The code is at
<path>; base is origin/<base>, head is <head-branch>.
The change claims to fix: (1) <claim 1>, (2) <claim 2>, (3) <claim 3>.

Review the full diff (git diff origin/<base>...<head>) plus surrounding code for:
- whether <mechanism under review> covers ALL failure paths — check
  commit/rollback, query building, serialization, mutation during iteration,
  ordering, races
- whether <new flag/header/param> is correctly scoped, deterministic and
  collision-safe
- test quality: would each new test FAIL on the old code?
- regressions, especially around <shared constants / claim-reclaim logic /
  scheduler tick behaviour / error handling that swallows failures>

Report findings as HIGH / MEDIUM / LOW with file:line references and a one-line
verdict. Be skeptical: verify claims against the actual code, do not trust the
PR description.
```

Two elements pay off: restating the claims (so the reviewer checks them instead
of re-deriving intent) and demanding "would the test fail on the old code?" — a
regression test that passes on the old code pins nothing.

## 5. Triage every finding before relaying it

agy's line numbers refer to whatever file it read, possibly a different
checkout than the branch under review.

1. `git show origin/<head>:<path> | sed -n 'A,Bp'` — confirm the branch really
   contains the code the finding describes.
2. Classify: real / misread / **pre-existing** (compare
   `git show origin/<base>:<path>`). A finding that predates the diff is a
   follow-up, not a merge blocker — say explicitly which ones those are.
3. Re-severity if warranted; the model's severity is a proposal, not a verdict.
4. Check whether a finding is the same bug CLASS the change set out to fix, on
   a path the change missed — that is the most valuable kind and belongs at the
   top of the report.

## 6. Landing the findings

Triage decides what ships; this is the shape of shipping it.

- **Restate the verdict from the artifact, never from the running log.** A
  review that reads as "no HIGH/MEDIUM" in the stream tail can carry a MEDIUM
  in the full document — the tail is the last screen of the output, not a
  summary. Report the count of findings straight from the saved report.
- **One fix commit per gate, then a second smaller gate on the fix diff**
  (`git diff <reviewed-commit>..HEAD`). The fixes are written by the same mind
  that wrote the original change and routinely introduce new gaps.
- **Every accepted finding ships with a test that FAILS on the pre-fix code.**
  Prove it rather than assert it: restore the old file from the review base
  (`git show <reviewed-commit>:<path> > <path>`), run exactly those tests
  (expect failures), restore (`git checkout -- <path>`), then run the full
  suite in a scrubbed environment. A new test that also passes on the old code
  documents behavior instead of pinning it, and the gate's test-hygiene LOWs
  are usually exactly this.
- **Make the new tests strict enough to fail when the behavior regresses.**
  A helper that accepts both the old and the new marker (class, attribute,
  markup shape) makes every assertion built on it blind to a revert — accept
  one shape explicitly, then assert the alternative is absent in a dedicated
  test.
- **Merge on green CI for the FINAL head.** Check runs from an earlier push are
  not the current state: a `gh pr checks --watch` can return immediately
  showing the previous commit's successful runs. Re-check after the fix push,
  and confirm the merge state before merging.

## 7. Report shape

Verdict first, then one line per claimed fix with what was actually verified,
then findings numbered by severity with file:line, then the merge decision and
any optional follow-up work. The PR's own test-count claim is not evidence; the
CI check list is.
