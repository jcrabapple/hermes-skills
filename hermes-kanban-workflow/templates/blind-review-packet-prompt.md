# Blind review packet template

Copy this shape for every blind code-review card. Build the packet OUTSIDE the repo (e.g. a git-excluded plan dir or scratch dir) and set the card's `workspace_path` to it.

## Packet contents

```text
PROMPT.md                 # the instructions below, filled in
change.diff               # git diff <baseline>..<commit>, plain file
<repo-relative paths>/    # copy of every changed file, preserving paths
<reference files>/        # only the unchanged shared/contract files the diff touches
```

Do NOT include: handoffs, worker summaries, test-run claims, commit messages from the implementer, prior review verdicts, or the repo itself.

## PROMPT.md skeleton

```markdown
# Blind <lane/name> review

Read only this packet. Do not inspect the repository, git history, handoffs,
worker summaries, prior reviews, or test-run claims. Do not edit files and do
not run builds. Review `change.diff` (`<baseline>..<commit>`) and the copies.

## Original task specification

The lane owns only:
- <owned globs>

<explicitly-out-of-scope integrations>

Required behavior:
1. <each acceptance criterion, as acceptance criteria — not as "the worker did X">

## Required review order

First spec compliance: every requirement starts UNVERIFIED and flips only on
concrete code/test evidence. Identify missing behavior, misleading or vacuous
tests, and extra scope.

Only if spec passes, review quality: <the domain-specific failure classes>.

## Output

- Spec compliance: PASS or numbered gaps.
- Quality findings: numbered CRITICAL/IMPORTANT/MINOR with file and concrete
  reasoning.
- Verdict: APPROVED or REQUEST_CHANGES.

Do not review or demand the explicitly deferred integration work. Do not fix
findings yourself.
```

## Delta reviews

For a fix-round delta, the packet is NEUTRAL: raw diff plus a neutral list of
what the revision now does. Never include the prior verdict, finding list,
severities, or accepted/rejected split — a reviewer that sees round 1's
verdict rubber-stamps round 2.
