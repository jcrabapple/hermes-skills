# Hermes v0.18 Session Cleanup Migration

This reference records the migration from legacy JSON-file cleanup to the supported `state.db` workflow.

## Legacy failure pattern

The old cleaner scanned `~/.hermes/sessions/session_*.json`, classified sessions by broad keyword matches, wrote one mostly-empty Obsidian note per selected session, and deleted the JSON mirror. This had three structural problems:

1. `state.db` remained the source of truth, so deleting mirrors did not actually prune Hermes session history.
2. Broad keywords such as `code`, `research`, or family names overclassified large batches.
3. Reports described mirror-file space as if the database had been cleaned.

Keep the old script only as audit history. Never schedule it.

## Canonical migration

1. Export all sessions with `hermes sessions export`.
2. Compress and validate the JSONL before any deletion.
3. Prune through `hermes sessions prune --older-than 90 --yes`.
4. Remove legacy mirror files older than the same retention window only after export succeeds.
5. Retain eight weekly exports in the actual Obsidian vault.
6. Run as a `no_agent` cron job because the script already emits the final report.
7. Use a real copied script under `~/.hermes/scripts/`; the scheduler rejects paths escaping that directory and may reject symlinks that resolve outside it.

## First verified migration run

The initial supported run exported the complete database, then pruned 1,961 sessions and 32,319 messages older than 90 days. It also removed 750 legacy JSON mirrors after archive verification. A later SQLite `VACUUM` reclaimed physical database pages.

## Verification sequence

- Compare before/after counts from `hermes sessions stats`.
- Confirm the gzip archive exists and its first JSONL record parses.
- Confirm the cron job is enabled, `no_agent: true`, and has a successful forced run.
- Run `VACUUM` only during a quiet period and only after a successful backup/export.
- Do not combine session retention with MEMORY.md editing; they are separate maintenance classes.
