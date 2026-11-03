---
name: self-review
description: Review your own diff critically, or delegate the read.
version: 0.1.0
author: Hermes
metadata:
  hermes:
    tags: [CodeReview, Delegation, Quality, Git]
---

# Self Review

Critically reviews the change you just made, fixes the real findings, and loops until clean or the loop cap is hit. Picks between reading the diff yourself and delegating it to a fresh read-only reviewer based on the size of the change, erring toward delegate. It does not gate completion claims (`verification-before-completion` does that) and does not choose which reviewer profile or model to use (`code-review-routing` owns Jason's routing). Needs a git working tree; no other dependencies.

## When to Use

- "Review your changes", "check your own work", "critically review what you just did".
- Before claiming a feature or fix is done, and before opening a PR.
- After a subagent or coding CLI reports "done" and you are about to trust it.
- The diff spans several files and you would be grading your own reasoning.
- NOT for: proving a completion claim (use `verification-before-completion`), routing review to a profile/model (use `code-review-routing`), or reviewing someone else's PR as a normal reviewer.

## Prerequisites

- The change exists in a git work tree (committed or not).
- Delegated path: `delegate_task` available. Jason's standing review route is the `reviewer` profile; follow `code-review-routing` rather than inventing a model, and do not route by default through OpenRouter.

## How to Run

Collect the diff through the `terminal` tool, choose the path by size, run the loop, and only then verify and report. Reviewer briefs are written from `templates/review-brief.md` with `write_file`.

## Quick Reference

| Change | Path |
|---|---|
| One file, one focused fix or feature | A: review it yourself |
| Multiple files, features, or fixes | B: delegate |
| Unsure | B: delegate, the cost is low and the unbiased read is the point |

Reviewer contract: read-only, no edits, findings only. Every finding carries a severity and a `file:line`. You triage; you apply the fixes.

Findings ledger, one line each, so the loop can be verified:

```
- [ ] HIGH  path/to/file.ts:41 — retry resets backoff on 429
- [x] MED   path/to/file.ts:88 — dead branch after early return
- [~] LOW   path/to/file.ts:12 — naming; rebutted: matches public API
```

Loop cap: 3 cycles. After that, stop and report what remains open.

## Procedure

1. **Collect the diff, not your memory of it.**

   ```bash
   git status --short && git diff --stat && git diff --name-only
   ```

   Then read the actual changes: `git diff` for unstaged, `git diff --cached` for staged, and open any untracked files with `read_file`. Review the change, never the whole repo.

2. **Choose the path** using the table. One file and one focused concern: Path A. Anything broader, or any doubt: Path B.

3. **Path A: read with a sceptical eye.** Five axes, in this order: correctness, completeness against the original ask, regressions, over-engineering, unwarranted verbosity. Fix what you find directly. If the fix grows past the original boundary, switch to Path B.

4. **Path B: brief the reviewer.** Copy `templates/review-brief.md` to a scratch path and fill it with `write_file`. The reviewer sees none of this conversation, so the brief must carry:
   - changed file names only (`git diff --name-only`), not the diff dump
   - the task you were originally given, and what was in and out of scope
   - anything intentional that looks wrong but is not
   - terse notes: keywords and bullets, not prose. The reviewer is a capable model, not an audience.

5. **Slice only on independent work.** One reviewer per group of changes that do not interact, each with an explicit boundary (files or subsystem it owns). When slices share an interface or contract, brief at least one reviewer on both sides, or use a single reviewer; a reviewer that sees one side cannot catch the interaction. Do not split for its own sake.

6. **Keep the reviewer fresh.** Spawn it with `delegate_task` so it starts without this conversation's framing. Do not fork the current context for the adversarial read: a fork inherits your bias and defeats the purpose. For very complex work, pin the most capable model available to the subagent.

7. **Triage by severity, then act.** Apply fixes for genuine findings. Push back, with reasoning, on findings that are wrong rather than changing correct code to satisfy them. Record each disposition in the ledger.

8. **Verify each fix** with a fresh build, test, or lint run through `terminal`. A fix that was not re-run is not a fix.

9. **Loop if the change moved a lot.** Re-run the review on the delta, maximum 3 cycles total, then report remaining findings instead of looping again.

## Pitfalls

- **Reviewing from memory.** The diff contains things you forgot you wrote. Read the patch.
- **Self-review on a large change.** You re-read your own rationalisation as correct. One file or one concern is the ceiling for Path A.
- **Forking the reviewer.** A forked context agrees with you. Fresh context is the entire value.
- **Overlapping slices.** Two reviewers on one contract produce two half-verdicts and miss the seam.
- **Prose briefs.** Page-long context burns the reviewer's attention; bullets and file names outperform.
- **Delegating a one-line fix.** Spawn, brief, and triage costs more than reading four lines.
- **Bending correct code to a wrong finding.** A fresh reviewer is unbiased, not infallible. Rebut with evidence and log it as `[~]`.
- **Fixing without re-verifying.** Then you claim done on unrun tests. See `verification-before-completion`.
- **Looping past the cap.** Cycle four almost always reviews your fixes to the fixes. Stop at 3 and hand off what is open.
- **Reviewing the repo.** Scope creep turns a 40-line review into a survey nobody asked for.

## Verification

Save the ledger to a scratch file and assert nothing is still open through the `terminal` tool:

```bash
test "$(grep -c '^- \[ \]' /tmp/review-ledger.md)" -eq 0 && echo CLEAN || echo OPEN-FINDINGS
git status --short                          # fixes present in the tree
```

`CLEAN` plus a fresh passing build/test run is the only evidence the loop closed. An open `[ ]`, a `[~]` without a stated reason, or a fix with no re-run is an unfinished review.
