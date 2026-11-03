---
name: external-review-triage
description: Use when triaging review findings or dispatching/receiving a plan re-review.
version: 1.2.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [code-review, delegation, triage, agy, quality-gates]
---

# External Review Triage

Class: an external blind reviewer (agy/Gemini, Kimi, GLM review pass) returns
numbered findings on a finished feature; the orchestrator decides which are
real, then delegates the fix round. The reviewer's report is CLAIMS, not
facts — a confident reviewer produces false positives like anyone else, and
fixing a false finding removes correct code.

## When to Use

Load when a review pass (agy/Gemini blind review, Kimi gate, GLM full-repo
review) has returned findings on code this session shipped or is about to
ship, or on an implementation PLAN, and a fix round must be dispatched.
Plan review triage differs only in target: findings cite a plan section or
task, and each claim must be checked against the raw source the plan
operates on (repo checkout, deployed Dockerfile, base image) plus the
official documentation of any external API the plan sends requests to —
see Triage step 4a.

## Triage (before any fix dispatch)

1. Classify every finding accept / accept-narrowed / reject. Never dispatch
   "fix all N".
2. Locate code by symbol name, not the reviewer's file:line — review line
   numbers often point into a concatenated diff, not real files.
3. Verify "X never closes/crashes/rejects" claims about a LIBRARY in the
   dependency's own source, not from memory. Reviewers reason from API
   signatures; the source has the bodies, and reading them settles the claim
   in minutes:
   - Dart packages: ~/.pub-cache/hosted/pub.dev/<pkg>-<ver>/lib/src/
   - Flutter engine/SDK: ~/development/flutter/ (engine Java under
     engine/shell/platform/android/, framework under packages/flutter/lib/)
   - Python: the active venv's site-packages.
4. Reject with a one-line mechanism reason ("the library's unmount() already
   closes these"), never a bare "false". A rejection you cannot ground in
   source stays open.
4a. Verify external-API claims (parameter shapes, limits, routing options)
    against the provider's OFFICIAL docs, not the reviewer's memory or the
    test implementation's working code — a test instance can run a payload
    that current docs reject, and a reviewer can demand a suppression form
    the provider documents as broken. Web search settles these in minutes.
4b. Verify the reviewer's file references against the actual repo before
    locating code by them — reviewers cite from memory too. When they point
    at line ranges inside a minified bundle or a Dockerfile that the base
    image ships, the line numbers are unreadable and the review must be
    re-anchored on the SOURCE file before anything else can be triaged.
5. Narrow over-accepts: keep the real defect, drop the speculative remedy the
   reviewer attached to it. Fixing a leak does not require redesigning the
   retention policy around it.
5a. When accepting a fix, trace the STATE the fix depends on before writing it
   into the triage. A reviewer proposes a guard against a flag whose
   production semantics they only half-read (e.g. `loading` that is only set
   for no-focus loads, so a cached-content refresh never has it true). Read
   the actual state transitions, and if the suggested guard does not fire in
   the buggy path, classify accept-NARROWED: keep the visible defect, write
   your own required mechanism (often widening the flag's setter, not adding
   a consumer-side condition) into the triage file, and say why the reviewer's
   mechanism was insufficient.
6. Write a binding triage file the fix coder must read first: accepted items
   with the exact intended behaviour and test to write, rejected items with
   reasons, explicit do-NOT-implement markers. The raw report is context only
   and loses to the triage on conflict.

## Dispatching the fix round

- One coder, all accepted items, triage file path in the goal.
- Failing-first TDD with PROOF: each new test shown failing on the current
  code, observed pre-fix failure message reported back per item. If a test
  cannot fail pre-fix, the coder says so explicitly; apply the defensive fix
  anyway and keep the test as a guard for the next engine/dependency upgrade.
- Include: baseline test count ("all green" plus baseline alone proves no new
  tests landed — wait for a higher count), closed file allowlist,
  layout-sensitive tests that must pass UNCHANGED, no commits, repo AGENTS.md
  as binding, and which secret files / prod services are off-limits.
- Reward-hacking clause with the one exception spelled out: tests the triage
  explicitly reverses get REPLACED with tests of the new behaviour, never
  silently deleted.

## Close-out

- Spot-read the riskiest change yourself — the one that could eat user data
  or state — before trusting the coder's summary.
- Run full validation (analyze + full suite + build) in your own context, then
  commit yourself. Coders leave work uncommitted by instruction.
- "Could not make it fail pre-fix" is a result, not a failure: record which
  item, keep the defensive fix, let the test guard it.
- Replay claimed red-checks with the IMPLEMENTER'S exact mutation, not a
  plausible weaker one. A partial mutation can pass vacuously — e.g. a
  generation-guard test can survive a guard-only break because an earlier
  `job.cancel()` still wins the race; the claimed red usually needed both the
  cancellation and the guard removed. If your replay is green, read the handoff
  for the exact break before judging the test vacuous, then re-run once.

## Delta re-reviews (verifying a fix round)

- Send the fix diff back through the reviewer with a NEUTRAL packet: raw diff
  plus your own neutral list of what the diff claims to fix. Never include the
  prior verdict or the original findings — a reviewer that sees round 1's
  verdict rubber-stamps round 2. This extends the blind rule: each review
  round starts with zero knowledge of prior rounds.
- Expect the delta review to find NEW issues in the fix code itself. Triage
  those exactly like round 1 findings; small (≤3) accepted items are faster to
  fix yourself than to dispatch another coder round.

## Re-reviewing a revised plan or fix (no fix round to dispatch)

When the user wants the revised artifact reviewed again rather than a coder
dispatched:
- Open a NEW review card. Reuse is a verdict leak: a card opened before the
  revision still shows the old status and old post in its history.
- The card body is a NEUTRAL packet: the reviewer states what the revision
  now does ("the plan now applies the full patch in both stages"), never the
  prior verdict, severity counts, finding list, or which findings were
  accepted vs rejected. A reviewer that sees round 1's verdict rubber-stamps
  round 2.
- Never include private or secret material in the card body (seed SQL,
  usernames, credentials). Any agent on the roster can read review cards.
- State explicitly which reviewer findings were NOT incorporated, so the
  reviewer either re-argues them with a mechanism or drops them.

## Fetching the full review report
- The kanban completion summary truncates a finished reviewer's findings.
  Pull the full verdict from the reviewer's run session with session_search
  (session_id from the task's worker_session_id metadata, profile=<reviewer>)
  and scroll to the last assistant message — that is the complete report with
  the numbered findings and file/line evidence the triage needs.

## Pitfalls

- Parallel coders in one repo make interleaved test runs fail on the OTHER
  coder's half-written test files. Don't steer on those failures; verify the
  full suite together only after all coders report done.
- A mid-run green suite can still be the baseline count: coders validate
  before adding tests. The final count must exceed baseline by the number of
  promised tests, or the deliverable is incomplete.
- When breaking code in place for a red test, mutate ONLY the condition and
  put any marker at end of line. Appending a `// comment` before the
  statement's `return` comments the return out, so unrelated tests fail and
  the red run proves nothing — redo it with the marker after the full
  statement.
- In lane-gated repos, point a post-integration fix round's validation BASE at
  the INTEGRATION commit, not the original lane baseline. The broader diff now
  includes orchestrator-owned files and an ownership check fails by design,
  turning a clean fix round into a false gate failure.
- Restore a mutated file by exact snapshot, not `git checkout -- <file>`, when
  the file carries other uncommitted fix-round changes. Git restores the last
  commit and silently reverts those neighboring fixes, so the subsequent green
  run proves the wrong tree; read the file before the mutation, write that exact
  content back, and compare it after the run.
