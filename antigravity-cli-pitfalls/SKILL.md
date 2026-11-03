---
name: antigravity-cli-pitfalls
description: Pitfalls and headless fixes for Antigravity CLI (agy).
version: 1.0.0
---

# Antigravity CLI (`agy`) — Non-Interactive & Headless Pitfalls

Antigravity CLI (`agy`) is used for subscription-quota delegation and agentic tasks. When driven autonomously or via Hermes terminal execution, several headless pitfalls apply:

## Key Non-Interactive Pitfalls & Solutions

1. **Silent Failures in Non-Interactive Mode (`agy -p`)**
   - **Issue:** Running `agy -p "task"` without interaction causes internal tool calls (such as `write_file` or bash execution) to seek user approval. Since non-interactive mode cannot present a prompt, tool calls are silently denied. The CLI exits with code 0 but produces empty output or incomplete work.
   - **Fix:** Always pass `--dangerously-skip-permissions` when running `agy -p` programmatically or non-interactively.

2. **Stdout Suppression in Non-TTY Environments**
   - **Issue:** `agy -p` suppresses stdout output when executed outside of a pseudo-terminal (non-TTY).
   - **Fix:** Set `pty=true` on the `terminal()` execution call, or wrap the command with `script -qec "..." /dev/null`.

3. **`--mode plan` is NOT reliably read-only.** agy can leave stray
   uncommitted edits in repo files (source files, not just the plan
   artifact) while "writing its plan", despite plan mode and a read-only
   directive in the prompt. After ANY agy review run against a repo,
   restore strays before trusting the tree — but a bare `git status`
   cannot tell agy's edits from your own uncommitted work. Snapshot
   BEFORE the run (`git status --short --branch > /tmp/tree-before-gate.txt`),
   diff the post-run tree against it, and preserve strays as /tmp patches.
   Plan-mode strays are often REAL fixes (one gate caught and corrected an
   agent-authored requirements regression) — judge each stray by diffing it
   against the pre-run file, then running compile + the full suites on the
   tree WITH the strays: adopt what verifies green and stays in scope,
   revert only what fails or drifts, and ship the verified diff either way.
   Plan mode does not sandbox the SHELL either, so agy also runs `git`, `pytest`,
   and anything else it likes. It will check out the branch it was asked to
   review, leaving the tree on a DIFFERENT BRANCH than you left it — re-check
   `git branch --show-current` alongside `git status --short` after every run,
   not just for stray edits. It may also start the full test suite on its own
   initiative, so budget wall time (background + `notify=true`, a generous
   `--print-timeout`) instead of expecting a fast file read. Where that shell
   access is harmless, use it: naming the head branch is enough for agy to
   fetch/checkout and review the right code by itself.

4. **Go duration flags reject bare numbers.** A bare-integer value on a
   Go-duration flag (e.g. `--print-timeout 900`) exits 2 printing usage:
   Go's duration parsing requires a unit. Pass `20m`, never `900`. When
   agy exits 2 with usage, suspect the VALUE's format before the flag's
   existence — flags that exist still fail on malformed values.

5. **Combined Headless Command Pattern**
   ```python
   terminal(
       command="agy -p 'Refactor auth module' --dangerously-skip-permissions",
       workdir="/path/to/project",
       pty=True,
       timeout=180
   )
   ```

6. **Never relay a verdict from the log tail — read the ARTIFACT.**
   A high-effort run produces more output than the Hermes process log keeps:
   `process_manage` wait/poll returns only the last screen, and that screen can
   UNDERSTATE severity — the tail of a findings table reads like "pass, no
   HIGH/MEDIUM" while the document lists a MEDIUM further down. The tail is an
   arbitrary window, not a summary. agy persists its own output under
   `~/.gemini/antigravity-cli/brain/<run-uuid>/` and prints the path in its
   output, so `read_file` that document before reporting or acting on anything.
   For a deterministic path, require the prompt to save its output to a named
   file and print the path.

   Recovering the report when no named file was written: the full text is in
   that run's transcript. `ls -lt ~/.gemini/antigravity-cli/brain/ | head`
   lists sessions newest-first, but SEVERAL recent ones usually exist (other
   repos, other agents) and the newest is not necessarily yours — pick the
   right one by grepping for a string unique to this diff
   (`grep -rl '<symbol or test name from the review>' ~/.gemini/antigravity-cli/brain/`),
   then extract from `<dir>/.system_generated/logs/transcript.jsonl`: parse
   each line as JSON, walk the nested string values, and take the LONGEST text
   containing "Verdict" (streamed chunks repeat the body, so longest-wins
   beats first-wins).

## 7. A gate's proposed FIX is a hypothesis — verify it before applying

agy diagnoses well and prescribes confidently, and its remedy can invert the semantics it is
describing: one gate proposed treating an API policy keyword as "the author" when the
instance's own swagger defines that keyword as "the user making the request", which would have
denied exactly the users the rule covered. So, for every finding whose fix re-implements
someone else's semantics:

- Check the fix against that system's authoritative source (swagger/openapi, library code,
  live response), not against the review's prose. When they disagree, the spec wins and the
  disagreement goes in a code comment naming the source.
- Grep every token, CSS variable, or symbol the fix names before substituting it — a suggested
  name that does not exist is common, and the real equivalent is a different token.
- Verify a claimed library bug in the INSTALLED library's source, not its docs or the
  finding's prose: one finding asserted a helper b64-decodes its PEM input, which the docs
  would never contradict — reading the vendored code confirmed it. When you cannot verify
  against the real mechanism, mark the finding UNVERIFIED instead of adopting it.
- After adding async tests in a fix round, confirm the reported test COUNT grew: async
  tests on plain `unittest.TestCase` run as silent no-ops (green count, zero assertions
  executed), and a reviewer can flag the whole batch as untested.
- When adopting a fix invalidates an existing test assertion, REWRITE the assertion to pin
  the new invariant EXACTLY (exact string/shape), not loosely — and put the mechanism you
  discovered into the test's comment. Example: switching snippet highlighting from in-band
  `<mark>` to private-use sentinels surfaced that a full-text tokenizer splits literal
  `<mark>` into tokens, so its inner word IS a genuine match while the angle brackets
  travel as plain text — the rewritten test asserts the exact output string, not just
  'contains the sentinel'. Loose rewrites ('assert not in <mark>') hide the next collision.
- Before deleting a failing assertion, ask what real invariant it encoded (shorter docs
  rank higher under FTS rank is correct behavior, not a bug) — fixed tests die, behavior
  expectations migrate.
- Apply only what verified, rebuild, re-run the gates, and say which findings you rejected or
deferred with the reason. Never silently drop one; never adopt one you could not check.

## 8. Delta review rounds: close the loop through the reviewer, not just the coder

A CHANGES-REQUIRED verdict becomes a fix round, and the fix round gets its own gate. The
pattern that works:

1. Apply fixes, run the full suites, then COMMIT before re-gating — the gate reviews a
   commit range, not a dirty tree.
2. Put the triage in the commit message: every finding marked adopted or rejected WITH the
   reason (one line each). This is the durable record; the next gate prompt links to it by
   summarizing the same triage.
3. Write the delta prompt as a verification task, not a fresh review: for each original
   finding ask RESOLVED / NOT-RESOLVED / PARTIAL with file:line evidence read from the
   working tree, plus new bugs introduced by the fix diff, plus judgment calls on the
   rejected findings (give the reviewer the rejection rationale and the code location that
   supports it). Attach the fix diff after the prompt (cat prompt diff > full), same model,
   same effort, background + notify.
4. Snapshot the tree before the delta run too (`git status --short --branch > /tmp/tree-before-gate2.txt`) — the stray-edit rule from §3 applies to every round.

Two triage rules that decide findings before the delta round:

- A finding whose proposed change conflicts with behavior that a test deliberately pins is
  REJECTED, not adopted: read the test and its comment first (grep the test tree for the
  symbol before 'fixing' reviewed behavior — hand-pinned semantics survive resyncs and
  refactors precisely because a test asserts them). Put the conflict in the commit message.
- A rejected finding must still be judged by the next gate, so the rejection rationale has
  to be in a place the delta prompt carries — never silently dropped.

## Companion references

- `references/branch-and-pr-reviews.md` — driving agy against a branch or PR
  that is not the working tree: targeting options (let agy check it out,
  explicit refs, detached worktree), the review prompt template, and triage of
  its findings against the ref before relaying them.
