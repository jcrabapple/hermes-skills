---
name: session-cleanup
category: productivity
description: Safely archive and prune Hermes sessions through the supported Hermes CLI. Use for scheduled retention, state.db cleanup, session exports, or diagnosing session-storage growth. Never deletes database records directly.
triggers:
  - session cleanup
  - prune old sessions
  - session retention
  - archive Hermes sessions
---

# Session Cleanup

Maintain Hermes session history without corrupting or bypassing `state.db`.

For the legacy-to-supported migration rationale, scheduler path pitfall, and first verified cleanup results, load `references/v018-migration-and-first-run.md`.

## Canonical Workflow

The scheduled job runs `session_cleanup.py` from `~/.hermes/scripts/` (that is where
`hermes cron` resolves a bare script name). `~/.hermes/bin/session_cleanup.py` is a
symlink to it, kept only so older docs/commands still work. Edit the `scripts/` file.

Run:

```bash
python3 ~/.hermes/scripts/session_cleanup.py
```

The script:

1. Captures before statistics from `~/.hermes/state.db`.
2. Exports **all ended sessions** through `hermes sessions export`, in `CHUNK_SESSIONS`
   (2000) time-slices rather than one call.
3. Compresses the JSONL export into:
   `~/Documents/hermes-session-archives/hermes-sessions-YYYY-MM-DD.jsonl.gz`
   (not the Obsidian vault; that location was abandoned in Sep 2026 to keep ~400MB
   weekly snapshots out of vault sync).
4. Test-reads and JSON-parses the first exported record.
5. Prunes sessions older than 90 days through:
   `hermes sessions prune --older-than 90 --include-archived --force --yes`
6. Prunes cron-source sessions older than 7 days (CRON_RETENTION_DAYS, was 30 until 2026-10-09): cron run transcripts have no long-term value and historically generated ~60% of all session rows. Cron outputs survive separately in `~/.hermes/cron/output/`.
7. Retains the newest eight compressed weekly exports.
8. Prints a machine-readable JSON report.

### Both flags are mandatory

- `--include-archived`: expired sessions remain in `state.db` as archived rows and a
  plain `--older-than` prune matches none of them (verified Sep 2026: plain prune
  deleted 0 while thousands of archived sessions sat in the DB).
- `--force`: since Hermes 0.21.4 `hermes sessions prune` refuses to run while ANY other
  process holds `state.db` — gateway, dashboard, webui. On a live box that is always, so
  without `--force` the job fails every week. The guard exists to stop VACUUM / FTS-layout
  rewrites under a live writer (the retired-WAL failure class, #110054); prune itself is
  delete-only DML, and Hermes' own startup auto-maintenance prunes with no holder check.
  Do NOT carry `--force` over to `hermes sessions optimize` / VACUUM — that one really is
  the dangerous operation, and it stays manual and offline.

### Chunk the export

One full-history `hermes sessions export` call collects every session in memory and peaks
near 15 GiB; the cron worker has a 4 GiB cap and gets OOM-killed. Keep the chunked export
(see `references/v018-migration-and-first-run.md` for the incident).

## Safety Rules

- `state.db` is the source of truth. Never delete database rows manually.
- Export and verify before pruning.
- Use supported `hermes sessions` commands for database changes.
- Do not classify sessions by keywords. The old classifier incorrectly marked nearly every session as high-value.
- Do not write one Obsidian note per session. The compressed JSONL export is the archival artifact.
- Never modify MEMORY.md as part of session retention. Memory hygiene is a separate workflow.
- The cron scheduler handles delivery. Do not send a duplicate email from inside the job.

## Retention Policy

| Data | Retention |
|---|---:|
| Live sessions in `state.db` | 90 days |
| Live cron sessions in `state.db` | 7 days |
| Compressed full exports | 8 weekly archives |
| Legacy JSON mirrors | 90 days |
| Memory and user profile | Untouched |

## Manual Commands

```bash
hermes sessions stats
hermes sessions list --limit 20
hermes sessions export /tmp/hermes-sessions.jsonl
hermes sessions prune --older-than 90 --include-archived --force --yes
```

Count what a prune would delete before running it: add `--dry-run` (which also skips the
holder refusal, so it works under a live gateway).

## Verification

After a run:

```bash
hermes sessions stats
python3 - <<'PY'
import gzip, json
from pathlib import Path
p = sorted((Path.home()/"Documents/hermes-session-archives").glob("*.jsonl.gz"), key=lambda x: x.stat().st_mtime)[-1]
with gzip.open(p, "rt") as f:
    first = json.loads(f.readline())
print(p, first.get("id"))
PY
```

For physical space reclamation after a large prune, VACUUM OFFLINE only (it rewrites the store; under a live writer every agent can end up refusing turns). Proven 2026-10-09: a `systemd-run --user` script stops `hermes-gateway` + `hermes-dashboard`, checks `/proc/*/fd` for any remaining `state.db` holder (aborts if one exists), runs `hermes sessions optimize` (FTS merge + VACUUM: 1122 MB -> 802 MB in ~40 s), runs `PRAGMA integrity_check`, then starts both services. Downtime was about 1 minute. Check `PRAGMA freelist_count` first: VACUUM reclaims only free pages, so it gains nothing on a store with no recent prune.

Why the DB stays large even with the job healthy: prune measures age by LAST activity and deletes only ENDED sessions. Never-ended (crashed/abandoned) sessions are skipped forever, and the weekly export does NOT archive them (it exports ended sessions only), so `hermes sessions delete <id>` on them loses data that exists nowhere else. A compression chain with a recent tail also keeps its old segments. Count dry-run matches with `awk '$2 ~ /^20[0-9][0-9]-/'`: cron ids start `cron_`, not a date.

Obsolete instruction kept for history (do not use online):

```bash
sqlite3 ~/.hermes/state.db 'VACUUM;'
```

- Archive growth: each weekly export is a FULL snapshot (~400MB gz); 8 retained ≈ 3GB in the Obsidian archive dir (kept out of vault sync). If that grows, switch to incremental exports instead of trimming retention.
- After a large prune the DB file does not shrink until `VACUUM;` runs (25s for ~1.5GB, safe online in WAL mode). The script does not VACUUM; run it manually after the weekly job when the report shows a large sessions_pruned delta.

## Failure Handling

- Export failure: abort without pruning.
- Empty or invalid gzip: delete the bad archive and abort.
- Prune failure: preserve the successful export and report the CLI error.
- Low disk space: remove expired session exports first, not current database files.
- Active sessions are naturally protected by the 90-day cutoff.

### Read stdout, not just stderr

`hermes` refusals print to **stdout** and exit 1 (`Refusing \`hermes sessions prune\`: another
process is using state.db…`). A wrapper that reports only `result.stderr` produces an empty
reason — that is exactly how this job failed on 2026-09-27 with
`{"status": "error", "error": "session prune failed: "}`. Always combine both streams
(`_cli_failure()` in the script).

A refusal is never a data-loss event: the export runs first and the archive is already on
disk and gzip-verified when the prune is refused. Check the newest archive before doing
anything else.

### Diagnosing a failure

```bash
cat ~/.hermes/cron/output/session-cleanup-weekly/<newest>.md   # what the job reported
hermes sessions prune --older-than 90 --include-archived --yes # reproduce the refusal by hand
```

A holder refusal names the PIDs (`hermes gateway status`, `ps -p <pid>`) — expected on a
live box; the fix is `--force` in the script, not stopping the gateway.

## Historical Note

`~/.hermes/bin/session_cleanup_legacy.py` is retained temporarily for audit history only. It must not be scheduled or run: it operated directly on legacy JSON mirrors, used unreliable keyword tiers, and did not prune `state.db`.
