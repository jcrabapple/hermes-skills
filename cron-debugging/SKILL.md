---
name: cron-debugging
description: Systematic approach to diagnosing and fixing Hermes Agent cron job issues including skill references, credentials, environment, and tool availability
category: productivity
---

# Hermes Agent Cron Job Debugging Skill

A systematic approach to diagnosing and resolving common issues with Hermes Agent cron jobs including invalid skill references, credential/environment problems, configuration errors, and tool availability issues.

## When to Use This Skill

Use this skill when:
- Cron jobs are failing or showing errors in their output
- You suspect issues with skill references, credentials, or environment loading
- You need to perform a health check on the cron system
- Cron jobs show authentication errors, timeouts, or "skill not found" messages
- You want to validate that the cron environment is properly configured

## Step-by-Step Debugging Process

### 1. List and Examine All Cron Jobs
```bash
# Get overview of all cron jobs
hermes cron list

# Get detailed JSON output for programmatic analysis
hermes cron list --json

# Check specific job definition (there is no 'hermes cron job' subcommand)
# Use jq to inspect a specific job from jobs.json:
cat ~/.hermes/cron/jobs.json | jq '.jobs[] | select(.id == "<job_id>")'
cat ~/.hermes/cron/jobs.json | jq '.jobs[] | select(.id == "<job_id>") | {name, skills, skill, last_status, deliver}'
```

### 2. Run Full Environment Audit
```bash
# Run hermes doctor for comprehensive diagnostics
hermes doctor

# Check hermes status for API key and provider status
hermes status

# Check .env keys (names only, not values)
grep -o '^[A-Z_]*=' ~/.hermes/.env | sort
```

### 3. Validate Environment and Credentials
```bash
# Check that .env file exists and contains expected keys
ls -la ~/.hermes/.env
grep -c 'API_KEY\|TOKEN\|SECRET' ~/.hermes/.env

# Verify cron scheduler loads environment
grep -A5 -B5 'load_dotenv' ~/.hermes/hermes-agent/cron/scheduler.py

# Test loading a specific credential
source ~/.hermes/.env && echo "AGENTMAIL_API_KEY=${AGENTMAIL_API_KEY:0:8}..."
```

### 4. Validate Each API Key Independently
**Critical**: `hermes status` showing a key as "set" doesn't mean it works. Always test connectivity.

```bash
# AgentMail (correct base: NO /v1/ prefix!)
source ~/.hermes/.env && curl -s -w '\nHTTP:%{http_code}' \
  -H "Authorization: Bearer $AGENTMAIL_API_KEY" \
  https://api.agentmail.to/inboxes

# AgentMail via SDK (Python)
python3 -c "
from agentmail import AgentMail
client = AgentMail(api_key='***')
print(client.inboxes.list())
"

# Anthropic
source ~/.hermes/.env && curl -s -w '\nHTTP:%{http_code}' \
  'https://api.anthropic.com/v1/messages' \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "content-type: application/json" \
  -d '{"model":"claude-sonnet-4-20250514","max_tokens":5,"messages":[{"role":"user","content":"hi"}]}'

# Generic OpenAI-compatible endpoint (e.g., nano-gpt)
source ~/.hermes/.env && curl -s -w '\nHTTP:%{http_code}' \
  'https://YOUR_ENDPOINT/api/v1/chat/completions' \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ***" \
  -d '{"model":"your-model","messages":[{"role":"user","content":"Say OK"}],"max_tokens":5}'
```

### 5. Check Configuration Files
```bash
# Validate config.yaml parses correctly
python3 -c "import yaml; yaml.safe_load(open('~/.hermes/config.yaml')); print('Config OK')"

# Check for recent config parse errors in logs
grep 'config.yaml' ~/.hermes/logs/errors.log | tail -5
```

### 6. Validate Skill References
```bash
# Check if skills referenced in jobs actually exist
# First get skills used by jobs
cat ~/.hermes/cron/jobs.json | jq -r '.jobs[] | select(.skills | length > 0) | "\(.name): \(.skills)"'

# Then verify each skill exists
for skill in $(cat ~/.hermes/cron/jobs.json | jq -r '.jobs[].skills[]?' 2>/dev/null | sort -u); do
  if [ -f "$HOME/.hermes/skills/$skill/SKILL.md" ]; then
    echo "✓ Skill $skill exists"
  else
    echo "✗ Skill $skill MISSING"
  fi
done
```

### 7. Check for Toolset vs Skill Confusion
```bash
# Common issue: mistaking toolsets for skills
# Check if referenced items are actually skills or toolsets
for item in $(cat ~/.hermes/cron/jobs.json | jq -r '.jobs[].skill, .jobs[].skills[]?' 2>/dev/null | sort -u); do
  if [ -f "$HOME/.hermes/skills/$item/SKILL.md" ]; then
    echo "✓ $item is a valid skill"
  elif [ -d "$HOME/.hermes/skills/$item" ] && [ ! -f "$HOME/.hermes/skills/$item/SKILL.md" ]; then
    echo "⚠ $item is a directory but not a skill (check for subskills)"
    ls -la "$HOME/.hermes/skills/$item"
  else
    echo "✗ $item not found as skill"
  fi
done
```

### 8. Test Individual Cron Jobs
```bash
# Run a specific job to see current status.
# WARNING: `hermes cron run` executes the job SYNCHRONOUSLY in the foreground —
# it blocks until the whole agent run finishes. Call it from a background
# terminal with notify; a foreground timeout while it runs registers a run in
# `unknown` state ("owner exited before a durable terminal state"), so one
# invocation can show as two runs. Verify with `hermes cron runs <job_id>`.
hermes cron run <job_id>

# Check the output
find ~/.hermes/cron/output/<job_id> -name '*.md' -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2- | xargs cat

# Look for error patterns in output
find ~/.hermes/cron/output/<job_id> -name '*.md' -exec grep -l 'error\|Error\|ERROR\|fail\|Fail\|FAIL\|Unauthorized\|timeout\|not found' {} \;
```

## Verification Steps
```bash
# Set up regular health checks
# Add to crontab or use Hermes cron itself

# Daily cron health check
hermes cron create   --name "Cron System Health Check"   --schedule "0 8 * * *"   --deliver "email"   --prompt "Run cron debugging skill and report any issues found"   --skill cron-debugging

# Or create a monitoring job that runs the debug process
```

### 11. Recovery Procedures

#### If a job fails due to missing skill:
1. Identify missing skill from job output or logs
2. Check if skill exists elsewhere (typo?)  
3. Create missing skill or remove incorrect reference
4. Re-run job to verify fix

#### If a job fails due to auth/credentials:
1. Verify credential exists in .env
2. Test credential with service API via curl and/or SDK (see Step 4 above)
3. Regenerate/expire credential if needed
4. Update `~/.hermes/.env` with new key
5. Restart gateway: `systemctl --user restart hermes-gateway`
6. Re-run job: `hermes cron run <job_id>`

#### If a job fails due to Python import errors (e.g., Python version mismatch):
1. Check the Python version required by the failing library. The Hermes cron environment usually defaults to Python 3.11, but some libraries might require 3.12+.
2. **Solution 1 (Recommended – for version conflicts)**: Create a bash wrapper script (`.sh`) that explicitly calls the Python script with a specific Python interpreter (e.g., `python3.14`) and uses `infisical run` to inject required secrets. This ensures the correct Python version and environment are used.
   ```bash
   #!/usr/bin/env bash
   set -euo pipefail

   exec infisical run \
     --projectId "${INFISICAL_PROJECT_ID:-your-project-id}" \
     --env dev -- \
     python3.14 "$(dirname "$0")/your_script.py"
   ```
   Update the cron job's `script` field to point to this new `.sh` wrapper.
3. **Solution 2 (General import errors)**: If not a version conflict, clear bytecode cache: `find ~/.hermes/hermes-agent -name '*.pyc' -delete`
4. Remove __pycache__: `find ~/.hermes/hermes-agent -name '__pycache__' -exec rm -rf {} +`
5. Restart gateway (if applicable): `systemctl --user restart hermes-gateway`
6. Re-run job to verify

#### If a job fails due to config errors:
1. Fix YAML syntax in config.yaml
2. Verify config parses correctly
3. Restart affected services if needed
4. Monitor logs for recurrence

### 12. Check Specific Job Health (Targeted Diagnosis)

When the user asks "is job X working?" or "check on job Y for errors overnight":

1. **List all jobs** to confirm the target exists and read `last_status`, `last_run_at`, `last_delivery_error`:
   ```python
   cronjob(action="list")
   ```

2. **Search session history** for prior context on this job — previous fixes, known issues, root causes:
   ```python
   session_search(query="<job_name> OR <job_id> error", limit=5)
   ```

3. **Grep errors.log** for the specific job ID, filtered to the time window of interest:
   ```bash
   grep "YYYY-MM-DD" ~/.hermes/logs/errors.log | grep "<job_id>" | tail -20
   ```

4. **Check recent output files** — list by modification time, then read the tail of the most recent file to confirm it completed (look for `## Response` or `[SILENT]`):
   ```bash
   ls -lt ~/.hermes/cron/output/<job_id>/ | head -5
   # Then read the end of the most recent .md file
   ```

5. **Cross-reference**: If errors.log shows failures but `last_status: "ok"` with a later timestamp, the job recovered. If errors.log shows no new errors but `last_status` is stale, the job may be stuck.

**Key pitfall:** `last_status: "ok"` on the cron list can be misleading — it only means the last run didn't throw an exception. Always check the actual output content and errors.log for the full picture.

### 13. Cron Script Timeout Configuration

**Symptom:** Pre-run scripts fail with `Script timed out after 120s` — the default timeout.

**Root cause:** The cron system's default script timeout is 120 seconds. Scripts that do significant work (backups, API fetching, data processing) often need more.

**Fix:** Three options, checked in order by `_get_script_timeout()` in `scheduler.py`:

1. **Config (recommended):** Set `script_timeout_seconds` in `~/.hermes/config.yaml`:
   ```yaml
   cron:
     script_timeout_seconds: 600
   ```
   This is a global setting — affects all cron pre-run scripts. 600s (10 min) works well for backups.

2. **Environment variable:** `HERMES_CRON_SCRIPT_TIMEOUT=600` — useful for testing or per-process overrides.

3. **Module-level patch:** Set `_SCRIPT_TIMEOUT` in `scheduler.py` — not recommended (gets overwritten on updates).

**Note:** Per-job script timeout is NOT supported — it's global only. If different scripts need different timeouts, set the config to the maximum needed.

### 13a. Rate-Limited API Pipelines — Time Budget + Pagination Reduction

**SYMPTOM:** A script hits GitHub's API rate limit and times out at the outer subprocess timeout (e.g., 300s). The script makes dozens of paginated API calls — each throttled by a slow-rate limit (GitHub Search = 30 req/min) — and the math simply doesn't fit.

**Example from session (2026-07-08):** GitRadar daily discovery pipeline ran 19 query templates × 10 pages each = up to 190 API calls × 2s throttle = 6+ minutes. The 300s subprocess timeout killed it before scoring could run.

**DIAGNOSIS:**
```bash
# Manually run the script with `time` to confirm the timing
time python3 /path/to/script.py
# If real time > subprocess timeout, that's the bug
```

Check current rate limit headroom to rule out quota issues:
```bash
gh api rate_limit | python3 -c "import json,sys; d=json.load(sys.stdin)['resources']['search']; print(f'remaining={d[\"remaining\"]}/{d[\"limit\"]} reset={d[\"reset\"]}')"
```
If remaining is low, that's the rate limit causing slowness — not a timeout bug. Wait for reset and retry.

**FIX — three knobs, in order of safety:**

1. **Reduce pagination for the light-weight mode.** Daily discovery doesn't need to scan every page; weekly full re-scan does. Use `MAX_PAGES = 10` (heavy) and `DAILY_PAGES = 2` (light). Daily mode catches new finds quickly.

2. **Add an internal time budget** that the script checks between calls. When budget is exhausted, gracefully exit early with whatever data was collected — don't let the outer timeout kill it mid-output.
   ```python
   _start = time.time()
   TIME_BUDGET = 180  # 3 min — leave headroom under the 600s subprocess timeout
   for query in queries:
       if time.time() - _start > TIME_BUDGET:
           print(f"TIME_BUDGET exhausted after {len(results)} results", file=sys.stderr)
           break
       data = call_api(query)
   ```

3. **Bump the subprocess timeout as a safety net** (NOT the primary fix — a timeout-killed run produces zero output, a time-budget-exhausted run produces a partial result with stale-data warning).

**DON'T just increase timeout from 300→600** thinking that solves it. If the underlying pagination isn't reduced, the script will still hit the new timeout — you've just kicked the can. The pagination reduction is the real fix; the timeout bump is defense in depth.

**VERIFICATION:** Run the script manually with `time` before re-deploying. Should complete in <50% of the subprocess timeout.

### 14. `custom.` Dot-Prefix Provider Resolution Bug

- **Symptom**: Cron jobs fail with `RuntimeError: Unknown provider 'custom.nanogpt'` or `custom.someprovider`, despite those providers being defined in `config.yaml` under `custom_providers:` and `providers:`.
- **Detection**: `errors.log` shows `resolve_provider_client: unknown provider 'custom.nanogpt'` followed by `Fallback to custom.nanogpt failed: provider not configured`.
- **Root cause**: Provider names stored as `custom.NanoGPT` (dot format) get normalized to `custom.nanogpt`, but the resolution code in `runtime_provider.py` only matches against `{ep_name, name_norm, f"custom:{name_norm}"}` — i.e., `custom:nanogpt` (colon format). The dot-based `custom.` prefix is unsupported.
- **Scope**: This is a system-wide bug — check how many jobs use the dot format:
  ```bash
  cat ~/.hermes/cron/jobs.json | jq -r '.jobs[] | select(.provider | test("custom\\.")) | "\(.id) \(.name) provider=\(.provider)"'
  ```
- **Fix options** (pick one):
  1. **Per-job fix**: Update each job's `provider` to use the bare config key name (e.g., `NanoGPT` instead of `custom.NanoGPT`):
     ```python
     cronjob(action="update", job_id="...", model={"model": "...", "provider": "NanoGPT"})
     ```
  2. **System fix**: Patch `runtime_provider.py` to also check the dot-format prefix.
- **Related**: Jobs using custom providers need `provider: "ProviderName"` (bare config key). Jobs that only need scripts (no tool calls) can switch to `gemini-flash-lite-latest` on Google as a cheaper alternative.

### 14. Deprecated/Invalid Model ID Causing Runaway Cron Loops

**SYMPTOM:** A cron job with a per-job model configured (e.g. `model: "mistral-small-latest"`) starts failing every ~2 minutes with:

```
Non-retryable client error: Error code: 400 - 'mistral-small-latest is not a valid model ID'
```

Despite being "non-retryable," the cron scheduler's ticker (~60s interval) re-triggers the job on schedule, creating a tight loop of failed API calls, wasted quota, and rapidly growing `errors.log`.

**ROOT CAUSE:** The model provider (OpenRouter, Anthropic, etc.) deprecated or renamed the model ID. The per-job `model` and `provider` fields are pinned at job creation time and don't auto-update.

**RECOVERY:**
1. **Pause immediately** to stop quota bleeding:
   ```python
   cronjob(action="pause", job_id="JOB_ID")
   ```

2. **Find a valid replacement model** — query the provider's model list:
   ```bash
   # OpenRouter
   curl -s https://openrouter.ai/api/v1/models | python3 -c "
   import json, sys
   data = json.load(sys.stdin)
   models = [m for m in data.get('data', []) if 'mistral' in m.get('id','').lower()]
   for m in sorted(models, key=lambda x: x['id']):
       print(m['id'])
   "
   ```

3. **Update the job** with the new model ID. **PITFALL (verified 2026-08-10):** the `cronjob` tool does NOT accept `model=`/`provider=` parameters — it returns `{"error": "No updates provided."}` and silently drops unknown params. Passing a stray param like `prompt="provider=openrouter"` **overwrites the job's real prompt** with that junk text. The only reliable way to pin/change a job's model is to edit `~/.hermes/cron/jobs.json` directly:
   ```python
   python3 - <<'EOF'
   import json
   path = "~.hermes/cron/jobs.json"
   with open(path) as f: data = json.load(f)
   job = next(j for j in data["jobs"] if j["id"] == "JOB_ID")
   job["model"] = "mistralai/mistral-small-3.2-24b-instruct"
   job["provider"] = "openrouter"
   job["model_snapshot"] = job["model"]      # update snapshots too, or drift guard trips again
   job["provider_snapshot"] = job["provider"]
   with open(path, "w") as f: json.dump(data, f, indent=2)
   EOF
   ```
   Then `cronjob(action="run", job_id="JOB_ID")` to verify. If you accidentally clobber a job's prompt with a stray param, restore it from the `prompt` field captured in `cronjob(action="list")` output or from this skill's jobs.json backup pattern.

4. **Resume** the job:
   ```python
   cronjob(action="resume", job_id="JOB_ID")
   ```

**Common deprecated model IDs to watch for:**
- `mistral-small-latest` → `mistralai/mistral-small-3.2-24b-instruct` (or similar)
- Provider aliased names (e.g. `openrouter` provider requires full `mistralai/` prefix)

**PREVENTION:** Always pin `model` and `provider` on every cron job. While unpinned jobs (`model: null`) auto-update when the session default changes, they also inherit *whatever* model is currently set as the default — including models that produce output in unexpected languages or have drifted from the original global config (leading to "global inference config drifted" errors). See section 32 below for a real-world case where unpinned jobs inherited a Chinese LLM (glm-5.2) and delivered Chinese output to an English-speaking user.

### 15. The Tool-Name-As-Skill Bug — Most Common Cron Failure Pattern

**SYMPTOM:** Job output shows `"⚠️ Skill(s) not found and skipped: web_search"` (or `browser_navigate`, `send_message`, etc.), followed by `[SILENT]`. The job appears to succeed (no error) but delivers nothing.

**ROOT CAUSE:** A cron job was created with tool names in the `skill` and/or `skills` fields. The cron runner attempts to load skill files by those names — but tools like `web_search`, `browser_navigate`, `browser_snapshot`, `send_message` are NOT skill files. The runner fails to find them, skips them, and the job runs with no tools available → silently produces nothing.

**Tools commonly mistaken for skills (NOT skills — do NOT put in skill/skills fields):**
- `web_search` — tool, not a skill
- `web_extract` — tool, not a skill
- `browser_navigate` — tool, not a skill
- `browser_snapshot` — tool, not a skill
- `send_message` — tool, not a skill

**Tools actually available in cron sessions:** `web_search`, `web_extract`, `terminal`, `execute_code`, `delegate_task` (verify by testing — may vary by configuration).

**The `update` action is unreliable** — it may report success but not actually persist skill/prompt changes. The only reliable fix is delete-and-recreate:

1. **Delete** the broken job: `cronjob action=remove job_id=BAD_ID`
2. **Recreate** with:
   - `skill: null`
   - `skills: []`
   - Prompt rewritten to use tools directly (not reference them as skills)
   - Explicit tool instructions in prompt (e.g., "Use web_search to find...", "Use web_extract to fetch the URL...")
3. **Test** with `cronjob action=run job_id=NEW_ID`

**`update` action status:** In practice, `cronjob action=update` has been observed to work correctly for skill and skills field changes. The delete+recreate pattern remains a valid fallback if `update` reports success but changes don't persist.

**Related:** This is the same class of bug as section 15 (where `update` doesn't persist skill/prompt changes reliably) — the `update` action has a limited field set it actually writes. When a field doesn't update, fall back to direct `jobs.json` editing rather than retrying the tool call. For model/provider specifically, see section 18a.

### 16. Date Hallucination in Cron Output — LLM Writes Wrong Year

**SYMPTOM:** A cron job that generates time-sensitive content (news digests, weekly summaries, dated reports) produces output with the wrong year — e.g., "July 9-11, 2025" when the current year is 2026. Job status is `ok` with no errors, but the output looks a year (or more) stale.

**ROOT CAUSE:** The cron prompt tells the LLM to cover "the last 48-72 hours" or "recent news" but never anchors the current date. The LLM has no reliable internal clock — without an explicit `{run_date}` in the prompt, it defaults to guessing the year, often getting it wrong. Additionally, web search results may return stale content from prior years without explicit year filters.

**DETECTION:**
```bash
# Check the subject line or header of recent output
tail -20 ~/.hermes/cron/output/<job_id>/$(ls -t ~/.hermes/cron/output/<job_id>/ | head -1)
# Look for wrong year patterns
grep -l "2025" ~/.hermes/cron/output/<job_id>/*.md
```

**FIX — prompt-level date anchoring:**
1. Add `{run_date}` to the cron prompt — the scheduler expands it to the actual run date:
   ```
   The current date is {run_date}. The year is 2026.
   Your subject line MUST use the correct year.
   ```
2. Add explicit year reminders throughout the prompt:
   ```
   Triple-check the year: it is 2026, NOT 2025.
   If you write 2025, you have failed the task.
   ```
3. Include year filters in all search queries:
   ```
   fusion_query.py "... search with explicit '2026' filters. If results return stories from the wrong year, discard them."
   ```
4. Anchor the output format with the year hardcoded:
   ```
   # Tech News Digest — [Month Day-Day, 2026]
   ```

**FIX — dual-delivery anti-pattern:** If the prompt instructs the LLM to send via AgentMail (or any SDK) AND the cron job has `deliver: local/telegram`, the LLM will create its own delivery path that bypasses the cron delivery config. Remove SDK delivery instructions from the prompt and let the system handle delivery. Update the job's `deliver` to the actual target (e.g., `telegram`).

**PREVENTION:** Every cron job doing date-relative work MUST include `{run_date}` in its prompt. This is not optional — LLMs do not know what day it is. The `{run_date}` template is the only reliable date source in a cron session.

### 17. Web Backend Configuration

**Critical:** Hermes Agent's `web_tools.py` supports only three backends:
- `parallel` (Parallel API)
- `tavily` (Tavily API)
- `firecrawl` (Firecrawl API)

If `web.backend` is set to anything else (e.g. `kagi`), it falls through to the env-var fallback, which checks for `TAVILY_API_KEY`, `PARALLEL_API_KEY`, etc. This means the configured backend may NOT be what actually runs. Check the `web:` section in config.yaml.

**kagi-cli binary** reads `.kagi.toml` from the **current working directory**, not `~/.kagi.toml`. This is a common trap — the config file must be in CWD where the command runs, not in the user's home directory.

### 18. Cronjob Tool Failure Workaround

The `cronjob` tool sometimes fails with validation errors like `'<=' not supported between instances of 'str' and 'int'`. When this happens, manually edit `~/.hermes/cron/jobs.json` using Python:

```python
#!/usr/bin/env python3
import json

with open("~.hermes/cron/jobs.json") as f:
    jobs = json.load(f)

new_job = {
    "id": "unique-id",
    "name": "Job Name",
    "prompt": "...",
    "skills": [],
    "skill": None,
    "model": None,
    "provider": None,
    "base_url": None,
    "schedule": {"kind": "cron", "expr": "0 10 * * 0", "display": "0 10 * * 0"},
    "schedule_display": "0 10 * * 0",
    "repeat": {"times": None, "completed": 0},
    "enabled": True,
    "state": "scheduled",
    "paused_at": None,
    "paused_reason": None,
    "created_at": "2026-03-27T12:00:00-04:00",
    "next_run_at": None,
    "last_run_at": None,
    "last_status": None,
    "last_error": None,
    "deliver": "email",
    "origin": None
}

jobs["jobs"].append(new_job)


### 19. LLM Output Parsing for Dedup/Tracking — The Meta-Commentary Trap

**SYMPTOM:** A cron job has a deduplication or tracking mechanism that parses LLM output to extract topics/items (e.g., previously covered facts, processed entries). The tracking file fills up with garbage entries — model meta-commentary like "Here are four candidates", "Let me verify the sources", "Candidate Facts" — instead of actual content. The dedup becomes useless, and repeats (or missed items) silently proliferate.

**ROOT CAUSE:** Regex-based extraction from unstructured LLM output is fragile by design. Models produce planning chatter, transitional phrases, and self-talk mixed in with the actual answer. A naive "grab the first sentence from each section" strategy will capture meta-commentary just as often as real content.

**DETECTION:**
```bash
# Check the tracking file for meta-commentary patterns
python3 -c "
import json
with open('~/.hermes/scripts/fact_history.json') as f:
    data = json.load(f)
for i, entry in enumerate(data):
    t = entry.get('topic', '')
    if any(phrase in t for phrase in ['Here are', 'Candidate', 'Let me', 'I will', 'The following', 'I am']):
        print(f'[{i}] GARBAGE: {t[:120]}')
    else:
        print(f'[{i}] OK: {t[:120]}')
"
```

**FIX — two layers:**

**Layer 1: Filter out meta-commentary in the extraction function.** Add explicit pattern matching to skip lines that look like model self-talk:
```python
_META_PATTERNS = [
    r"^(here|Here)\s+(is|are)\s",        # "Here is/are ..."
    r"^(I|I'll|Let me|I am)",             # First-person
    r"^(The following|Below)",            # Transitional
    r"^(Candidate|Recommend)",            # "Candidate facts"
    r"^(Based on|After|Following|Upon)",  # Connective
    r"^(This (is|would|was|makes))",      # "This is a..."
]

def _is_meta(line: str) -> bool:
    for pat in _META_PATTERNS:
        if re.match(pat, line):
            return True
    return False
```

**Layer 2: Agent-level safety net in the cron prompt.** Add explicit duplicate-checking steps so the LLM itself verifies uniqueness before posting:
```
1. Read the history file
2. Check if the new item overlaps with any existing entry
3. If duplicate → find an alternative (web_search, regenerate, etc.)
4. Only then post and append to history
```

**Layer 3: Clean the corrupted history.** When the tracking file is already full of garbage, it's self-perpetuating — the garbage entries prevent real duplicates from being caught. Manually clean the file to only real entries, then deploy the fixed extraction function so it doesn't re-contaminate.

**PREVENTION:** Any cron job that uses LLM output for state tracking (dedup, "already processed" lists, change detection) needs BOTH layers. Regex extraction alone is not enough — the LLM in the cron agent must also verify, because output formats drift unpredictably across model versions and providers.

### 20. Cron Prompt Update — Toolsets Must Match New Requirements

**SYMPTOM:** You update a cron prompt to tell the agent to read/write files, but the job fails silently because the `enabled_toolsets` doesn't include `file`.

**ROOT CAUSE:** When updating a prompt that adds new tool requirements (e.g., `read_file`, `write_file`), the `enabled_toolsets` field on the cron job must also be updated. The `update` action preserves existing toolsets unless explicitly changed.

**FIX:** When adding file operations to a prompt, also update toolsets:
```python
cronjob(action="update", job_id="...", prompt="...", enabled_toolsets=["terminal", "file", "web"])
```

**VERIFICATION:** After updating, check with `cronjob(action="list")` that `enabled_toolsets` includes the needed tools.

### 21. Mid-Run Side Effects Desync Platforms on Hang/Failure

**SYMPTOM:** A cron job's output appears on one platform (e.g. Mastodon) but never arrives at its delivery target (e.g. Discord). `last_status` still shows the previous day's run; no output file for today; no error in errors.log.

**ROOT CAUSE:** The job prompt has the agent perform an external side effect mid-run (post to Mastodon/Twitter, send email) while platform delivery only happens after the run completes. If the run hangs or dies after the side effect, the platforms desync. Check for a hung run: `grep "cron_<job_id>_$(date +%Y%m%d)" ~/.hermes/logs/agent.log | tail` — a "client created" with no matching "client closed" for many minutes = hung API request.

**KEY FACT — hung requests:** The default per-call API timeout is **1800s** (`HERMES_API_TIMEOUT` fallback in `run_agent.py:_resolved_api_call_timeout`). A "hung" request may just be an insanely slow upstream that eventually returns (observed: 1830s latency on nano-gpt.com). Also: **all `custom_providers` entries resolve to literal `provider=custom` at runtime**, so per-provider timeout config must go under a `providers.custom` keyed entry:

```yaml
providers:
  custom:
    request_timeout_seconds: 600   # caps all custom_providers (NanoGPT etc.)
```

Timeout-only keyed entries (no `base_url`) return `None` from the provider normalizer, so they don't create phantom picker entries or affect resolution — but `get_provider_request_timeout()` reads the raw dict and picks them up. Verify with: `hermes_cli.timeouts.get_provider_request_timeout('custom', '<model>')`.

**FIX (structural):** Remove mid-run side effects from the agent prompt. Have the agent write a payload file (e.g. `daily_fact_payload.json` with `{date, text, posted_at: null}`) as its only side effect, then create a separate `no_agent` script job 20-30 min later that reads the payload, posts it, and prints a confirmation (silent when stale/already-posted). This gives ordering (delivery first, broadcast second), makes posting deterministic (no LLM), and a failed agent run means no broadcast — never a desync. Working example: `~/.hermes/scripts/daily_fact_mastodon_post.py` paired with the "Daily Interesting Fact" job.

**KILLING A HUNG RUN:** There is no per-run kill command. The scheduler runs in the gateway process, so `systemctl --user restart hermes-gateway` is the only way — schedule it delayed (`systemd-run --user --on-active=120 ...`) if you're replying through that same gateway, or your response dies with it.

### 22. Provider-Pin Credit Exhaustion (HTTP 402)

**SYMPTOM:** A cron job fails with `HTTP 402: Insufficient available credits for this inference request`. The error text says "top up or wait for the limit to reset", but if the pinned provider is a retired/depleted account (e.g. Nous), topping up is wrong — the job must be RE-PINNED.

**DIAGNOSIS:** Read the job's `model` and `provider` fields from `~/.hermes/cron/jobs.json` — the 402 names the PINNED provider's account, not the provider the job's prompt assumes. Also run a census across all active jobs for the same dead provider so one depletion doesn't fail jobs one by one:

```python
import json
jobs = json.load(open('~.hermes/cron/jobs.json'))['jobs']
for j in jobs:
    if j.get('enabled') and (j.get('provider') or '').lower() == 'nous':
        print(j['id'], j.get('name'), j.get('model'))
```

**FIX:** `hermes cron edit <job_id> --model <openrouter/model> --provider openrouter` (the CLI edit subcommand DOES set model/provider — verified; the `cronjob` TOOL does not, see the model-drift section above). Check the model ID exists on OpenRouter before editing (`GET /api/v1/models`). Verify by re-reading jobs.json, then `hermes cron run` (background) to confirm the new lane.

### 23. Simultaneous-Fire SQLite Lock Contention Between External Workers

**SYMPTOM:** Several jobs scheduled on the same minute all fail at once with "worker exited before ownership acknowledgement (exit 1)" and stderr shows `sqlite3.OperationalError: database is locked` (or RuntimeWarning junk wrapping it). The jobs' scripts never run — the failure is in the handshake, not the job.

**ROOT CAUSE:** With no `cron.max_parallel_jobs` cap (default unbounded), the gateway spawns one isolated external-worker process per due job via `systemd-run`, all in the same second. Each worker's first action is claiming its slot in `~/.hermes/cron/executions.db`, and every connection open runs schema DDL (`CREATE TABLE IF NOT EXISTS`, `ALTER TABLE` migration probes, `CREATE INDEX`). Even in WAL mode, DDL needs an exclusive file lock; the in-process lock in `executions.py` is a `threading.RLock()` and serializes nothing across processes. Workers blow past the 5s busy_timeout during schema init and die before writing their ack files.

**STAGGERING WORKFLOW:**
- Use `hermes cron edit <job_id> --schedule "<expr>"` to stagger — the CLI edit subcommand persists schedule changes reliably (it also sets model/provider, unlike the `cronjob` tool).
- First build a collision census: parse `~/.hermes/cron/jobs.json`, expand each enabled job's minute field (handle `*`, `*/N`, and comma lists), and bucket by minute. Stagger the OFFENDERS, not the whole fleet.
- Prefer moving the heavy/one-shot job (e.g. a nightly backup) to an unused minute over re-timing many interval jobs.
- **Keep a job on its shared minute if a downstream job consumes its output on a fixed offset** (e.g. a data-refresh at :00/:30 feeding a publisher at :05/:35) — staggering that pair breaks the pipeline. Instead stagger the *unrelated* jobs sharing those minutes, and rely on `max_parallel_jobs` as the backstop for the pair you must leave aligned.

**CLEANUP:** A worker killed during handshake leaves its receipt stuck in `status='claimed'` forever (the wedged-owner recovery only fires when `progress_at` goes stale, and the stale bound is derived from a live process). Direct-write the row:
```python
import sqlite3
conn = sqlite3.connect('~.hermes/cron/executions.db')
cur = conn.execute("""UPDATE executions SET status='failed',
    error='worker exited before ownership acknowledgement',
    finished_at=datetime.now().astimezone().isoformat()
    WHERE id=? AND status='claimed'""", (exec_id,))
conn.commit(); print('rows:', cur.rowcount)
```
Find stuck rows with `SELECT id, job_id, status, claimed_at FROM executions WHERE status IN ('claimed','running')`.

**Preserve interval cadence with an offset range, not a single minute.** When restaggering a frequent interval job (`*/N`), do NOT re-pin it to one static minute (e.g. `7 * * * *`) — that silently demotes a 10-minute watchdog to hourly. Use an offset range instead: `2-59/10 * * * *` fires at :02, :12, :22, ... keeping the N-minute cadence while clearing the crowded :00/:30 minute-0 cluster. Verify the edit recomputed `next_run_at` to the next offset slot, then fire `hermes cron run <id>` once (fine synchronously for a fast `no_agent` script) and confirm the next SCHEDULED tick completes in executions.db — a manual run proves wiring, not the cadence.

**Check sibling victims before expanding the fix.** After a collision, query executions.db for every job claimed in the failure window; siblings that failed on the same lock often recover on their own next tick. Report those as 'failed once, next run at <time>, likely self-recovered' instead of restaggering the whole fleet — restagger a sibling only when its next run confirms the failure repeats.

**Minute-0 is the crowded minute.** `*/10` and `*/30` jobs also fire at :00, so the census must expand `*/N` (not just count bare minutes). Real case 2026-10-22: `0 * * * *` Mastodon Report Monitor collided with `*/30` Spend Refresh and `*/10` Plex watchdog at 11:00; the 11:00 run died, the 10:00 run (same collision) survived. Failures are intermittent, so one clean run proves nothing. Fix: pick a minute with zero hits in the census (`hermes cron edit <id> --schedule "7 * * * *"`), then confirm via `executions.db` (`claimed_at` on the new minute, status `completed`) after the run fires.

**DIAGNOSIS:** Cross-check the failure window in `journalctl --since ... --until ...` — simultaneous `Started hermes-worker-cron-<job>-exec-*.scope` units for multiple jobs at the same timestamp is the signature. Don't chase the job's own script; it never started.

## Script jobs that call an LLM API directly — model-behavior drift

A pre-run script that POSTs to OpenRouter (or any provider) itself is NOT covered
by per-job model pinning or the drift guard — it embeds the model ID in its own
payload, and a NON-FROZEN model ID (no snapshot suffix, no `:Provider` pin) can
change behavior upstream without any local change. Failure signatures:

- `content: null` (reasoning-only response) -> bare `json.loads(None)` ->
  `TypeError: the JSON object must be str, bytes or bytearray, not NoneType`.
  One unguarded `json.loads(content)` can kill an ENTIRE batch loop, so the job
  reports "N items errored" while every per-item repro attempt passes.
- Regression to reasoning-default behavior: completion tokens balloon and the
  visible content is truncated to empty at a fixed `max_tokens`.

Debug it as model drift, not code: reproduce the EXACT production payload shape
(chunk size, system prompt, `response_format`) against the live API. Small
toy payloads passing while production fails is the signature of a
budget/behavior change, not a code bug.

Hardening rules for any script-side LLM call:

1. **Never call `json.loads(content)` unguarded** — check `content is None`
   first and treat it as a skip-and-retry-next-run, not a crash.
2. **Disable reasoning for forced-JSON classification tasks** —
   `"reasoning": {"enabled": false}` in the payload. Binary verdicts with a
   `response_format` gain nothing from chain-of-thought, and this both
   guarantees a content block and cuts completion tokens ~15x.
3. **Isolate failures per batch/chunk** — wrap each chunk in try/except and
   keep going; one bad chunk must not void every other verdict in the pass.
   Surface per-chunk errors in the job's summary line so the next session sees
   them without re-reading logs.
4. **Suspect the model first when the code did not change and the failure is
   intermittent or new** — check whether the model ID is frozen (snapshot
   suffix) before blaming the script; a `:Provider` or dated-snapshot pin
   freezes behavior at the cost of missing upstream fixes.

## Extended Reference

Load `references/extended-reference.md` for advanced diagnostics, long worked examples, and historical failure patterns.
Load `references/false-failures-and-worker-oom.md` for the fire-fence false-failure pattern (jobs stamped "Interrupted by shutdown" after delivering fine) and the worker-scope OOM / chunked-export pattern.
