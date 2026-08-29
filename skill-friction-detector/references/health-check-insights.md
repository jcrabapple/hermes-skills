# Health Checkup & Audit Insights (System Maintenance)

This reference documents key operational patterns and diagnostic findings discovered during full system health audits.

## 1. Storage & Disk Reclamation
- **`~/.hermes/backups/.git` Bloat**: If the backups directory is initialized as a Git repository tracking binary tarballs (`.tar.gz`), Git history grows continuously (e.g. 7.0GB `.git` folder for 930MB of actual backup archives). Safe fix: `rm -rf ~/.hermes/backups/.git`. The `.tar.gz` files themselves hold 7 days of rolling history.
- **Uncompressed `state-snapshots/`**: Nightly state snapshots in `~/.hermes/state-snapshots/` store uncompressed copies of `state.db` (e.g. 4.5GB each). Multiple historical snapshots consume 14GB+ rapidly. Safe fix: Keep only the most recent snapshot directory.
- **SQLite `state.db` Vacuuming**: Deleting old sessions/messages from SQLite frees pages internally but does NOT decrease the file size on disk. Reclaiming disk space requires running `sqlite3 ~/.hermes/state.db "VACUUM;"` (requires temporary free disk headroom equal to the DB file size).
- **Orphaned Cron Output Directories**: Dirs in `~/.hermes/cron/output/` that do not correspond to any active `id` in `~/.hermes/cron/jobs.json` can accumulate. Safe fix: Compare directory names against active job IDs and remove stale ones.

## 2. Memory Capacity & Hygene
- **Capacity Threshold**: `MEMORY.md` and `USER.md` failing above ~95% char limit.
- **Atomic Operations**: Use `memory(operations=[...])` to atomically drop stale, re-derivable technical entries (e.g., CLI parameters, API paths, temporary paths, redundant setup commands) and add durable user preferences or workflow rules in a single call without hit-limit rejections.

## 3. Cron Job Scheduling & Delivery
- **Hour-Boundary Clustering**: Avoid scheduling multiple heavy jobs at `:00` of the hour (e.g., 5-7 jobs at 10:00 AM) to prevent API rate limiting and process contention. Stagger schedules across minutes (e.g., `:05`, `:15`, `:30`).
- **TUI Gateway Delivery**: In a local TUI profile, `deliver="origin"` resolves to local delivery only (results stored in `~/.hermes/cron/output/` but not delivered to live chat). Jobs intended to notify the user must explicitly set an active gateway delivery target (e.g., `deliver="telegram"`, `deliver="discord"`).
