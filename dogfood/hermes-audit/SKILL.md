---
name: hermes-audit
description: Audit Hermes Agent tools, skills, cron jobs, model routing, config, memory, disk usage, and stale files. Includes periodic full audits and post-upgrade audits (verifying config migration, identifying new defaults, surfacing quiet upgrades). Identifies redundancies, delivery failures, orphaned data, and optimization opportunities.
category: dogfood
---

# Hermes Agent Audit Skill

Periodic review of a Hermes Agent installation to identify redundancies, optimize performance, and ensure the skill/tool ecosystem stays lean and relevant.

## When to Run

- Monthly maintenance
- After installing many new skills
- When agent response time feels slow (large skill list scanning)
- After major config changes (new model, new toolsets)
- When the user asks to review or optimize their setup
- After a major trip or event ends (stale cron jobs, scripts, memory)
- After upgrading Hermes Agent to a new version (config migration, new defaults, quiet upgrades)

## Post-Upgrade Audit Workflow

Distinct from the periodic full audit below. After `hermes update` lands a new version, run this workflow specifically:

1. **Confirm upgrade landed**: `hermes --version` + `hermes doctor` for "Config version up to date"
2. **Diff against pre-update snapshot**: `diff ~/.hermes/state-snapshots/<pre-update>/config.yaml ~/.hermes/config.yaml`
3. **Read release notes** for the relevant categories (defaults changes, tool API changes, removals, provider changes)
4. **Classify each finding** into one of four buckets:
   - **Nothing to do** — your existing config already matches the new default
   - **Decision needed** — new default is restrictive vs your workflow; surface the trade-off
   - **Quiet upgrade** — new feature usable without config changes (e.g., image-to-image in `image_generate`)
   - **Migration required** — old config key deprecated, new key required
5. **Report findings** as a table (existing-value vs new-default vs action) + the decision(s) for the user + quiet upgrades to flag

See `references/post-upgrade-audit.md` for the full procedure, an example v0.17.0 audit, and pitfalls.

## Static Skill Library Audit

A filesystem-level pass over all SKILL.md files — no session history needed. Catches structural problems: malformed frontmatter, missing linked files, broken cross-references, overlapping skills, stale model references, and cron jobs referencing nonexistent skills. Run when asked to "audit the skill ecosystem," "review all skills," or "check skill health."

**Full command playbook:** `references/static-skill-audit.md`

### Quick version (run in order):

1. **Inventory** — count active vs archived, skills by category, skills over 500 lines
2. **Frontmatter integrity** — missing `name:`, missing `description:`, trigger coverage (typically <10%)
3. **Linked files** — skills referencing `scripts/`, `references/`, `templates/` that don't exist or are empty
4. **Broken cross-references** — `related_skills:` arrays referencing archived, renamed, or nonexistent skill names. Common: path-style refs vs name-style, archived names (`mcporter`, `novel-writing`), tool names as skills (`claude-code`, `codex`)
5. **Duplicate/overlapping clusters** — resume, Android project skills, research modes, and Mastodon administration/posting. Read descriptions before recommending merge.
6. **Cron skill references** — parse `jobs.json` for `skills:` entries not matching any active skill name, and jobs with `last_status: "error"` still enabled
7. **Stale product references** — old model names (`gpt-3.5`, `llama-2`), year-specific dates (`2023`), platform mismatches (macOS commands on Linux)

### Pitfalls

- **Don't merge overlapping skills without user confirmation** — posting vs admin, build vs design may be intentionally distinct
- **Skills without triggers are normal** — 90%+ have none; only flag high-use skills that would benefit from triggers
- **`related_skills` mismatches are cosmetic** — they don't break anything at runtime, but they indicate naming drift

## Audit Process

For full-system assessments that include remediation, load `references/full-audit-remediation.md`. It defines safe-vs-destructive action boundaries, source-of-truth verification, storage and backup traps, and the preferred decision-oriented report shape.

For retiring projects, merging overlapping skill clusters, or refactoring oversized skills, load `references/skill-library-consolidation.md`. It covers artifact-wide retirement, preserve-before-delete consolidation, semantic progressive-disclosure splits, and final verification.

### 1. Gather Current State

Use the Hermes CLI commands:
- `hermes skills list` — skills inventory
- `hermes tools list` — enabled tools
- `hermes cron list` — active cron jobs
- `hermes config check` — env vars and config status
- `hermes doctor` — system diagnostics
- `hermes status` — platform connections and job counts

Cross-reference config values against env vars and the honcho config file.

### 2. Skill Audit (the biggest optimization target)

Check for these categories of bloat:

**Duplicate skills** (same function, different names):
- Read both SKILL.md files fully to understand the difference
- If one is a meta/template and the other is working code, keep the working one
- If they complement each other, merge unique content into one and delete the other
- Common pattern: `foo` (working) vs `foo-automation` (template/guide)

**Unused category clusters**:
- MLOps skills (25+ builtins) — only useful during active ML work
- Gaming skills — only if the user plays those games
- Red-teaming skills — niche, rarely used day-to-day
- These don't cost API tokens but inflate the skill scan list every turn

**Redundant skills** (overlap with built-in tools or other skills):
- `duckduckgo-search` when `kagi` skill + web toolset are available
- Skills that wrap a single tool that's already in the toolset

### 3. Merge/Delete Workflow

When merging duplicate skills:
1. Read both SKILL.md files completely
2. Identify the "keeper" (usually the more comprehensive or actively-used one)
3. Extract unique sections from the one being removed
4. Insert unique content into the keeper at the appropriate location
5. Write the merged skill
6. Delete the redundant skill directory (`rm -rf ~/.hermes/skills/<name>`)
7. Verify with `hermes skills list | grep <name>` and directory check

### 4. Cron Job Audit

Check for:
- **Clustering**: Many jobs in the same hour (API rate limits)
- **Stale jobs**: Monitoring for events that already happened (tour dates, trip dates passed)
- **Delivery target issues**: Jobs with `deliver: local` (user never sees results)
- **Duplicate schedules**: Two jobs doing the same thing at different times
- **Delivery failures**: Look for `⚠ Delivery failed` warnings in `hermes cron list` output
- **Orphaned output dirs**: Dirs in `~/.hermes/cron/output/` not matching any active job ID

### 5. Model Routing Audit

Review in config.yaml:
- Default model: appropriate for daily use?
- Vision model: handles image analysis well?
- Compression/summary model: efficient and capable?
- Delegation model: strong enough for subagent tasks?
- Smart routing: worth enabling for cost savings?

**Auxiliary model key/provider mismatch** (common silent failure):

For each auxiliary task (`vision`, `web_extract`, `compression`, `session_search`), verify that the `api_key` matches the `provider`:
- `provider: openrouter` → key must start with `sk-or-v1-`
- `provider: nous` → key starts with `tp-` (Nous Portal token)
- `provider: anthropic` → key starts with `sk-ant-`
- `provider: google` → key is a Google API key

A `tp-...` (Nous Portal) token set as `api_key` for `provider: openrouter` will produce `401 Missing Authentication header` on every vision call. This happens silently — the user only notices when `vision_analyze` fails or images in the conversation go undescribed.

**Pitfall — auxiliary router does NOT fall through to env vars**: Unlike the main model config, clearing `auxiliary.<task>.api_key` and `auxiliary.<task>.base_url` to empty strings does NOT cause the auxiliary router to pick up `OPENROUTER_API_KEY` from `.env`. It errors with `No LLM provider configured for task=<task> provider=openrouter`. You must explicitly set the `api_key` field to the actual key value.

See `references/auxiliary-model-troubleshooting.md` for the full diagnostic and fix procedure.

### 6. Tool Audit

Quick check:
- Are disabled toolsets intentionally disabled? (moa, homeassistant, rl)
- MCP servers: are they connected and tools enabled?
- Any toolsets missing that should be enabled?

### 7. Credential Pool Audit

Run `hermes auth list` to see all pools, then spot-check specific providers with `hermes auth list <provider>`.

Check for:
- **Missing rotation strategy**: `credential_pool_strategies` in config.yaml should have an entry for each provider with 2+ credentials. If it's `{}`, set one: `hermes config set credential_pool_strategies.<provider> round_robin`. This can get wiped during config corruption/restore — always verify after config restores.
- **Duplicate keys**: `hermes auth list` shows masked keys. To detect duplicates, compare key prefixes in `~/.hermes/auth.json` under `credential_pool.<provider>`. Look for identical `access_token` values with different labels. Remove with `hermes auth remove <provider> <index>` (1-indexed).
- **Exhausted credentials**: Check `last_status` and `last_error_code` fields in auth.json. A credential stuck in 429/exhausted state may need `hermes auth reset <provider>`.

### 8. Config Audit

Run `hermes doctor` and `hermes config check` first. Then inspect config for:

- **Empty values that should be set**: `timezone` (should match user location), `model` (if relying on env, fine)
- **Mismatched settings**: `discord.auto_thread` vs user preference, `honcho: {}` when honcho is actually in use
- **Stale references**: PIDs, one-time setup values, paths that no longer exist
- **Delivery mismatches**: `deliver: email` on jobs that lack EMAIL_ADDRESS or agentmail skill attached

Compare config values against what's actually in the env vars and honcho config.

### 9. Memory Audit

Review MEMORY.md and USER.md for:

- **Stale trip/event entries**: Past trips with "departure day" status, countdowns, in-progress markers
- **Ephemeral values**: PIDs, temporary file paths, one-time setup artifacts
- **Duplicated info**: Facts that appear in both MEMORY.md and USER.md
- **Expired context**: Anything time-sensitive that's no longer relevant

**Classification heuristic — re-derivable vs durable:**

For each entry, ask: "Is this re-derivable from filesystem, skill, or a single CLI command?"

- **YES → drop it.** Hostnames, version pins, model names, API key locations, systemd unit names, build commands. Cost of re-deriving is one grep or one `hermes config get`. Spend memory budget on facts that prevent mistakes, not facts you can look up.
- **NO, but it's a workflow guardrail → keep it.** Rules that aren't visible anywhere else (e.g., "blog posts must never mention X", "uses Y not Z for this one workflow", "editing process is N-pass hands-off"). These encode how to do work, not facts.
- **NO, and it's a stable user preference → keep it.** Communication style, family, location, platform preferences.
- **MIXED → trim it.** Keep the pointer (project path, skill name, doc reference), drop the operational detail (build commands, version numbers).

Use the `memory` tool to remove or replace stale entries. Prefer removing over replacing with "completed" notes unless the fact has ongoing reference value.

**Atomic batch operations (v0.17.0+):** The `memory` tool now accepts an `operations` array that applies multiple add/replace/remove edits atomically against the final char budget. A single call can free space and add new entries — even when an add alone would overflow. Use this for any non-trivial memory hygiene pass. Format: `memory(operations=[{action: "remove", old_text: "..."}, {action: "add", content: "..."}, ...])`.

### 10. Disk and Stale Files Audit

Check overall usage:
- `du -sh ~/.hermes/` and `du -sh ~/.hermes/*/` for breakdown
- `ls -lt ~/.hermes/backups/` for backup count and age
- `find ~/.hermes/sessions/ -name "*.jsonl" -mtime +30` for old sessions

For orphaned cron output, parse `~/.hermes/cron/jobs.json` (format: `{"jobs": [...], "updated_at": ...}`, job IDs in `id` field) and compare against dirs in `~/.hermes/cron/output/`. Remove dirs not matching any active job.

Check for:
- **Orphaned cron output dirs**: safe to delete. Old high-frequency jobs can accumulate thousands of tiny files — check `du -sh` on each dir.
- **Trip-specific scripts**: flight_monitor.py, maui_weather.py, etc. — safe to remove after trip
- **Setup artifacts**: one-time setup scripts, README files, test scripts left in scripts/
- **Oversized backups**: more than 7 days, individual files much larger than expected

### 11. Cron Delivery Audit

Check `hermes cron list` output for `⚠ Delivery failed` warnings. Note that `last_delivery_error` fields persist in `jobs.json` and may show stale warnings from previous configs — they clear on the next successful run.

Common causes:

- **`deliver=email` without a platform email channel**: The cron scheduler's `deliver=email` expects a platform email delivery channel (like a configured SMTP gateway), not just an EMAIL_ADDRESS env var. If the agent sends email itself via AgentMail inside its prompt, use **`deliver=local`** instead and attach the `agentmail` skill to the job.
- `deliver=telegram` without TELEGRAM_BOT_TOKEN or TELEGRAM_ALLOWED_USERS
- `deliver=local` — user never sees results (intentional for daemon-style jobs, but confirm)

Fix by updating the job's delivery target or attaching the required skill.

## Status Page Maintenance

If a published status page exists (e.g. a here.now site listing skills, cron jobs, and infrastructure), include it in the audit. The pattern applies to any live dashboard that reflects system state.

### Workflow

1. **Find the published page**: Check for `.herenow/state.json` in project directories (e.g. `~/hermes-agent-overview/.herenow/state.json`) to get the slug. Also check memory for URLs.
2. **Gather current state**: Use `hermes skills list` and `hermes cron list` (as above). Get exact counts.
3. **Fetch published page**: Use `web_extract` on the URL to see what's currently displayed.
4. **Compare**: Note discrepancies in skill count, cron job count, job names, schedules, and delivery targets.
5. **Rebuild if stale**: Generate updated HTML using data-driven approach (build data structures, then generate HTML from them — don't hand-edit the markup).
6. **Republish**: Use `here-now` skill with `--slug {existing-slug}` to update in place.

### Pitfalls

- **`execute_code` doesn't share state across calls.** Variables from one `execute_code` block are not available in the next. Either gather all data via terminal commands first, then pass to a single `execute_code` call, or do everything in one script block.
- **One-shot cron jobs** (e.g. reminders with `repeat: once`) appear in `hermes cron list` but shouldn't be displayed on a permanent status page — they're ephemeral. Filter them out when rebuilding.
- **Fuzzy match cron job names** when comparing page to live state — display names may differ slightly from registry names (e.g. "Weekly Job Digest" vs "Weekly Remote Senior Tech Support Jobs Digest"). Use `SequenceMatcher` ratio > 0.55 or word-level overlap ≥ 60%.
- **Don't count skills via filesystem walk** — it picks up backups and unregistered skills. Use `hermes skills list` and parse the summary line.
- The `hermes_page_check.py` script at `~/.hermes/scripts/` is a reusable template for automated page accuracy checking — it fetches the live page, extracts metrics with regex, compares to CLI output, and outputs JSON diff. Reference it for any similar maintenance page.

### Reusable Page-Check Script Pattern

For any published status page, create a companion check script:

```python
# 1. Fetch live page HTML with urllib (not web_extract — script runs before agent tools)
# 2. Parse displayed metrics with regex (hero stats, table rows, category counts)
# 3. Get actual state via subprocess (hermes skills list, hermes cron list)
# 4. Fuzzy-match names to find genuinely new/removed items
# 5. Output JSON: {"needs_update": bool, "discrepancies": [...]}
```

Wire it into a cron job with a pre-run script so the agent only regenerates when drift is detected.

## Deprecating a Project-Specific Skill Cluster

When a project is being retired (e.g., a fork that's no longer maintained), the audit needs to cover more than just deleting skill directories. Artifacts spread across at least 8 surfaces:

1. **Skill directories** — remove project-specific skills that are no longer active. They may already be gone from disk but still cached in `.usage.json` and `skill_view`.
2. **`.usage.json`** — stale entries for removed skills. Purge them so `skills_list` doesn't report phantom skills.
3. **Cross-references in surviving skills** — other skills that mention the project by name in descriptions, Known Projects tables, pitfall examples, or autodetection logic. These need targeted edits, not deletion.
4. **Reference files** — session-specific knowledge files under other skills' `references/` dirs (e.g., `codesight-android-results.md` under `ai-context-generation`). Some are project-specific (delete), some are generic techniques captured from the project (keep and generalize the name/context).
5. **Memory** — `MEMORY.md` often has a project entry with build paths, versions, skill pointers. Delete the line.
6. **State files** — `~/.hermes/state/` may have project-specific indexes or bookmarks.
7. **Checkpoints** — `~/.hermes/checkpoints/store/projects/` has workdir checkpoints keyed by path.
8. **Project directory + GitHub repo** — `~/projects/<name>/` and the remote. These need user confirmation before deletion.

**Distinguish generic knowledge from project-specific knowledge.** Preserve reusable protocol, architecture, or build knowledge; remove references and worked examples tied only to an abandoned project.

**Generic content to preserve in surviving skills:**
- Fork procedures (applicable to any fork of the same upstream)
- Platform/API quirks (Mastodon 4.6 API, OkHttp param order)
- Framework internals (appkit decompilation)
- Reusable UI and Android architecture patterns

**Report shape for project retirement audits:**
Present as a table with columns: Artifact | Location | Action (DELETE/EDIT/KEEP) | Rationale. Group by action category. Call out the generic-vs-project-specific distinction explicitly for borderline cases.

## Output Format

Present findings as:
1. **Delete recommendations** with brief justification
2. **Merge recommendations** identifying keeper + content to fold in
3. **Optimization suggestions** (cron spacing, model routing, tool toggles)
4. **Keep as-is** confirmation for well-tuned areas
5. **Project retirement checklist** (when applicable) — the 8-surface artifact sweep above

Ask user for confirmation before making changes.

## Pitfalls

- Don't delete skills that are referenced by active cron jobs (check `skills` and `skill` fields in jobs.json)
- Don't assume a skill is unused just because it's niche — ask the user
- Some "template" skills were created during learning sessions and may have sentimental value
- Always verify skill deletion actually removed the directory (rm -rf can fail silently in some environments)
- When merging skills, preserve the `---` YAML frontmatter of the keeper skill
- `jobs.json` format is `{"jobs": [...], "updated_at": ...}`, not a flat list — job IDs are in `id` field, not `job_id`
- **Cron state can drift across three sources** — `hermes cron list`, `~/.hermes/cron/jobs.json` (the source of truth), and Hindsight memory can all disagree. Before trusting any one source: parse `jobs.json` directly with Python, then compare against the CLI list. Especially when a user reports "I thought I had X job" or Hindsight says a job exists — verify with `python3 -c "import json; print([j['name'] for j in json.load(open('~/.hermes/cron/jobs.json'))['jobs']])"`. Hindsight is the most likely to be stale (it's a memory of past sessions, not live state).
- Cron `deliver=email` fails because the scheduler expects a platform email delivery channel, not just an EMAIL_ADDRESS env var. If the agent sends email itself via AgentMail in its prompt, use `deliver=local` and attach the `agentmail` skill to the job instead
- When removing memory entries with `memory` tool, `replace` requires a non-empty `content` param — use `remove` to delete, then `add` to recreate. (Pre-v0.17.0; v0.17.0+ atomic batch operations obsolete this dance for multi-entry edits — use the `operations` array instead)
- `credential_pool_strategies` in config.yaml can silently reset to `{}` after config corruption/restore operations. Always verify it after restoring config from backup. The credentials in auth.json survive, but the rotation strategy does not.
- When auditing Hermes Agent itself (release notes, config migration, default changes), load the `hermes-agent` skill first via `skill_view(name='hermes-agent')` — it has authoritative CLI commands and config patterns. The release notes describe the change; the skill describes how to operate on your config. Skipping it means guessing at CLI flags and missing established workflows.