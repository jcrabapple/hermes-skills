# Bulk Cron Job Model/Provider Migration

Session references:
- 2026-05-04 — migrated 30 cron jobs from mixed models to `qwen/qwen3.5-397b-a17b-thinking` via NanoGPT.
- 2026-05-28 — migrated 24 cron jobs from hermes-medium + crof.ai to `mimo-v2.5-pro` via NanoGPT.

## The Problem

User says: "Configure all of our cron jobs to use `MODEL` via `PROVIDER`."

You must update every existing cron job. There is no bulk update — you call the `cronjob` tool once per job.

## Procedure

### 1. List all jobs

```python
cronjob(action="list")
```

This returns a JSON array of all jobs. Note which have `model: null` (inherited defaults) vs explicit models.

### 2. Categorize jobs by current provider

Group jobs into buckets:
- **Already on target provider** — skip these (or update if model name differs)
- **Different provider, needs migration** — the bulk of the work
- **No model set (null)** — these inherit defaults; pin them explicitly if the user says "all"
- **One-shot reminders with no model** — skip if they're just plain text notifications with no LLM needed

### 3. Batch-update (parallel tool calls)

Use the `cronjob` tool in batches of ~8, all with the same model dict:

```python
cronjob(action="update", job_id="ID1",
        model={"model": "mimo-v2.5-pro", "provider": "NanoGPT"})
```

Repeat for all job IDs needing migration.

**Batching strategy:** Group into tool-call batches (e.g., 5–8 per batch). The tool calls execute in parallel within a batch. For 16+ jobs, split into 2 batches to keep things manageable.

### 4. Handle provider-crossing migrations

When jobs are on Provider A and need to move to Provider B (e.g., crof.ai → NanoGPT), these are separate from jobs on Provider C (e.g., hermes-medium → same target model). Both groups need updating even if the target model name is the same — the `provider` field must match.

### 5. Verify

Run `cronjob(action="list")` again and spot-check a few jobs to confirm:
- `model` field matches the target
- `provider` field matches the target
- `base_url` is null (unless a custom base URL was also needed)

### 6. Update memory

After migration, update the cron job memory entry with current model/provider state so future sessions know the baseline.

## Syntax Gotchas

| What you might try | Why it fails | What works |
|---|---|---|
| `model="mimo-v2.5-pro"` (string) | Validation error — expects dict | `model={"model": "...", "provider": "NanoGPT"}` |
| `provider="custom.NanoGPT"` | Runtime error: `Unknown provider 'custom.nanogpt'` | `provider="NanoGPT"` (bare config key) |
| Updating via Python `hermes_tools` | `ImportError: cannot import name 'cronjob'` | Use the `cronjob` tool directly |
| `hermes cron update --model X --provider Y` | No such CLI syntax — `hermes cron` has no `update` subcommand with model/provider flags | Use `cronjob(action="update", ...)` tool directly |
| `terminal("hermes cron update ...")` via execute_code | Same CLI limitation; `hermes cron` is a TUI editor, not a batch CLI | Use the `cronjob` tool, not shell commands |
| `hermes cron update --all` | CLI only updates one job at a time | Batch tool calls |

## Cost & Practical Notes

- Migration tool calls are cheap (no LLM invocation, just config updates)
- One-time jobs (reminders, one-shots) with `model: null` may not need migration if they're plain text notifications
- After migration, monitor 2-3 representative jobs on their next run to confirm the new model handles existing prompts correctly
