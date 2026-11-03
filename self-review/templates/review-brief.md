# Review Brief

> Terse notes only. The reviewer starts with none of your conversation, so everything it needs must be here. No diff dump: it reads the files itself.

## Task

<what the user originally asked for, one or two lines, in their terms>

## Scope

- **In:** <what this change is supposed to do>
- **Out:** <what was deliberately not touched>

## Changed files

```
<output of: git diff --name-only>
```

<plus any untracked files, named explicitly>

## Intentional oddities

<things that look wrong but are not: legacy shim kept for X, duplicate-looking branch because Y, no test because Z. Delete this section if empty.>

## Your boundary

You own: <files or subsystem>. Do not review outside it.

## Output contract

Read-only: no edits, no commits, no stashes. Report findings only, ordered by severity, one per line, in this exact shape:

```
SEVERITY  path/to/file.ext:LINE — what is wrong and why it matters
```

Severities: BLOCKER, HIGH, MEDIUM, LOW. No summaries, no praise, no restating the diff. If you find nothing, say so and name what you checked.

## Findings ledger (filled by the implementer, not you)

```
- [ ] <SEVERITY> <file:line> — <finding>
- [x] <SEVERITY> <file:line> — <finding>  (fixed)
- [~] <SEVERITY> <file:line> — <finding>  (rebutted: <reason>)
```
