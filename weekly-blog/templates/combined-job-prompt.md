# Combined-Job Prompt Template (Weekly Blog)

This is the reference prompt for a single cron job that does the **full** weekly-blog pipeline (research + publish) in one run. Replaces the older "two-job split (research + publish)" pattern, which silently broke for 3 weeks in June 2026 because both jobs called `random.choice()` and picked different topics.

## When to use this

- **Default** for any new weekly-blog cron job.
- Use the two-job split only if this combined approach stalls persistently (and if you do, follow the deterministic-topic fix in the SKILL.md pitfalls).

## Cron job configuration

| Field | Value |
|-------|-------|
| `schedule` | `0 10 * * 1,3,5` (MWF 10am ET) — adjust as needed |
| `script` | `weekly_blog_topic_picker.py` (the pre-run script in this skill) |
| `enabled_toolsets` | `["web", "terminal", "file"]` |
| `skills` | `["weekly-blog"]` (attach the skill so the LLM has the full protocol) |
| `deliver` | `discord` (so the user gets a "post is live" notification) or `local` |
| `model` | `xiaomi/mimo-v2.5-pro` (or `hermes-medium` and stronger — never `qwen-3.6-plus`) |
| `repeat` | `forever` (avoid the `repeat: once` trap) |

## The prompt

Copy this verbatim, then substitute the placeholder `{SCRIPT_OUTPUT}` if your cron harness injects the pre-run script output automatically (the standard `cronjob` tool does).

```
[IMPORTANT: You are running as a scheduled cron job. DELIVERY: Your final response will be automatically delivered to the user — do NOT use send_message or try to deliver the output yourself. Just produce your report/output as your final response and the system handles the rest. SILENT: If there is genuinely nothing new to report, respond with exactly "[SILENT]" (nothing else) to suppress delivery. Never combine [SILENT] with content — either report your findings normally, or say [SILENT] and nothing more.]

The pre-run script has selected today's topic and checked whether today's research file exists for it. The script's output is below — read it carefully.

CRITICAL: `execute_code` and `hermes_tools` are NOT available in cron sessions. Use only `terminal`, `file` (read_file), `web_search`, and `web_extract` for all file writes and external commands.

You are doing the FULL weekly-blog pipeline in one run (research + publish, OR publish-only if today's research file already exists). Follow the `weekly-blog` skill protocol exactly — the skill is attached and is the source of truth for prose.sh format, slug derivation, rsync method, and state-file updates.

## Gating
- If "Today's research exists: True" → skip research, go straight to the publish steps below.
- If "Today's research exists: False" → do brief research (2-3 web_searches max, 2 key sources max), save the research file FIRST, THEN publish.

## Pipeline (in order)
1. Research (only if gated to do so): web research on the topic. Write research to `~/Documents/Obsidian Vault/Research/{today}-{slug}.md` via terminal heredoc pattern: `cat > /tmp/save.py << 'PYEOF' ... PYEOF; python3 /tmp/save.py`. The heredoc script is standalone — every import must be inside it (`import os; from datetime import date`).
2. Read the research file with file/read_file.
3. Convert to 500-700 word blog post (see weekly-blog skill for prose.sh format: `# Title` first line, `*May DD, 2026 · Tags: tag1, tag2*` second, `---` dividers, end with `## Why This Matters`, no YAML frontmatter, no Obsidian footer).
4. Run the humanizer pass (load the `humanizer` skill; apply the 29 anti-AI-pattern checklist — ban em-dashes, "it's worth noting", copula avoidance, significance inflation, etc.).
5. Copy post to /tmp/{slug}.md, then `rsync -vr --no-compress --force /tmp/{slug}.md prose.sh:/`.
6. Verify: `sleep 2 && curl -sf https://hermez.prose.sh/{slug}`.
7. Update state files: published_slugs.txt, last_post_title.txt, recent_topics.txt (use terminal `python3 -c` with stdlib `open()` or `tee -a`).

## Critical rules
- Never use `execute_code` for file writes — it cannot import hermes_tools in cron.
- Never fall back to older research files. If today's research file is missing or wrong, fail explicitly.
- If the predicted slug is already a live post on prose.sh, STOP and report the conflict — do not overwrite.
- Report the confirmed live URL. If any step fails, report what failed and where in the pipeline.

## Script Output
```
{SCRIPT_OUTPUT}
```
```

## What changed vs. the broken two-job design

| Aspect | Old (broken) | New (combined) |
|--------|-------------|----------------|
| Number of jobs | 2 (10am + 10:15) | 1 (10am) |
| Pre-run runs per post | 2 (different topic each time) | 1 (same topic) |
| Topic/slug coherence | Lost (re-rolled between jobs) | Guaranteed |
| "Exists" check | `any(.../today-*.md)` — lies | `today-{slug}.md` — specific |
| `[SILENT]` failure mode | Discord-silent (10:15 job delivered) | Cron-silent (`last_status: "ok"`) — same risk, but rarer |
| LLM context windows | 2 (one per job) | 1 (one combined) |
| State file handoff | Required (but absent) | Not needed |

## Variants

- **Skip the humanizer pass** if you trust the model's voice for this topic. Just remove step 4. The pass adds ~30s of latency and ~5% extra tokens.
- **Skip wiki ingestion** (it was already optional per the Pipeline Completion Guarantee). Remove it from the prompt if you don't want it.
- **Shorter research scope** (1 search, 1 source, 300 words) for very short posts. Useful when the topic is well-trodden.
