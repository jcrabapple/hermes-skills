# Code-Review Dispatch Pitfalls (multi-round refactors)

How to fire the standing Kimi K3 release review correctly. Complements
`drip-mode-migrations-release-gate.md` (the gate policy) — this covers
dispatch mechanics that burned a real session.

## 1. Verify the diff range covers ALL commits since the last REVIEWED commit

During a multi-round refactor (review → fix → more tasks → next review),
diffing from the previous reviewed-range base silently SKIPS intermediate
unreviewed commits.

- Before building the review payload, run
  `git log --oneline <candidate-base>..HEAD` and check every commit was
  actually covered by a prior review round.
- In the real session: first payload used `80d72cd..HEAD` (5.9K chars —
  covered only deploy artifacts), then widening to `afa3625..HEAD` (17K
  chars — CI matrix + PG dialect tests + deploy artifacts) because Tasks
  11-12 had never been reviewed.
- **A suspiciously small diff is the tell.** ~5-6K chars for a multi-task
  release means the range is wrong; the correct payload was 3x that.

## 2. Key-file wipe recovery (background review curl 401)

The OpenRouter key is written to a chmod-600 temp file (e.g. `/tmp/or_key`)
because background processes don't inherit shell env. `/tmp` gets cleared
between sessions, so the file is often gone when you re-fire a review days
later.

- Symptom: the background curl exits 1 and the response JSON contains an
  `error` object (HTTP 401) instead of `choices`.
- Recovery: recreate the key file from Infisical (same
  `infisical-env` / key-secret path as the first time) and re-fire. The
  payload file in /tmp usually survives — only the key needs rebuilding.
- Check the key file exists (`test -s /tmp/or_key`) before firing
  long-running review curls.

## 3. Hold the release at the gate

No tag, no `gh release`, no deploy until the review lands and every finding
is triaged against real code (diff-only reads produce false positives).
Finish release prep (version bump, release notes, artifact validation) in
parallel with the review so the hold costs nothing.
