# Cron false-failures and worker resource limits

Two failure classes that look alarming in `cron list` / dashboards but have distinct, fixable causes.

## 1. "Interrupted by shutdown before terminal completion" on jobs that actually ran

Symptom: a job shows `last_status: error` with exactly that message, while its output file
holds a complete response and its delivery log line says `delivered ... message_id=...`.
Same-minute logout in `errors.log`:

```
ERROR cron.jobs: Timed out waiting for local fire fence ...::<job_id>; failing closed
WARNING __main__: Job '<job_id>': fire claim ownership lost; interrupting stale run
```

Cause (fixed upstream in commit `87b013b21e`, "do not hold fire fence during heartbeat
save_jobs"): `heartbeat_fire_claim` used to run under the per-job fire fence while waiting on
`.jobs.lock`. Lock contention made the heartbeat pin the fence, so the terminal write
(`mark_job_run`) failed closed after 30s and the job was stamped failed even though the run
and its delivery had already succeeded.

Diagnosis commands:
```bash
grep "Timed out waiting for local fire fence" ~/.hermes/logs/errors.log* | tail
grep "ownership lost" ~/.hermes/logs/agent.log* | tail
```

Triage: check whether the run delivered (delivery row / message_id in agent.log). If it did,
the red status is bookkeeping; it clears on the next successful run. Don't re-run (duplicate
delivery). The fix needs the gateway restarted after the update lands — the cron ticker runs
in-gateway, so stale processes keep the old code (Check: `systemctl --user show hermes-gateway
-p ActiveEnterTimestamp` vs the mtime of `cron/jobs.py`).

## 2. Heavy script jobs OOM-killed in the restart-safe worker scope

Since external worker dispatch, cron jobs run in `systemd-run --user --scope` units with
`MemoryMax` = min(cgroup limit, half RAM, 4 GiB). A script whose memory need exceeds ~4G (or
whose spike pushes a swap-exhausted box into global OOM) dies mid-run; the execution ledger
may record the outcome as *unknown* ("Scheduler restarted after this execution's owner exited
before a terminal result").

Check: `journalctl --user --since <time> | grep -iE "oom|Killed"` and
`journalctl -k --since <time> | grep -i oom`. A per-unit line like
`The kernel OOM killer killed some processes in this unit` plus `Consumed ... 4G memory peak`
is the signature.

Fix pattern (keeps the job and its policy, no core changes): **chunk the heavy work**. For
`hermes sessions export`, the CLI collects a call's sessions in memory before writing (~620
KB per session, ~15 GiB for 24k sessions), so export in time-windowed chunks:

- Boundaries from quantiles: `SELECT started_at FROM sessions ORDER BY started_at LIMIT 1 OFFSET k*N`
- `--after` is inclusive (`started_at >= ?`), `--before` is exclusive (`started_at < ?`) — adjacent
  chunks form a clean half-open partition: `[b0,b1) [b1,b2) ... [bm,end]` (omit `--after` on the
  first, `--before` on the last).
- Each chunk lands in a temp file; stream-append into one gzip archive, then verify gzip
  integrity before any destructive follow-up (prune).
- 2000 sessions/chunk ≈ 1.5 GiB peak, ~4 s per call.
- CLI time values accept ISO timestamps (naive = local); durations mean "ago".

Caveats for filtered exports: the prune-candidate WHERE always requires `ended_at IS NOT NULL`,
so filtered (chunked) exports omit open sessions — and `prune` never deletes open sessions
either, so that omission is safe for archive-before-delete. Also, `prune` skips **archived**
rows unless `--include-archived` and skips `startup_orphan_reap` rows for 90 days from the
sweep; "No sessions match" is normal when the old sessions are archived.

Budget note: no_agent script jobs run under `cron.script_timeout_seconds` (here 960s), not the
agent 3-minute interrupt, so a chunked 1–2 minute rewrite is well inside budget.
