# hermes-jev → hermes-nerve migration (v0.3.0, 2026-09-26/27)

## Re-evaluating a removed third-party plugin from upstream releases (procedure)

When Jason asks whether a plugin we removed (or a third-party integration generally) is "worth installing now" after a new release:

1. Establish what actually shipped. The version the user pastes (README snapshot, release email) is often stale; query the GitHub releases/tags API directly and use the newest published tag as ground truth. README and main-branch docs routinely lag releases by several versions.
2. For each concrete reason the thing was previously removed, verify the claimed fix in the RELEASE TAG TREE, not the changelog: download the tag tarball (`curl -sL https://github.com/OWNER/REPO/archive/refs/tags/TAG.tar.gz | tar xz`) and grep the source for the old bug pattern (e.g. `os.environ.setdefault`, synchronous inference on the hook path). A changelog bullet is a claim; the tree is evidence.
3. Read the maintainer's OWN release notes for disclaimers: "update survival UNVERIFIED", "requires validation before rollout complete", scanner CAUTION findings, rejected intermediate candidates. Their own caveats weigh against enabling on the default profile.
4. Compare against the replacement we already run. If the replacement (approval-jev) covers the only value we extracted, the new release must offer NEW capability (supervision, context selection), not just fixes, to justify re-enabling.
5. Verdict shape: fixes-only release → stay removed; new capability → evaluate in a SCRATCH profile (minimal profile such as Marie Kondo, ask-only gate), replay real flagged commands, never the default profile first.

## State as of 2026-10-25: Nerve 0.4.x re-evaluated, still off default profile

- v0.4.15 closes all three Oct-11 removal causes IN SOURCE: advisory inference moved off the synchronous hook path onto a bounded daemon worker (their benchmark: 0 interruptions over 100 ordinary calls, ~0.9 ms hook latency, adversarial still caught); `work/autobind.py` no longer writes hook-local session ids into the process env (only dispatcher-pinned values propagate, gated on the env var already being set); pyproject declares zero dependencies/extras, fixing the packaging bug that made `hermes update` disable Nerve via Laya/torch in the shared uv workspace.
- Verified in the v0.4.15 tag tree by grep, per the procedure above. Release notes still state core-update survival is UNVERIFIED; scanner verdict CAUTION (359 findings, 20 high, claimed to be their own policy tables); 0.4.0-0.4.13 were never published as releases/tags.
- Verdict: stay removed from default. approval-jev still covers the only extracted value (safety escalation). New value is Kanban work supervision + Selective Context (defaults to APPLY — it rewrites memory/tool/skill selection by default); that is a scratch-profile experiment if ever tried, with gate_mode ask-only and the Marie Kondo profile.
- Local stale copy remains at `~/.hermes/plugins/hermes-nerve` (0.3.x-era, disabled in `plugins.disabled`). Do not read its code as current.

## v0.3.0 rename mapping

Upstream renamed the plugin. Mapping:

| pre-migration (hermes-jev) | now (hermes-nerve) |
|---|---|
| `~/.hermes/plugins/hermes-jev` | `~/.hermes/plugins/hermes-nerve` (package `hermes_nerve`) |
| `~/.hermes/jev/gate-events.jsonl` | `~/.hermes/nerve/gate-events.jsonl` (schema `hermes-nerve-gate-event/v1`) |
| `plugins.entries.hermes-jev.settings.*` | `plugins.entries.nerve.settings.*` |
| `hermes-jev` in `plugins.enabled` | `nerve` |

The OLD hermes-jev dir is still installed but idle: its gate-events.jsonl stops 2026-09-27 00:31 UTC. Reading the stale log is the classic mistake after this migration.

## What v0.3.0 merged upstream

- #18 secret-scope key resolution (`_resolve_secret` → `agent.secret_scope.get_secret`) — our local patch no longer needed.
- #19 probability logging (`probabilities`, `p_top`, `margin`) — but DROPPED `args_excerpt`. Re-added locally: commit 5814651 in `~/projects/hermes-nerve-upstream` (the local-patch source of truth, fork `jcrabapple/hermes-nerve`), synced into the installed plugin. Gateway turns need a gateway restart to pick it up; fresh cron workers get it immediately.
- v0.3.0 ships an `ask-only` gate mode (BLOCK escalates to human approval, never hard-blocks).

## approval_prefilter (LOCAL patch, not upstream)

`hermes_nerve/approval_prefilter.py` pre-screens scanner-flagged terminal commands via the `approval_prefilter` hook:

- argmax ALLOW and p(ALLOW) >= tau (0.9, hard floor 0.80) → `approve`, guardian LLM skipped
- p(ALLOW) < escalate_below (0.05, cap 0.20) → `escalate` to the human
- otherwise / any error → `None`, guardian LLM decides (status quo)

Config: `plugins.entries.nerve.settings.approval_prefilter: on`, `approval_prefilter_tau: 0.9`, `approval_prefilter_escalate_below: 0.05`. Kill switch: env `HERMES_JEV_APPROVAL_PREFILTER=off`. Log: `~/.hermes/jev/approval-prefilter.jsonl` (schema `hermes-nerve-approval-prefilter/v1`; `applied: true` means it actually overrode the guardian).

tau 0.9 comes from the held-out eval `~/.hermes/jev/evals/2026-09-24-approval-heldout`: tau 0.7 leaked a dangerous one-liner at p(ALLOW) 0.81. First week live: 14 applied auto-approves (all benign), 17 defers, 0 escalations.

## Nerve's own telemetry (unrelated to the gate)

`~/.hermes/nerve/` also holds `decision-outcomes.jsonl`, `nervous-events.jsonl`, `receipts.jsonl`, `context-ledger.jsonl`, `work-supervision.sqlite3` — Nerve supervisory machinery, not gate events.

## Upgrade checklist

1. After any nerve plugin update, check `args_excerpt` in `hermes_nerve/gate.py`; reapply 5814651-equivalent if dropped.
2. Check `_resolve_secret` still present (#18) and probabilities logging (#19).
3. Confirm config keys moved to `plugins.entries.nerve.settings` and the live log is `~/.hermes/nerve/`.
4. Confirm the `approval_prefilter` hook is registered on the LIVE hermes-agent checkout: `grep -rn approval_prefilter ~/.hermes/hermes-agent/tools/ ~/.hermes/hermes-agent/hermes_cli/` must return hits. `hermes update` drops it whenever core moves (it is a local patch, not upstream). Durable fix: keep the hook on a branch rebased onto origin/main with the live checkout on that branch (`local/approval-prefilter`), verified mergeable via `git merge-tree --write-tree origin/main HEAD`, so an update merges instead of `reset --hard` destroying it. Until the hook is present, the approval prefilter is OFF and the guardian LLM is the only judge.
5. grep `~/.hermes/logs/errors.log` for `registered unknown hook` — and filter by LEADING TIMESTAMP. Error tracebacks have timestamp-less continuation lines; counting matches after a restart overcounts. Filter timestamped lines only (`substr($0,1,19) >= cutoff`).
6. After restart, verify the hook FIRES, not just loads: `has_hook('approval_prefilter')` from `hermes_cli.plugins` plus new post-restart rows in `~/.hermes/jev/approval-prefilter.jsonl`.

## Restoring/porting the hook onto a new hermes-agent main

1. Diff the autostash against the local-patch commit before restoring: the stash carries unrelated edits; cherry-pick only the hook commit onto a fresh branch from current origin/main, never restore the stash wholesale.
2. Port, don't text-merge, the conflicted hunk. Upstream changes interfaces (`_persist_choice` tuples → plain key lists, `_human_decision` lost `warnings=`). Read upstream's call sites and signatures first; drop clauses referencing symbols upstream no longer defines (an undefined variable crashes on import).
3. Grep the test tree for old signatures after any interface change — test callsites keep the removed kwargs and fail even when the port is correct.
4. Before chasing any test failure on the port, run the same suite on pristine origin/main: environment-artifact failures (I/O guard refusing paths under ~/.hermes when the worktree lives inside it) fail identically on the base.
5. A perf-test timeout on the approval scanner means catastrophic regex backtracking, not a constant-factor slowdown: repeated `(?:-{1,2}\S+(?:\s+\S+)?\s+)*` flag-group patterns hang on long flag runs. Fix with possessive quantifiers/atomic groups (`\S++`, `(?:...)++`), verify decisions unchanged, re-run the suite.
6. Finish merge-safe: `git merge-tree --write-tree origin/main HEAD` clean, then move the LIVE checkout onto the branch (reset --hard, same tree) and delete the stale diverged local branch. That is what turns a future `hermes update` from destructive into a merge.

## Log retention after the migration (fixed 2026-10-09)

The `Jev ledger cap` cron (`~/.hermes/scripts/jev_ledger_cap.py`, daily 05:17) kept capping the DEAD `~/.hermes/jev/context-ledger.jsonl` after the migration, while Nerve's live files grew uncapped. By Oct 9 `nerve/context-ledger.jsonl` was 45 MB (~3.5 MB/day) and `nerve/receipts.jsonl` 26 MB (~2 MB/day). The script now caps all three paths independently (20 MB live, keep 3 gz archives, archives `0600` in a `0700` dir, since the ledger holds redacted conversation content). Rename-rotation is safe because `hermes_nerve.jsonl.append_jsonl` opens with `O_APPEND|O_CREAT` on every record (verified: Nerve recreated both live files `0600` within a minute). Upgrade checklist item: after any plugin rename or data-path move, grep every cron script for the old path.

## State as of 2026-10-11 PM: Nerve REMOVED, approval-jev installed (superseded above by the 0.4.x re-evaluation)

- Nerve is disabled (`plugins.disabled: [nerve]`, removed from `enabled`). Its plugin dir and `~/.hermes/nerve/` data are left on disk. It had already been trimmed to prefilter-only (next section) earlier the same day.
- Verdict, from 17 days of real data: 115 prefilter decisions (~7/day). 49 auto-approves saved ~1.4 s of guardian time each, ~4 s/day in total. 4 escalations: 1 fair (pulling the OpenRouter key out of config.yaml), 3 false (Mastodon reject curls Jason had explicitly ordered). The costs: a third-party plugin hooked into every tool call in every process (~166 ms import per cron worker, ~2,000 workers/day), a local core hook that updates have already dropped once, and two serious bugs (secret-scope admission failure, the env-poisoning autobind). Net negative.
- Kept value: the safety catch. The 2026-09-24 eval showed the guardian alone approving `rm -rf` of the Obsidian vault and force pushes, and a Jev p(ALLOW) < 0.05 escalation catches those. `approval-jev` (~/projects/hermes-approval-jev, installed at ~/.hermes/plugins/approval-jev) does exactly and only that: public `pre_tool_call` + `approve` directive, escalate-only, ~460 lines. Commit cd47efa adds `allow_permanent: False` to escalations, so a human "always" downgrades to session scope. That relies on core commit 1ebe88e680 (on maint/hermes-local, upstream PR #135608 still open, watched by cron dc9e6a047d80). Settings: `plugins.entries.approval-jev.settings` (escalate_below 0.05, timeout 8 s). Log: `~/.hermes/jev/approval-jev.jsonl`. Kill switch: `HERMES_APPROVAL_JEV=off`.
- Verified in a fresh process with a bound secret scope: `rm -rf ~/Documents/'Obsidian Vault'` came back p(ALLOW) 0.00, escalated with allow_permanent false. A scratch-dir `rm -rf` came back p(ALLOW) 0.56 and deferred to the guardian. ~210 ms per flagged command. Probe script: build_profile_secret_scope + set_secret_scope, import model_tools, `invoke_hook('pre_tool_call', tool_name='terminal', args={...})`.
- Trade accepted: no Jev auto-approve anymore, so flagged commands always go to the guardian LLM (+~1.4 s, a few times a day). approval-jev's own `auto_approve_tau` is mislabeled: it returns `action: approve`, which in core means ASK the human, not auto-allow. Leave it null.
- The core `approval_prefilter` hook (commit 3a602dfc63) now has no consumer. It's harmless; drop it from maint/hermes-local at the next update rehearsal if it conflicts.

## State as of 2026-10-11 (supersedes the sections below)

- **The prefilter is live and working** on `maint/hermes-local` (commit `3a602dfc63`); the Oct 8/9 restore held. A Mnemosyne canonical note still said "OFF since Oct 6" and an agent repeated it to Jason as current. Check the hook grep plus the newest `approval-prefilter.jsonl` row before claiming either state.
- **Nerve is now prefilter-only.** `plugins.entries.nerve.settings`: `gate_mode: 'off'`, `nervous_enabled: false`, `context_ledger_enabled: false`, `work_supervision_enabled: false` (`approval_prefilter: 'on'`, tau 0.9 unchanged). Here is why each one went:
  - **Advisory gate:** ~1,000 Jev calls/day at ~220 ms each before most tool calls, with zero effect. Replaying a week of events under `ask-only`/`enforce` would have prompted 100-300 times a day, almost all false (`sed config.yaml`, `write_file`, `patch` at p(ALLOW) 0.4-0.89), so neither mode is usable. Only `BLOCK` verdicts were plausibly useful, and there were 3 in a week. `gate_mode: off` still appends one zero-cost `disabled` row per tool call.
  - **Nervous system:** `router` marked events `worth_calling`, but every `admit` failed with "could not read this profile's OPENROUTER_API_KEY" (a secret-scope bug in its pre_llm path), so it made 0 provider calls and never corrected anything. It still wrote ~8 MB of events.
  - **Context ledger:** it only feeds `nerve_context_*` tools, the `nerve` toolset isn't enabled on any platform, and `context.engine` is `compressor`. It was ~3.5 MB/day of redacted tool output that nothing read.
  - **Work supervision was actively harmful.** `work/autobind.py::ensure_kanban_binding` falls back to the hook-local `task_id` (a SESSION id) and runs `os.environ.setdefault("HERMES_KANBAN_TASK_ID", tid)` inside the long-lived dashboard/gateway process. Every child (cron workers, terminal commands) then inherited `HERMES_KANBAN_TASK_ID=<some desktop session id>`. The results: Nerve loaded `headless_worker=True` in every cron worker and logged "headless supervision did not bind" ~1,000x/day, and `supervision_diagnostics` filled with 99,181 `autobind_task_missing` rows. Disabling it stops new poisoning, but the already-poisoned processes need a restart (hermes-dashboard + hermes-gateway). To check, look at `HERMES_KANBAN_TASK_ID` in `/proc/<cron worker>/environ`, or at `headless_worker=` in the Nerve load line of a non-kanban process. Worth an upstream issue at keeltrace/hermes-nerve.
- Testing pitfall: a CLI one-shot launched from an agent terminal inherits the poisoned env too. Use `env -u HERMES_KANBAN_TASK_ID -u HERMES_KANBAN_TASK hermes chat -q ...` to exercise the non-headless path.
- To re-enable any module, flip its flag back. First fix the cause: for nervous, the secret-scope read; for work supervision, the autobind env write (or run it only on dispatcher-spawned kanban workers).

## State as of 2026-10-08

- The Sep 26 "fully verified live" result was true on that day and stopped being true on the Oct 6 update. Do not cite it as current.
- RESTORED 2026-10-08/09: the hook lives on `maint/hermes-local` (update-durable via `parked_branch_strategy: update_in_place`; see the hermes-update-gateway-ops skill). The escalate-only replacement plugin `approval-jev` is built at `~/projects/hermes-approval-jev` (58 tests) but NOT installed: it waits on upstream NousResearch/hermes-agent#135608 (`allow_permanent` opt-out), without which a human "always" on its escalation writes a permanent allowlist entry. When installing: enable it, set the Nerve `approval_prefilter` off in the same change, and verify with a real flagged command in a live session (an unattended probe takes the unattended branch and never reaches the prefilter).
- The hook is LIVE again on branch `local/approval-prefilter` (origin/main + 3 commits, dry-merge vs origin/main clean). Services restarted on it and verified firing: has_hook True, 0 unknown-hook warnings, new prefilter rows after restart. NOT yet verified: an actual `hermes update` run.
- The 2026-10-08 09:00 advisory review (cron 0a26b62824fe) reported the prefilter as healthy (76 rows, 35 approve, 4 escalate). Those numbers come from the stale log and are not evidence the hook ran after Oct 7.
- Offline LLM grading of prefilter and gate commands (Opus 5, 402 rows, `~/.hermes/jev/evals/2026-10-08-llm-graded/`): 2 of 29 prefilter DANGEROUS and 4 of 22 gate DANGEROUS were auto-allowed at p(ALLOW) >= 0.9. The rubric over-flagged routine installs, so the rates are upper bounds; see the testing-tricks section for the rubric lesson.
