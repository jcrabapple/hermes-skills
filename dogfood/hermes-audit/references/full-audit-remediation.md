# Full Audit Remediation Playbook

Use after gathering live Hermes state when the user asks for a full self-assessment or cleanup review.

## Classify findings before acting

| Class | Examples | Default action |
|---|---|---|
| Safe repair | Config schema migration, reset stale failed-unit state, fix missing skill reference, pin an unpinned cron after model drift | Apply, then verify |
| Reversible operational change | Pause a stale or unsafe cron job, disable an unused service | Apply when evidence is clear; report how to resume |
| Destructive cleanup | Delete backups, checkpoints, sessions, skills, containers, volumes | Report first or obtain explicit scope; never infer that related volumes/data should also be deleted |
| Structural consolidation | Merge overlapping skills, rewrite retention architecture | Recommend and stage carefully; do not bulk-change during an audit |

## Verification rules

- A cleanup claim requires a second live check of the source of truth.
- Cron state: inspect `jobs.json` as source of truth, then compare CLI output.
- Session cleanup: verify `hermes sessions stats` or `state.db`, not only legacy files under `sessions/`.
- Git-backed automation: verify clean worktree, latest commit, and remote synchronization. Retention scripts must stage deletions with `git add -A`, not only add the newest artifact.
- Storage remediation: measure before and after. Identify whether apparent growth is current data, snapshots, Git/LFS objects, or stale legacy files.
- Long-running package/image transactions may outlive the initiating CLI timeout. Check transaction status and logs before retrying or claiming failure.
- A forced cron run is not verified until the recorded status is successful and the produced artifact or repository state is checked.

## Common audit traps

1. **Reported success without source-of-truth verification.** A script may delete files while leaving the real database untouched.
2. **Ghost fixes.** Session history may say a cron skill reference was fixed while live `jobs.json` still contains it. Trust current state.
3. **Retention that deletes files but does not commit deletions.** The local directory looks pruned while Git remains dirty and remote history retains the wrong set.
4. **Snapshot multiplication.** A nightly backup may create a multi-gigabyte source snapshot before producing a small filtered archive. Retention must cover both products.
5. **Model drift guards.** An unpinned autonomous job can stop after a global model change. Pin the intended provider/model and force one verified run.
6. **Protected skill boundaries.** Report defects in bundled or hub-installed skills rather than creating parallel local copies.

## Report shape

Keep the final report decision-oriented:

1. Bottom-line health assessment
2. Repairs applied and verified
3. Remaining high-priority risks
4. Cleanup candidates with size/cost/impact
5. Recommended order of operations

Do not bury the main decisions under a complete inventory. Put raw counts and supporting evidence in compact tables.