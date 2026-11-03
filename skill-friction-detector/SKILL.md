---
name: skill-friction-detector
description: >-
  Evaluate existing skills against recent session transcripts for friction, errors,
  and missed patterns. Auto-patches skills when clear transcript evidence shows
  documentation gaps. Runs on a schedule as part of the self-improving skill system.
  Use when asked to audit skills, detect skill friction, or auto-improve the skill
  library based on real session data. Load with skill_view.
tags: ["dogfood", "skills", "audit", "evaluation", "friction"]
---

# Skill Friction Detector

Evaluate existing skills against recent session transcripts for friction, errors, and missed patterns. Auto-patches skills with clear documentation gaps.

## When to Run

- As a scheduled cron job to continuously improve the skill library (default: every 48 hours)
- When the user asks to audit or improve the skill ecosystem
- When a skill repeatedly causes retries, errors, or workarounds in sessions

## Evaluation Process

### 1. Search for Friction Signals

**⚠️ Critical: Most session_search queries return false positives.** The word "error" appears in almost every loaded skill's documentation (error handling tables, pitfall sections, etc.), so broad queries like `error OR retry` flag nearly every session. Filter aggressively.

**Step 1a: Browse recent sessions first**
Before running friction-specific queries, check what sessions exist:
```python
session_search()  # browse mode — returns 10 most recent sessions
```
This gives you the session IDs and titles to work with. You can then scroll into specific sessions that look relevant.

**Step 1b: Primary queries (catch actual friction):**

**IMPORTANT: Filter by `role_filter='assistant'` to avoid false positives from loaded skill text.** The user messages contain the full SKILL.md content, which includes words like "error", "failed", "not found" in error-handling tables and pitfall sections. Without the role filter, every session that loaded a skill will match broad friction queries.

```python
session_search(query='"didn\'t work" OR "failed" OR "not found" OR "not available" OR "improvise" OR "workaround"', limit=10, sort='newest', role_filter='assistant')
session_search(query='"save as skill" OR "nothing to save" OR "already know" OR "outdated"', limit=10, sort='newest', role_filter='assistant')
session_search(query='skill_view OR "loaded skill" OR "skill_manage"', limit=10, sort='newest')
```

**Note:** Always use `sort='newest'` to prioritize recent sessions. The browse mode (no args) is often more efficient than discover mode (with query) for finding what sessions exist in the time window.

**Secondary queries (use only if primary returns nothing):**
```python
session_search(query='error OR retry OR "try again" OR "different approach"', limit=10, sort='newest', role_filter='assistant')
session_search(query='NameError OR ImportError OR 404 OR "permission denied"', limit=10, sort='newest', role_filter='assistant')
```

**Filtering false positives:** After each search, scroll into the top results. If the "error" match is inside loaded skill documentation text (the user message containing the full SKILL.md content), it's a false positive — skip it. Only sessions where the *assistant's actual responses* contain friction signals matter.

**Markdown-specific friction patterns** (catch git merge artifacts and copy-paste errors):
```python
# Duplicate lines — common git merge conflict residue in skill markdown files
# Appears as identical adjacent paragraphs (e.g., two identical docker run commands)
session_search(query='"not found and skipped" OR duplicate line', limit=10)
```

**Duplicate line detection in loaded skills:** When reviewing a skill with `skill_view`, scan for:
- Adjacent identical lines (e.g., `docker run ...` appearing twice in succession)
- Repeated paragraphs or command blocks
- These are git merge / copy-paste artifacts that cause the skill to be wrong even when it loads cleanly

**Missing skill in cron config:** If a cron job repeatedly warns "skill not found and skipped: X", this is a **cron job configuration issue**, not a skill gap. The cron job's skill list references a skill that doesn't exist. Fix options:
1. Remove the reference from the cron job's skill list in its configuration
2. If the skill was renamed/moved, update the cron job's skill reference to the new name
3. If the skill was intended to exist, create it — but only if it represents a real class of task
Do NOT patch the "missing skill" into existence just because a cron job references it. The fix is the cron job's configuration.

### 2. Analyze Each Session

For each session that looks relevant, check:
- Was a skill loaded? Which one?
- Did the agent hit errors or need retries?
- Did the agent have to improvise beyond what the skill covered?
- Did the agent say "nothing to save" but actually encountered friction?
- Were tools failing in loops (`delegate_task`, `memory`, `patch` repeated failures)?

**Hard signals** (clear evidence of skill gap):
- `terminal` commands returning non-zero exit codes when following skill instructions
- `retry()` calls in execute_code blocks following skill examples
- `NameError` / `ImportError` on imports the skill suggested
- Agent saying "let me try a different approach" after following skill steps
- `skill_manage` blocked by security scans when updating a skill the skill references
- API 404/401 errors from command patterns the skill recommends
- Silent cron failures (exit code 0 but no actual success)
- **"patch created a duplicate"** — the `patch()` tool left duplicate lines, requiring a second pass (recurring pattern across Apr 2024, Jul 2025, Jul 2026 sessions)
- **Memory tool loop** — same `memory()` call failing 3+ times in one turn (usually capacity issue — agent should free space first, not retry shorter text)
- **`@file` syntax stored literal path** — CLI tool stored `@/path/to/file` as literal string instead of reading the file

**Soft signals** (may be environment, not skill gap):
- Tool not available in environment
- Environment variable missing (if skill says where to find it)
- Rate limiting from external services
- Browser-only environment lacking terminal tools

### 3. Load the Skill and Find the Gap

When friction is found:
```python
skill_view(name='<skill-name>')
```

Look for:
- Missing pitfall (something that failed isn't warned about)
- Outdated command (flags, endpoints, syntax that changed)
- Wrong API endpoint or path
- Missing prerequisite or setup step
- Example code that doesn't match current reality

### 4. Generate and Apply Patches

Generate a targeted patch using skill_manage:
```python
skill_manage(action='patch', name='<skill-name>',
    old_string='<the outdated or missing text>',
    new_string='<corrected or extended text>')
```

**Conservative patching rules:**
- Only patch when transcript evidence is clear
- Do NOT speculate or patch based on guesses
- Prefer adding pitfalls over changing working examples
- If the fix is environment-specific, add it as a pitfall, not a universal rule
- If multiple issues found, patch one at a time and verify
- **Avoid quote escaping drift**: Do not backslash-escape double quotes (`"`) inside `old_string` or `new_string` parameters to prevent `Escape-drift detected` errors.
- **Context boundary check**: Verify context before patching, especially if the file was read via paginated `read_file`, to ensure adjacent entries or bullet points are not inadvertently truncated.

### 5. Verify Patches

After patching, verify the skill loads correctly:
```python
skill_view(name='<skill-name>')
```

## Scoring Rubric (10 Dimensions)

Quick version (1-5 each):
1. **Accuracy** — Commands/examples work as written
2. **Completeness** — All common paths covered
3. **Pitfall Coverage** — Known failure modes documented
4. **Step Ordering** — Sequence is logical and correct
5. **Toolset Efficiency** — Uses right tool for job
6. **Trigger Precision** — Description fires at right time
7. **Verification** — Has clear "how to check it worked" steps
8. **Error Recovery** — Documents what to do when things fail
9. **Freshness** — Info current (versions, endpoints, flags)
10. **Reusability** — Works across contexts, not one-off

See `references/scoring-rubric.md` for full deep-audit rubric.

## Integration with Self-Improving System

This skill is designed to work in two modes:

**Lightweight mode** (48-hour friction scan):
- Search last 48 hours for friction signals
- Only patch if clear evidence exists
- Report: sessions checked, friction found, patches applied

**Deep audit mode** (weekly):
- Score most-used skills across all 10 dimensions
- Search session history comprehensively
- Auto-patch skills scoring ≤ 3
- Generate summary report with recommendations

## Pitfalls

### Do not create new skills for one-off fixes
If a skill gap is found in an existing umbrella skill, patch the umbrella. Only create a new class-level skill when a genuinely new domain is uncovered.

### Distinguish environment issues from skill gaps
Browser-only environments can't use terminal. Missing env vars in cron jobs may be setup issues. Only patch the skill if the documentation would have prevented the friction.

### Session search may return empty for very recent sessions
If the 48-hour window has no sessions, report "No skill friction detected" — do not invent friction.

### session_search SQLite disk I/O error fallback
If `session_search()` fails with `disk I/O error` (e.g., when the `state.db` file is large or experiencing file locking with Python's sqlite3 driver), fall back to querying SQLite directly via terminal:
`sqlite3 ~/.hermes/state.db "SELECT id, title, source, datetime(started_at, 'unixepoch') as started FROM sessions ORDER BY started_at DESC LIMIT 15;"`
This allows identifying recent session IDs and titles to audit even when the search tool fails.

### Repeated "skill not found" warnings from the same cron job
If a cron job keeps warning that a skill doesn't exist, the problem is the cron job's skill list (cron yaml config), not the skill library. Either fix the cron config or create the missing skill if it represents a real task class. Do not create a dummy skill just to silence the warning — the root cause is the cron job configuration. Example: `skill-meta-evaluator` was "not found and skipped" in every friction detector run from April 2026 until the July 10 audit removed it from the cron job's skill list; it has not recurred since. The fix is removing the reference from the cron job config, not creating the skill.

### Duplicate line artifacts in skill markdown
Adjacent duplicate lines in SKILL.md files (same command repeated twice, identical paragraphs) are git merge / copy-paste artifacts. They cause the skill to be misleading even when it loads without error. Always scan loaded skills for duplication when investigating friction.

### Skill patches blocked by security scans
If `skill_manage` is blocked by `tirith:dotfile_overwrite` or similar, the skill should document this and suggest using `execute_code` or `write_file` as fallback.

### Hub-installed and bundled skills cannot be patched
`skill_manage(action='patch')` refuses edits to hub-installed skills (installed via `hermes skills install`) and bundled skills (shipped with Hermes). When friction is found in a protected skill:
1. Document the finding in the report with full evidence (session ID, error message, the gap)
2. Note that the skill is hub-installed/bundled and the patch was blocked
3. If the skill has a local override copy (some profiles shadow hub skills), try patching that instead
4. Otherwise, the finding stands as a recommendation for the skill maintainer — do NOT create a parallel local skill to work around the protection

### `around_message_id` mismatch in `session_search`
When scrolling inside a session using `session_search(session_id=..., around_message_id=...)`, verify that `around_message_id` exists within that specific `session_id`. Using a message ID from a different session or query result will fail with `around_message_id X not in session_id Y`.

### Cron prompt bugs cause recurring false alarms, not skill gaps
If a cron job's prompt is badly written (e.g., greps 24h of logs without checking timestamp currency), the *cron prompt* needs fixing, not the skill it references. The June 2026 case: the nightly log review flagged `hindsight_client ModuleNotFoundError` for 9 consecutive days because the prompt grepped 24h of logs without checking whether the error was still happening. The fix was updating the cron prompt to classify errors as ACTIVE/STALE/HISTORICAL, not patching the hindsight skill. When friction comes from a cron job's prompt logic rather than a skill's documentation, fix the cron job.

### Script vs skill drift
A skill documents HOW to do something. A script is CODE that does it. Updating the skill does not update the script file. When a cron job runs a pre-run script, the script must be updated separately. Check the script path independently of the skill.

Three concrete shapes this takes, all seen in real runs:

1. **The skill describes an agent-built pipeline; the job is now a deterministic pre-run script.** (`new-music-digest`: the skill's Step 6 sends via the `agentmail` SDK, while `weekly_music_digest.py` does the fetch, render and stdlib-REST send itself.) Symptom: the agent tries to compose and send an email that already went out, or hunts for data it was told exists.
2. **The cron prompt names a handoff file the script never writes.** (`/tmp/weekly_music_digest.json` was in the prompt and never produced.) When an agent reports `MISSING` for a path the prompt promised, read the script before assuming a failure. Fix the prompt, and document the real contract in the skill.
3. **The prompt or skill names the wrong interpreter for a bundled script** (bare `python3` vs the venv that has the SDK), which can fail loudly or, worse, exit 0 with a stub body.

When you catch any of these, patch the skill to describe what the job ACTUALLY does and mark the older workflow as reference-only, so the next run verifies instead of rebuilding.

### `patch()` creates duplicate lines — a recurring agent behavior pattern
When the agent uses `patch()` to refactor code (replacing function bodies, removing dead code, changing signatures), the new_string often overlaps with lines that already exist nearby. The result is **duplicate lines** — the old version stays AND the new version appears. Observed in at least 3 sessions (Apr 2024, Jul 2025, Jul 2026).

When reviewing sessions, flag any message where the assistant says "the patch created a duplicate" or "duplicate line" or needs a second `patch()` call to remove leftover lines. This is a hard signal of the agent not reading-after-writing. The fix is to document the "read after patch" pattern in relevant skills (especially `systematic-debugging`).

### Memory tool loop on capacity
When memory is at 100% capacity, the agent often retries the same `memory(action='replace')` call with progressively shorter text — 3, 4, 5 times — instead of first removing a stale entry to free space. The tool eventually returns "Memory consolidation failed N times" and the agent gives up. This wastes 5+ tool calls per occurrence. Flag this pattern when reviewing sessions. The fix belongs in the memory-management skill (`mnemosyne-memory-management`), which carries the `memory()` operation shapes and the free-first rule; `hermes-agent` does not document memory operations at all.

A second shape of the same loop: the agent emits an `operations` batch whose first op is malformed (e.g. `{"action": "patch"}` with no `old_text`), the all-or-nothing batch is rejected with `Operation 1 (patch): old_text is required`, and the agent resends the identical batch until the harness fires `repeated_exact_failure_warning`. The usage line returning unchanged at ~99% on every attempt is what distinguishes this from genuine capacity failure. Judge it by whether the error names a field rather than the store size.

## Health Checkup & Audit Insights

When performing system audits or health checks, watch for these common operational patterns:

- **Disk Space Reclaim Targets**:
  - `~/.hermes/backups/.git`: Tracking `.tar.gz` archives in git inflates storage indefinitely (e.g. 7GB `.git` for 900MB archives). `rm -rf ~/.hermes/backups/.git` is safe because tarballs preserve backup history.
  - `~/.hermes/state-snapshots/`: Uncompressed DB copies (4.5GB each) accumulate in `state-snapshots/`. Prune old snapshot folders, keeping 1 at most.
  - `state.db` VACUUM: Deleting old sessions marks SQLite pages as free but doesn't reduce file size. Run VACUUM **offline only** — under a live writer every agent can end up refusing turns (proven 2026-10-09; see the `session-cleanup` skill for the systemd-run offline procedure). Check `PRAGMA freelist_count` first; VACUUM reclaims only free pages.
  - Orphaned cron output: Purge dirs in `~/.hermes/cron/output/` that don't match active job IDs in `jobs.json`.

- **Memory Capacity Management**:
  - When memory files (`MEMORY.md`, `USER.md`) reach ~95%+ capacity, use atomic `memory(operations=[...])` batches to replace/remove stale re-derivable details (CLI commands, API paths, temporary paths) and make room for durable preferences.

- **Cron Scheduling & Delivery**:
  - Distribute cron schedules away from hour boundaries (`:00`) to avoid rate-limit clusters.
  - Ensure jobs created in local TUI sessions that need user visibility specify explicit delivery channels (e.g. `deliver="telegram"`, `deliver="discord"`), as `deliver="origin"` / default in TUI is local-only.

## Skills That Overlap

- `writing-skills` (create skills; its skill-evaluation reference covers evals and benchmarks) — use that for building new skills or running evals. This skill (`skill-friction-detector`) is for detective work on existing skills.
- `hermes-audit` (system-wide audit) — use that for cron job audits, config checks, disk cleanup. Use this skill for skill-specific friction detection.

## References & Methodologies

- `references/skillopt-sleep-methodology.md`: Deep dive into Microsoft's SkillOpt / SkillOpt-Sleep paradigm (trajectory mining, candidate proposal, twin-subagent replay validation, staged write-approval) and its native Hermes architectural mapping.


## Reporting Format

After evaluation, produce a brief report:

```
## Skill Friction Report (Date Range)

### Sessions Checked: N
(Brief list of session IDs or types reviewed)

### Friction Found: N instances
| Session | Skill | Issue | Patched? |
|---------|-------|-------|----------|
| 2026... | skill-name | Description | Yes/No |

### Patches Applied: N
1. `skill-name`: brief description of change
2. ...

### Notable but Not Patched
(environment issues, agent behavior, ambiguous signals)
```

If no friction found: "No skill friction detected in the last N hours."