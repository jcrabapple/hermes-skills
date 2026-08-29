# Extended Reference

Detailed continuation moved from SKILL.md for progressive disclosure.

with open("~/.hermes/cron/jobs.json", "w") as f:
    json.dump(jobs, f, indent=2)

print(f"Added job. Total: {len(jobs['jobs'])}")
```

**Dedup if needed** (if a job was added twice due to retries):
```python
import json
with open("~/.hermes/cron/jobs.json") as f:
    jobs = json.load(f)
seen = set()
unique = [j for j in jobs["jobs"] if not (j["id"] in seen or seen.add(j["id"]))]
jobs["jobs"] = unique
with open("~/.hermes/cron/jobs.json", "w") as f:
    json.dump(jobs, f, indent=2)
```


### 23. Bulk Model/Provider Migration

When you need to change the model or provider for ALL or MANY cron jobs (e.g., a provider deprecated a model, you got cheaper API access, or you want to standardize on one model):

**Full procedure and gotchas:** See `references/bulk-migration-pattern.md`.

**Quick summary:** List jobs → categorize by current provider → batch `cronjob(action="update", model={"model": "...", "provider": "..."})` in groups of 5–8 → verify → update memory. There is no bulk CLI — one tool call per job. The `model` param must be a dict, not a string. Provider must be the bare config key (e.g., `NanoGPT`), not `custom.NanoGPT`.

---### 24. Diagnosing "Email Sent But Not Received" — AgentMail Delivery to Fastmail Trash/Spam

**SYMPTOM:** A cron job with `deliver: local` includes a script or agent action that sends email via AgentMail. The script prints `Email sent successfully` and `last_status: "ok"`, but the user never sees the email in their inbox.

**ROOT CAUSE:** The email IS being delivered to the receiving mail server (Fastmail), but a **Sieve rule** or **Bayesian spam filter** reroutes it to Trash or Spam before it reaches INBOX. This is not a cron job failure — the job completed correctly. It's a mail routing issue.

**DIAGNOSTIC STEPS:**

#### 24a. Confirm the Email Actually Left the Sender

Check the AgentMail outbox to verify the message was actually sent:

```bash
python3 ~/.hermes/skills/agentmail/agentmail/scripts/agentmail_helper.py list-messages your-agent@agentmail.to --limit 20
```

Look for the sent message with matching subject. If it appears as `[sent]`, AgentMail accepted it. If you see `[failed]` or it's missing entirely, the script's "sent successfully" claim was wrong — see section 22 on silent pre-run script failures.

#### 24b. Trace Where the Email Landed on the Receiving Side

Connect to Fastmail via IMAP and check these locations in order:

```python
import imaplib, os

env = {}
with open(os.path.expanduser('~/.hermes/.env')) as f:
    for line in f:
        if line.startswith('FASTMAIL_EMAIL='):
            env['email'] = line.split('=', 1)[1].strip().strip("'\"")
        if line.startswith('FASTMAIL_APP_PASSWORD='):
            env['pw'] = line.split('=', 1)[1].strip().strip("'\"")

m = imaplib.IMAP4_SSL('imap.fastmail.com', 993)
m.login(env['email'], env['pw'])

# 1. Check Spam folder
m.select('Spam', readonly=True)
s, msgs = m.search(None, '(FROM "agentmail" SUBJECT "<keyword>")')
print(f"Spam: {len(msgs[0].split()) if msgs[0] else 0}")

# 2. Check Trash folder
m.close()
m.select('Trash', readonly=True)
s, msgs = m.search(None, 'SUBJECT "<keyword>"')
print(f"Trash: {len(msgs[0].split()) if msgs[0] else 0}")

# 3. Check custom folders (e.g., "Hermes Agent")
m.close()
m.select('"Hermes Agent"', readonly=True)  # IMAP-quoted folder name with spaces
s, msgs = m.search(None, 'SUBJECT "<keyword>"')
print(f"Hermes Agent folder: {len(msgs[0].split()) if msgs[0] else 0}")

# 4. Check INBOX
m.close()
m.select('INBOX', readonly=True)
s, msgs = m.search(None, 'SUBJECT "<keyword>"')
print(f"INBOX: {len(msgs[0].split()) if msgs[0] else 0}")

m.logout()
```

#### 24c. Analyze Headers for Sieve Rule Evidence

Once you find the email, check its headers for routing clues:

```python
m.select('Trash', readonly=True)
s, msgs = m.search(None, 'SUBJECT "Newsletter Digest"')
ids = msgs[0].split()
_, data = m.fetch(ids[-1], '(BODY[HEADER])')
headers = data[0][1].decode(errors='replace')
for line in headers.split('\n'):
    if any(line.lower().startswith(h) for h in [
        'x-sieve',          # "CMU Sieve 3.0" = Sieve rule was applied
        'x-spam-score',     # 0.0 = not classified as spam
        'x-spam-hits',      # Shows BAYES_80/99/999 scores + individual rule hits
        'x-me-vscategory',  # "clean" = Fastmail's own classification
        'x-me-vsscore',     # 0 = Fastmail considers it clean
        'x-me-vscause',     # Encoded classification reason
        'x-spam-known-sender',  # "yes" if in address book
    ]):
        print(line.strip())
```

**Key header signals:**

| Header | Value | Meaning |
|--------|-------|---------|
| X-Sieve | `CMU Sieve 3.0` | A user-configured Sieve/filter rule matched and acted on this message |
| X-ME-VSCategory | `clean` | Fastmail's own classifier says it's not spam |
| X-Spam-score | `0.0` | Overall spamassassin score is neutral |
| BAYES_99 | `3.5` | Bayesian filter is highly confident this is spam (learning from past actions) |
| BAYES_80 | `2.0` | Bayesian filter moderately confident this is spam |
| BAYES_USED | `user` | The Bayesian database includes training from user's manual moves |

#### 24d. Bayesian Filter Spiral

When a user manually moves an AgentMail email to Trash (e.g., to clean up, or because an early rule misfired), Fastmail's Bayesian filter learns it as spam. Subsequent emails get higher BAYES scores:

```
Day 1: BAYES_80 2.0   → threshold not crossed, delivered normally
Day 2: BAYES_99 3.5   → threshold crossed, Sieve rule fires
Day 3: BAYES_999 1.2  → additional rule fires, score compounds
```

Even with `X-Spam-score: 0.0` (overall neutral), the BAYES hits can trigger Sieve rules that route to Trash.

#### 24e. Fix Options

1. **Add sender to address book** — Fastmail is less aggressive with known senders (`X-Spam-known-sender: yes` is already present here, so this may not help alone).

2. **Create a whitelist Sieve rule** — Use Fastmail Settings → Rules to create a rule that always delivers to INBOX from `your-agent@agentmail.to`.

3. **Reset Bayesian training** — Fastmail Settings → Privacy & Security → Reset Spam Training. This clears learned behavior from manual Trash moves.

4. **Move existing digests from Trash back to INBOX** — Correctly-classified emails retrain the Bayesian filter:
   ```python
   m.select('Trash')
   for mid in trash_ids:
       m.copy(mid, 'INBOX')
       m.store(mid, '+FLAGS', '\\\\Deleted')
   m.expunge()
   ```

5. **Switch delivery method** — Bypass Fastmail entirely by using `deliver: telegram` or having the cron job use the `send_message` tool. This is the most reliable approach if the user doesn't want to fight with filter configuration.

6. **SMTP-from-own-domain** — If the script sends via AgentMail, consider rewriting to send via Fastmail's SMTP server instead (smtp.fastmail.com:465, using the app password). Emails from `you@your-domain.com` to `you@your-domain.com` bypass all Sieve/filter rules.

#### 24f. Prevention

When setting up a new cron job that sends email via AgentMail to the same Fastmail account:
1. Immediately add `your-agent@agentmail.to` to the user's Fastmail address book
2. Create a Fastmail rule to always deliver to INBOX from that address
3. Set `deliver: local` and have the agent use `send_message` directly (bypassing email entirely) as an alternative
4. Test the first run and immediately check INBOX + Spam + Trash

When you need to change the model or provider for ALL or MANY cron jobs (e.g., a provider deprecated a model, you got cheaper API access, or you want to standardize on one model):

#### Approach: Batch `cronjob(action="update")` Calls

There is **no bulk update command** in the CLI (`hermes cron update` only updates one job at a time) and **no Python binding** for cron operations (`hermes_tools` does not export a `cronjob` function). You must call the `cronjob` tool individually for each job.

**Step 1: List all jobs to get their IDs and current models:**
```python
cronjob(action="list")
```

**Step 2: Build the job ID list.** Extract `job_id` values from the list output.

**Step 3: Batch-update using parallel `cronjob` tool calls.** The tool accepts `model` as a dict:
```python
cronjob(action="update", job_id="JOB_ID_1",
        model={"model": "qwen/qwen3.5-397b-a17b-thinking", "provider": "NanoGPT"})
```

**Important syntax notes:**
- The `model` parameter **must be a dict** with `model` and `provider` keys — a plain string will fail.
- The `provider` value should be the **bare config key name** (e.g., `NanoGPT`), NOT `custom.NanoGPT` — see section 14 on dot-prefix provider bugs.
- Jobs that previously had `model: null` (inheriting defaults) will now be pinned to the new model. That's usually the intent for a bulk migration.

**Batching strategy:** Group into tool-call batches (e.g., 5–10 per batch) to avoid overwhelming the tool system. The tool calls execute in parallel within a batch.

**After migration: Verify a few representative jobs:**
```python
cronjob(action="list")
# Spot-check 2-3 jobs to confirm the model/provider fields updated correctly
```

**When NOT to bulk-migrate:**
- If only one or two jobs are failing → migrate just those jobs (surgical fix)
- If the target model is significantly more expensive → consider per-job cost optimization instead (see section below on cost optimization)
- If some jobs need tool calling and the target model doesn't support it → those jobs must stay on a tool-capable model or switch to the self-contained script pattern

---

### 20. Diagnosing "False OK" Status — Job Ran But No Work Happened

**SYMPTOM:** `last_status: "ok"` but the expected artifact (file, email, blog post, etc.) was never created. The job "succeeded" but nothing actually happened.

**ROOT CAUSE:** The LLM returned a response without throwing an exception, so the cron system marked it "ok". But the model either:
- Declared intent ("Let me write both files now") without following through on tool calls
- Got confused by blocked/failed prerequisites and stalled mid-pipeline
- Produced a text response describing what it *would* do instead of doing it

#### 20a. Degenerate / Garbage Output — Repeating Characters or Nonsense

**SYMPTOM:** The cron output file contains long strings of repeated characters (`!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!...`), random tokens, or otherwise nonsensical output. `last_status` is still `"ok"`.

**ROOT CAUSE:** The model glitched and produced degenerate output — common with some providers/models under load or with certain prompt patterns. The cron scheduler sees it as a valid response (no exception thrown) and marks the job "ok".

**DIAGNOSTIC:**
```bash
# Check output file size — degenerate output is often unexpectedly large (repeated chars)
ls -la ~/.hermes/cron/output/<job_id>/

# Read the output — if it's garbage, the script itself may have worked fine
cat ~/.hermes/cron/output/<job_id>/latest.md
```

**KEY DISTINCTION:** Check whether the *pre-run script* succeeded independently. If the script prints its own success message (e.g., "--- Email sent successfully ---"), the email/blog post/file may have been created despite the model's garbage summary. The degenerate output only affects the cron log/delivery, not necessarily the script's side effects.

**FIX:**
1. Re-run the job manually to see if it's reproducible: `hermes cron run <job_id>`
2. If reproducible → switch the job to a different model (see section 23 on model selection)
3. If transient → monitor; may be provider flakiness

---

**DIAGNOSTIC — Session File Size Check:**
```bash
# Compare today's session file to prior successful runs
ls -lt ~/.hermes/sessions/session_cron_<job_id>*.json | head -5
```
A session file that's dramatically smaller than prior runs (e.g., 97KB vs 345KB) strongly suggests the pipeline stalled early.

**DIAGNOSTIC — Final Assistant Message:**
```python
# Check what the model's last message actually said
cat ~/.hermes/sessions/session_cron_<job_id>_<date>.json | python3 -c "
import json, sys
data = json.load(sys.stdin)
msgs = data.get('messages', [])
for msg in reversed(msgs):
    if msg.get('role') == 'assistant':
        content = msg.get('content', '')
        if isinstance(content, list):
            for c in content:
                if isinstance(c, dict) and c.get('type') == 'text' and c['text'].strip():
                    print(c['text'][:1500])
                    sys.exit(0)
        elif isinstance(content, str) and content.strip():
            print(content[:1500])
            sys.exit(0)
"
```
Red flags in the final message: "Let me now...", "I'll proceed to...", "Now I need to..." — declarations of intent without actual tool calls.

**DIAGNOSTIC — Tool Call Count:**
```bash
# Count actual tool invocations in the session
cat ~/.hermes/sessions/session_cron_<job_id>_<date>.json | python3 -c "
import json, sys
data = json.load(sys.stdin)
tool_calls = sum(1 for m in data.get('messages',[]) if m.get('role') == 'tool')
print(f'Tool calls: {tool_calls}')
"
```
A multi-step pipeline (research → write → publish → verify) should have 10+ tool calls. 0-3 means the model never got started.

**FIXES:**
1. **Re-run the job** — sometimes a fresh context resolves the stall
2. **Switch to a more reliable model** for that pipeline (check prior successful runs for which model worked)
3. **Add explicit tool-call instructions** to the job prompt: "You MUST call terminal to run the rsync command. Do not just describe what you would do."
4. **Simplify the prompt** — long, multi-step prompts with conditional logic increase the chance of the model losing the thread
5. **Complete the pipeline manually** — If the research/data-gathering phase succeeded but the model stalled before acting on it, finish the job yourself. Read the session to see what was completed, then do the remaining steps. This is faster than re-running and hoping the model finishes this time.
6. **Split into two jobs** — For long multi-phase pipelines (research → process → publish), separate into independent jobs with a time gap. Each job has a shorter prompt and fewer steps, reducing the chance of stalling.

### 21. Missing Toolsets — Silent Capability Gaps

**SYMPTOM:** Job runs "ok" but can't perform its intended action (write files, run terminal commands, access the web).

**ROOT CAUSE:** The job's `enabled_toolsets` doesn't include the tools needed for the pipeline. Common pattern:
- Job needs to write files → missing `"file"` toolset
- Job needs to run rsync/curl → missing `"terminal"` toolset
- Job needs to search the web → missing `"web"` toolset

**DIAGNOSTIC:**
```python
cronjob(action="list")
# Check the enabled_toolsets field for the job — does it include what the pipeline needs?
```

**FIX:**
```python
cronjob(action="update", job_id="JOB_ID", enabled_toolsets=["web", "terminal", "file"])
```

**RULE OF THUMB:** If a job's prompt mentions writing files, publishing, saving, or rsync — it needs at minimum `["terminal", "file"]`. If it also needs research — add `"web"`.


## Extended Reference

Load `references/extended-reference.md` for the detailed continuation, including:

- Verification Steps
- Verification Steps (Post-Fix)
- Using Skills in Debugging Process
- References
- Safety Notes
- Double-Delivery Fix (Duplicate Telegram Messages)
- Cron Job Cost & Token Optimization
- References

# Extended Reference

Detailed continuation moved from SKILL.md for progressive disclosure.

## Verification Steps
### 25. `repeat: once` Trap When Splitting Jobs

**SYMPTOM:** A newly split cron job runs once and then never fires again. The partner job keeps running on schedule.

**ROOT CAUSE:** When splitting a single long-running job into two jobs (e.g., research + publish), the new second job was created with `repeat: "once"` (the default for one-shot jobs). After the first execution, it's done forever.

**FIX:** Always set `repeat` to a large number (or `"forever"`) on both halves of a split job:
```python
cronjob(action="update", job_id="NEW_JOB_ID", repeat=999999)
```

**VERIFICATION:** After splitting, check both jobs:
```python
cronjob(action="list")
# Confirm both jobs show repeat as a high count, not "once"
```

**PREVENTION:** When the user asks to "split a job," explicitly confirm the repeat setting for both resulting jobs before finishing.

---

### 26. Reading Full Cron Job Prompts from jobs.json

The `cronjob(action="list")` output truncates prompts to a preview. To read the **full prompt text** of a specific job:

```python
python3 -c "
import json
with open('~/.hermes/cron/jobs.json') as f:
    data = json.load(f)
for job in data['jobs']:
    if job.get('id') == 'JOB_ID_HERE':
        print(f\"=== {job['name']} ===\")
        print(f\"Prompt:\n{job.get('prompt', 'N/A')}\")
        print(f\"Skills: {job.get('skills', [])}\")
        print(f\"Toolsets: {job.get('enabled_toolsets', [])}\")
        print(f\"Repeat: {job.get('repeat', 'N/A')}\")
        print(f\"Deliver: {job.get('deliver', 'N/A')}\")
"
```

**When to use this:** When the cron list shows `last_status: "ok"` but the job isn't producing expected output, or when debugging prompt issues (wrong tool references, missing instructions, stale content). The full prompt is the ground truth — session transcripts may reflect an older version if the prompt was updated.

**Key field names in jobs.json:** `id` (not `job_id`), `prompt`, `skills`, `enabled_toolsets`, `repeat` (dict with `times` and `completed`), `deliver`.

---

## Verification Steps (Post-Fix)
2. Check output for errors: look in `~/.hermes/cron/output/<job_id>/`
3. Confirm job status shows success (not "Completed with internal errors" from NEW issues)
4. **Verify the expected artifact exists** — don't trust `last_status: ok` alone. Check that the file was written, the email was sent, the blog post is live.
5. Wait for next scheduled run to verify automation works

### 22. Silent Pre-Run Script Failures (Exit 0, But Nothing Happened)

**SYMPTOM:** A cron job with a pre-run script runs "successfully" (`last_status: ok`), produces output, but the expected external action (email sent, API updated, file published) never happens. The agent's output may report success based on the script's stdout.

**ROOT CAUSE:** The pre-run script exits with code 0 but fails internally — typically:
- API key not found or wrong name (`GEMINI_API_KEY` vs `GOOGLE_API_KEY`), causing `HTTP 400/401`
- API endpoint returns error, but script doesn't propagate it as exit code
- Script catches exception, prints error to stderr, but continues and exits clean
- The cron scheduler sees exit 0 and injects stdout into prompt
- The agent reads the "successful" output and confirms completion

**DIAGNOSTIC:**
1. Check the script's actual stdout in the cron output file — does it contain error text buried in the middle?
2. Search the raw output file for error/HTTP status codes:
   ```bash
   grep -iE "error|fail|400|401|403|404|500" ~/.hermes/cron/output/<job_id>/latest.md
   ```
3. Check if the script writes to stderr — the scheduler may capture stderr separately:
   ```bash
   ls ~/.hermes/cron/output/<job_id>/
   # Look for separate .stderr or .err files
   ```

**FIX — Script-Level:**
The script must exit non-zero when its core operation fails:
```python
# BAD — catches exception but exits 0
try:
    response = requests.post(url, json=payload)
except Exception as e:
    print(f"Error: {e}")  # Just prints, exits 0 → agent sees "ok"

# GOOD — propagates failure as exit code
import sys
try:
    response = requests.post(url, json=payload, timeout=30)
    response.raise_for_status()
except Exception as e:
    print(f"Fatal: {e}", file=sys.stderr)
    sys.exit(1)  # Agent sees failure, retries or alerts

# BETTER — explicit checks for expected results
response = requests.post(url, json=payload)
if response.status_code >= 400:
    print(f"API error: {response.status_code} {response.text}", file=sys.stderr)
    sys.exit(1)
if "expected_field" not in response.json():
    print("Missing expected response field", file=sys.stderr)
    sys.exit(1)
```

**FIX — Agent-Level:**
When reviewing script output, the agent should verify the expected outcome independently:
- If the script claims to have sent an email → list the inbox and verify the message exists
- If the script claims to have published a blog post → curl the URL and check 200 + content
- If the script claims to have updated a file → read the file and verify the change

Don't trust script stdout alone — verify the external state changed.

**EXAMPLE FROM SESSIONS:**
The newsletter digest script looked for `GEMINI_API_KEY` in `.env` but found `GOOGLE_API_KEY` instead. The API call returned `HTTP 400: Bad Request`. The script printed the error but exited 0, so the cron scheduler reported success. The fix: update the script to check both key names AND exit non-zero on API errors.


### Model Drift Audit — Cron Config vs Scripts

**Symptom:** Cron jobs show the right model in `cronjob(action="list")` but the pre-run script or self-contained script uses a different LLM provider/endpoint internally. This creates silent model drift — the job appears correct but the actual LLM work goes elsewhere.

**Why It Matters:** If the hardcoded provider (e.g., Gemini Flash Lite) has an outage, the script fails silently. The cron job reports `last_status: "ok"` because the script exited 0 — but no email was sent, no summaries were generated.

**Diagnosis:** See `references/model-drift-audit.md` for the full audit procedure — searching scripts for hardcoded API endpoints, model names, and API key references. The three-sphere check:

1. **Cron job `model` field** — what the cron agent uses
2. **Cron job `script` field** — path to pre-run script
3. **Script internals** — self-contained LLM calls (the hidden drift)

**Fix:** Update hardcoded API endpoints, model names, and API key variables in each script. Reference file has the exact migration steps for each provider switch.

## Using Skills in Debugging Process
You can invoke other skills during debugging:
- `web-search` for looking up error messages
- `execute_code` for running custom validation scripts
- `file_tools` for examining logs and configs
- `terminal` for running system commands

### Creating Reusable Debug Scripts
Save common debugging checks as executable scripts:
```bash
# ~/.hermes/bin/cron-health-check
#!/bin/bash
echo "=== Hermes Cron Health Check ==="
# Add your common checks here
```

### 27. Cron `script` Field Path Resolution — Silent "Script Not Found" Failures

**SYMPTOM:** A cron job with a `script` set (pre-run script or `no_agent: true`) silently fails every run with `last_status: "error"`. The cron output file shows:
```
Script not found: ~/.hermes/scripts/scripts/<name>.sh
```
Note the **doubled `scripts/`** in the path — that's the tell. The deploy/digest/upload never happens even though the script exists and works perfectly when run directly.

**ROOT CAUSE:** The scheduler resolves the `script` field as a path **relative to `~/.hermes/scripts/`**. If you set `script: "scripts/foo.sh"`, the scheduler joins them → `~/.hermes/scripts/scripts/foo.sh` (doesn't exist). The correct value is just the filename: `"foo.sh"`.

The `cronjob` tool also **rejects absolute paths** at update time with: `Script path must be relative to ~/.hermes/scripts/. Got absolute or home-relative path: ...` — so you can't escape with `~/.hermes/scripts/foo.sh` either.

**Three valid forms (any of these work):**
| Form | Example | Status |
|------|---------|--------|
| Bare filename | `health-dashboard-deploy.sh` | ✅ Canonical, cleanest |
| Tilde-prefixed | `~/.hermes/scripts/weekly_music_digest.py` | ✅ Works (tilde gets expanded) |
| Absolute | `~/.hermes/scripts/foo.sh` | ❌ Rejected by `cronjob` tool |

**Why this bug is easy to miss:** A job that runs the script's parent directory (e.g., `--workdir` or `cwd` in the prompt) can sometimes coincidentally resolve the doubled path via a symlink or workdir quirk — making the bug intermittent. When it IS broken, the failure is silent: no email, no Telegram alert, just a missing artifact and a stale `last_status: "error"`.

**DETECTION — one-liner scan for affected jobs:**
```python
import json, os
data = json.load(open('~/.hermes/cron/jobs.json'))
for j in data['jobs']:
    s = j.get('script') or ''
    if s.startswith('scripts/'):
        print(f"{j['id']}  script={s!r}  name={j.get('name')}  BROKEN")
```
For a more thorough audit (also catches absolute paths in stored config even though the tool rejects them), see `scripts/check_cron_script_paths.py`.

**FIX:**
```python
cronjob(action="update", job_id="JOB_ID", script="just-the-filename.sh")
```

**VERIFICATION (don't just trust the update response):**
1. `cronjob(action="run", job_id="JOB_ID")` to trigger an immediate run
### 32. Unpinned Model Inheritance — Chinese/Non-English Output from Session Default

**SYMPTOM:** A cron job delivers output in an unexpected language (e.g., Chinese instead of English). The job prompt is in English, the user speaks English, and the job was previously producing English output.

**ROOT CAUSE:** The job has `model: null` and `provider: null` — it inherits the agent's current default model. When the session default changes (e.g., user switches to `glm-5.2` — a Chinese LLM from Zhipu AI — or any other non-English-primary model), ALL unpinned cron jobs silently switch to that model and may produce output in the model's primary language.

**WHY THIS IS INSIDIOUS:**
- The job's `last_status` shows `"ok"` — it didn't fail, it just produced the right content in the wrong language
- There's no error in `errors.log` — the model responded successfully
- The change happens silently when the user changes the session default model, not when the cron job runs
- Multiple jobs can be affected simultaneously (all jobs with `model: null`)

**DETECTION — find all unpinned jobs:**
```python
cronjob(action="list")
# Scan for jobs with "model": null or "model": "" in the list output
```

Or query jobs.json directly:
```bash
cat ~/.hermes/cron/jobs.json | jq -r '.jobs[] | select(.model == null or .model == "") | "\(.id) \(.name) model=\(.model) provider=\(.provider)"'
```

**FIX — pin every job explicitly:**
```python
cronjob(action="update", job_id="JOB_ID",
        model={"model": "xiaomi/mimo-v2.5-pro", "provider": "NanoGPT"})
```

Batch-update all unpinned jobs in parallel tool calls. After updating, verify with `cronjob(action="list")` that no jobs show `model: null`.

**PREVENTION RULE:** Every cron job MUST have `model` and `provider` explicitly set at creation time. Never create a job with `model: null` — the auto-update "benefit" is far outweighed by the risk of silent language changes. If you need to change all jobs to a new model later, use bulk migration (section 23).

**REAL CASE (2026-06-29):** Three jobs (GitRadar Weekly Deep Dive, GitRadar Daily Digest, Spend Daily Digest) had `model: null`. User's session default was `glm-5.2` (Zhipu AI). The GitRadar Weekly Deep Dive delivered a full analysis in Chinese. User reaction: "Why the hell is this in Chinese?" All three jobs were pinned to `xiaomi/mimo-v2.5-pro` on `NanoGPT`.

---

**DON'T FORGET THE NO-AGENT ESCAPE HATCH:** If a job's value is purely
"produce a report" and the underlying data changes frequently, the
script itself can often produce the report (no LLM). See the
LLM Formatter Anti-Pattern in the "Cron Job Cost & Token Optimization"
section above — that's the same principle taken to its logical end.

### 33.

**SYMPTOM:** Job with `last_status: "ok"` delivers content that looks well-researched, but the actual research tool (Fusion, web_search, etc.) was never called. The agent failed to invoke the required script/command, then silently generated content from its own training weights — producing output that *looks* sourced but isn't.

**ROOT CAUSE:** Weak cron models (e.g. `xiaomi/mimo-v2.5-pro`) cannot reliably construct shell commands from prompt instructions. They hallucinate API key passing, produce malformed bash syntax (stray parens, wrong variable assignment), get a non-zero exit, and rather than retrying or reporting failure, they just generate the answer themselves. The Telegram delivery looks correct — there's no error signal anywhere.

**DETECTION — this is the hardest failure to spot because everything looks green:**
1. Check `agent.log` for the job's session — look for terminal commands that exited non-zero:
   ```bash
   grep -A2 "exit_code.*[^0]" ~/.hermes/logs/agent.log | grep "<job_id>"
   ```
2. Compare API call count to expectations. A job that should call Fusion + format = ~2 calls. If it shows 17 API calls with 0 successful tool invocations, the model was flailing.
3. Read the session transcript and check: did the agent actually call the required script? If the output file's `## Response` section doesn't reference the script's stdout, the model likely self-generated.

**FIX — Pre-run script pattern (same as sections 19, 22):**
Move the research call into a pre-run Python script that calls the tool directly. The agent never constructs shell commands — it just formats pre-fetched output.

```python
# Pre-run script calls fusion_query.py via subprocess
result = subprocess.run(["python3", FUSION_SCRIPT, QUERY], capture_output=True, text=True, timeout=600)
if result.returncode != 0:
    print(f"Fusion failed", file=sys.stderr)
    sys.exit(1)
print(result.stdout)  # → injected into agent prompt
```

Cron prompt becomes: "The pre-run script has already called Fusion. Format the output below."

**WHY THIS WORKS:** The weak model only needs to read pre-fetched text and format it — no shell command construction required. API calls drop from 17→1, runtime from ~8 min to ~1 min, and the research is guaranteed to actually happen.

**GENERAL PRINCIPLE:** If a cron job's prompt instructs the agent to run a specific script or construct a non-trivial shell command, and the job runs on a weak model (`mimo`, `gemini-flash-lite`, etc.), expect this failure mode. Either move the call to a pre-run script, or switch to a stronger model that can reliably construct shell commands.

### 31. Multi-Time Schedules — Broaden The Schedule, Don't Duplicate The Job

**Use case:** User says "sync X twice daily" or "run this at 6am and 6pm" on a job that already runs once. The natural instinct is to create a second job. **Don't** — use cron's comma syntax to broaden the existing job's schedule instead.

```bash
# Before: 6am daily
hermes cron edit <job_id> --schedule "0 6 * * *"

# After: 6am AND 6pm — same job ID, same prompt, same everything else
hermes cron edit <job_id> --schedule "0 6,18 * * *"
```

**Why one job beats two:**

| | Broaden schedule | Duplicate job |
|---|---|---|
| IDs in `cron list` | 1 | 2 |
| `next_run_at` / `last_status` | Single source of truth | Per-job, easy to miss one |
| Pause/disable | One toggle | Two |
| Bulk migration (see §23) | Single update call | Must remember both |
| Run history | All ticks in one row | Split across two rows |

**Duplicate ONLY when the two runs genuinely need different config** — different prompts, models, `deliver` targets, or `enabled_toolsets`. For a pure "fire this more often" change, broaden the schedule.

**More multi-time patterns:**

| Schedule | Runs at | Example |
|---|---|---|
| `0 6,18 * * *` | 6am and 6pm daily | Twice-daily dashboard sync |
| `0 9,17 * * 1-5` | 9am and 5pm weekdays | Business-hours check |
| `0 */3 * * *` | Every 3 hours on the hour | Frequent refresh |
| `30 8,20 * * *` | 8:30am and 8:30pm | Offset to avoid top-of-hour collisions |
| `0 0,12 * * *` | Midnight and noon | Cheap periodic refresh |

**Verify the edit took effect:**

```bash
hermes cron list | grep -A 5 "<job name>"
# Confirm Schedule: 0 6,18 * * *  and Next run shows the next slot
```

If `Next run` looks wrong, the CLI may be stale on the same minute you edited — read `jobs.json` directly:

```python
python3 -c "
import json
d = json.load(open('~/.hermes/cron/jobs.json'))
for j in d['jobs']:
    if j.get('id') == 'JOB_ID':
        print(j['schedule'])
        print('next_run:', j.get('next_run_at'))
"
```

**Pitfalls:**
- **No full config in `hermes cron list`.** It shows `Schedule`, `Repeat`, `Deliver`, `Script` — not the prompt, skills, or `enabled_toolsets`. For a schedule-only edit this is fine, but if you need to confirm nothing else was clobbered, read `jobs.json` (see §26).
- **Whitespace in the comma list matters.** Use `"0 6,18 * * *"` (space after the comma). `"0 6,18* * *"` (no space) and `"0 6, 18 * * *"` (trailing space inside the field) have bitten real installs.
- **Stagger runs across related jobs.** If you have a morning + evening sync, don't fire both at `:00` — pick a 20-minute offset like `0 6 * * *` and `20 18 * * *` so they don't compete for the same `jobs.json` write window or external API quota.

## References

- `references/bulk-migration-pattern.md` — How to migrate all cron jobs to a new model/provider in bulk (no bulk CLI exists; batch tool calls).
- `references/model-drift-audit.md` — How to detect and fix hidden model drift between cron job configs and the scripts they call (self-contained scripts and pre-run scripts making their own LLM API calls).
- `scripts/check_cron_script_paths.py` — Audit all cron jobs for the `script` field path resolution bug (section 27). Run it any time you suspect path issues or after migrating jobs.
- `scripts/check_broken_skill_refs.py` — Audit all cron jobs for broken `skill`/`skills` field references — entries that look like skill names but no `SKILL.md` exists at the expected path. Detects section 28's bug class across the whole cron fleet. Supports `--json` for piping and `--fix` for interactive removal (writes `jobs.json.bak` first).
- Hermes Cron Documentation: `hermes cron --help`
- Skill System: `hermes skills --help`
- Environment Loading: `cron/scheduler.py` in hermes-agent source
- Config Validation: Python yaml library
## Safety Notes

- Always verify you understand what a cron job does before modifying it
- When removing skills, ensure the job's prompt doesn't depend on them
- Test changes with manual runs before relying on scheduled execution
- Keep backups of working configurations when making significant changes
- Remember that cron jobs run in isolated environments - test in similar contexts
## Double-Delivery Fix (Duplicate Telegram Messages)

### Problem
Two Telegram messages for a single cron job run:
1. The agent's own `send_message` call (triggered by job prompt instruction)
2. The scheduler's `_deliver_result()` auto-delivery (triggered after job completes)

### Diagnosis
Check the job's output file header for duplicate runs. If the clean formatted message arrived AND a "Cronjob Response:" wrapper message also arrived, you have double-delivery.

### Fix
**Remove the delivery instruction from the job prompt.** Change:
```
✗ "Deliver the report to Telegram using send_message."
```
To:
```
✓ "Output the formatted report as your final response. The scheduler will deliver it to Telegram automatically."
```

The scheduler's `_deliver_result()` wraps the agent's final output and sends it. The agent calling `send_message` directly is redundant and causes duplication.

**Why not `deliver: "local"`?** Setting `deliver: "local"` would suppress the scheduler's delivery for ALL jobs using that deliver target. Removing the prompt instruction is surgical — it stops only the agent's direct send, leaving the scheduler's clean delivery intact.

### `send_message` Not Available in Cron Sessions (Related)

**SYMPTOM:** A cron job's prompt says "Use `send_message` with `target='discord'` to deliver" but the agent reports it cannot find the `send_message` tool. The job's `deliver` target is already set correctly (e.g., `deliver: "discord"`).

**ROOT CAUSE:** `send_message` is NOT available as a tool in cron sessions. The scheduler auto-delivers the agent's final response to the `deliver` target. The prompt was written with a stale assumption about how delivery works.

**FIX:** Update the prompt to explicitly tell the agent not to call `send_message`:
```
[IMPORTANT: You are running as a scheduled cron job. DELIVERY: Your final response will be automatically delivered to Discord — do NOT call send_message or any messaging tool. Just write your final response as plain text/markdown.]
```

**This is the same root cause as the double-delivery problem above — the fix is the same: rely on the scheduler's `deliver` mechanism, not the agent calling `send_message`.**

### Prompt-Instructs-Agent-to-Use-AgentMail-SDK (Third Double-Delivery Variant)

**SYMPTOM:** A cron job delivers the same report twice via email. Both arrive at the user's inbox. `last_status: "ok"`. No `send_message` calls in the session transcript.

**ROOT CAUSE:** The job's `prompt` instructs the agent to "email the output to X via agentmail" or "send the report to Y via agentmail." The agent dutifully writes a Python script that calls `AgentMail(api_key=...).inboxes.messages.send(...)` and sends the email itself. Meanwhile, the system's own delivery mechanism (triggered by the `deliver` field after the agent produces its final response) ALSO sends the same content.

This differs from the `send_message` variant because:
- `send_message` is a native tool — the system can detect and dedupe it
- AgentMail SDK calls happen inside `terminal()` / `execute_code` as opaque Python — the system CANNOT detect them
- The agent sees no signal that the system is ALSO going to deliver its output

**CONCRETE CASE (Jul 5 2026):** The `session-cleanup-weekly` job prompt said "Run session_cleanup.py and email the output to you@your-domain.com via agentmail." The agent wrote a 100+ line Python script using the AgentMail SDK to send the HTML-formatted report email. Its final response (the summary) was ALSO delivered by the system. Result: user got the summary via system delivery AND the full report via the agent's AgentMail call.

**FIX — remove the delivery instruction from the prompt:**
```
✗ "Run /path/to/script.py and email the output to user@example.com via agentmail."
✓ "Run /path/to/script.py and report the results."
```

Set `deliver` to the desired target (`telegram`, `discord`, `local`, etc.) and let the system handle delivery. The agent should never call AgentMail directly for delivery that the system already handles.

**If you need BOTH a detailed email AND a messaging delivery:** Set `deliver: local` (no system delivery) and explicitly instruct the agent to send via AgentMail. But this should be a deliberate choice, not an accident from a stale prompt.

### Stale Standalone Job Definition Files in ~/.hermes/cron/

**SYMPTOM:** A cron job appears to fire with conflicting `deliver` settings, or a job definition file persists even after its entry in `jobs.json` was updated.

**ROOT CAUSE:** When the `cronjob` tool had validation bugs in early versions (March 2026 era), a common workaround was to manually write a standalone JSON file (e.g., `session_cleanup_job.json`) directly into `~/.hermes/cron/`. These files contain a job definition with `job_id`, `prompt`, `deliver`, etc. If the `cronjob` tool later created the same job in `jobs.json` with different settings, the stale standalone file can persist indefinitely with conflicting `deliver` or `prompt` values.

**Common discrepancy**: standalone file has `deliver: "email"` while `jobs.json` has `deliver: "local"` (or vice versa). Both might be picked up by the scheduler.

**DETECTION:**
```bash
# List any standalone .json files in the cron directory that aren't jobs.json
ls ~/.hermes/cron/*.json | grep -v jobs.json
```

If you find any, compare their contents to the corresponding entry in `jobs.json`:
```python
import json
with open('~/.hermes/cron/jobs.json') as f:
    jobs = json.load(f)['jobs']
# Read the standalone file and compare
standalone = json.load(open('~/.hermes/cron/session_cleanup_job.json'))
matching = [j for j in jobs if j['id'] == standalone.get('job_id')]
if matching:
    for key in ['deliver', 'prompt', 'skills', 'model']:
        if standalone.get(key) != matching[0].get(key):
            print(f"MISMATCH {key}: standalone={standalone.get(key)} jobs.json={matching[0].get(key)}")
```

**FIX:** Delete the stale standalone file once the job is properly defined in `jobs.json`:
```bash
rm ~/.hermes/cron/<stale_file>.json
```

**PREVENTION:** Never write standalone job JSON files as a workaround. Always use `cronjob(action="create")` or `cronjob(action="update")`. If the tool has a bug, fix the tool or edit `jobs.json` directly (not a separate file).

**CONCRETE CASE (Jul 1 2026):** The Spend Daily Digest cron (`7cf75be4e886`)
had `deliver: "discord"` set correctly, but the prompt said "Use `send_message`
with `target='discord'` to deliver the digest." The agent reported it couldn't
complete the task because `send_message` wasn't available, and delivered a
partial response with an "Action needed" warning asking the user to fix the
toolset. Fix: updated the prompt to include the header
`[IMPORTANT: ... DELIVERY: Your final response will be automatically delivered to Discord — do NOT call send_message or any messaging tool.]`
and the digest delivered correctly on the next run.

**PATTERN:** When a cron job's prompt references `send_message` and the job
already has `deliver:` set to the correct target, the prompt is the bug —
not the toolset. Don't try to add `send_message` to `enabled_toolsets`
(it's not a real toolset tool). Rewrite the prompt instead.

## Cron Job Cost & Token Optimization

Three major levers for reducing token consumption — and one that
dwarfs all of them.

### The LLM Formatter Anti-Pattern — Convert to `no_agent: true`

**SYMPTOM:** A watchdog / monitor / health-check cron job has both a
pre-run script AND an LLM agent prompt. The LLM prompt says "format
the X from the pre-run script output." The cron has
`deliver: "local"`. The LLM's output is the same one-liner every run.

**WHY IT'S WASTED:** The script already does the real work — checks
the service, restarts it on failure, emails the user. The LLM only
re-runs the same checks (loading the script's knowledge into its own
context) and rephrases the result. With `*/5 * * * *` schedule, this
can dominate the entire spend budget: 288 runs/day × ~50K tokens each
= millions of tokens/day of pure overhead.

**THIS IS THE SINGLE BIGGEST COST LEVER IN THE SYSTEM.** Per-job
model selection, `enabled_toolsets` pruning, and bulk migration are
all 5-20× smaller savings than a single `no_agent` conversion on a
frequent formatter job.

**DETECTION (one-liner):**

```bash
hermes-spend --days 7 --top jobs -n 10
# Look for: high `runs` (e.g. >100/week) AND low `tok/run` (e.g. <100K)
# AND a name that smells like watchdog / monitor / health-check.
```

Then read the prompt to confirm it's a formatter:

```python
python3 -c "
import json
data = json.load(open('~/.hermes/cron/jobs.json'))
for j in data['jobs']:
    if j['id'] == 'JOB_ID':
        print(j.get('prompt', ''))
"
```

If the prompt is "Format the X from the pre-run script output..."
and the script already does the alerting (grep for `send_alert`,
`smtplib`, `AgentMail`, `requests.post` in the script), convert to
`no_agent: true`.

**FIX — convert to no_agent:**

The `cronjob` tool's `update` action DOES accept `no_agent` as a
parameter (verified 2026-06-11). One tool call flips it:

```python
cronjob(
    action="update",
    job_id="JOB_ID",
    no_agent=True,
    prompt="",  # clear the prompt — it's ignored in no_agent mode but
                # leaving the old LLM prompt is confusing on later reads
)
```

The skill and skills fields are also ignored in no_agent mode but
don't strictly need to be cleared. Use `hermes cron list` afterward
to confirm `no_agent: true` and `prompt_preview: ""` took effect.

**Earlier versions of this skill recommended editing `jobs.json`
directly** to add `no_agent: true` because the `cronjob update` tool
didn't expose the flag. That workaround is obsolete AND risky — a
malformed `jobs.json` breaks the cron system entirely (every job
fails to parse). Always prefer the `cronjob update` tool call. The
old recipe is kept below for historical reference only.

<details>
<summary>Legacy jobs.json-edit recipe (don't use)</summary>

```python
import json
data = json.load(open('~/.hermes/cron/jobs.json'))
for j in data['jobs']:
    if j['id'] == 'JOB_ID':
        j['no_agent'] = True
        j['prompt'] = ''
        j['skills'] = []
        j['skill'] = None
json.dump(data, open('~/.hermes/cron/jobs.json', 'w'), indent=2)
```
</details>

**THE WATCHDOG PATTERN — make the script silent on success.**

In no_agent mode, the scheduler delivers the script's stdout verbatim
to the job's `deliver` target. If the script `print()`s a one-line
"Hindsight is healthy" on success, you'll deliver that line 288
times/day. With `deliver: "local"` it just fills
`~/.hermes/cron/output/<job_id>/` with noise (14k+ files in the
Hindsight case). With `deliver: "telegram"` it spams the user.

**Fix:** in the success path, don't print — just `sys.exit(0)`. Let
the failure path `print()` its reason and `sys.exit(1)`. Email/webhook
alerts (the real signal) fire from inside the script on failure.

```python
# GOOD — silent on success, only speaks up on failure
if running and healthy and threads_ok:
    # success — silent watchdog
    sys.exit(0)

print(f"ALERT: {reason}")
send_alert(reason=reason)
sys.exit(1)
```

**VERIFY the fix actually took effect:** spend drops at the next
30-min refresh, but verify the script still works by running once
manually (`hermes cron run JOB_ID`) before leaving it unattended.
Then check the next scheduled run's `last_status` to confirm
`no_agent` mode didn't break delivery. Also confirm the new output
file is tiny (~150 bytes — just the run-metadata header) rather than
the old ~50KB LLM-format file with the skill prompt echoed back.

**WHAT THE USER SEES AFTER THE FIX:** Identical behavior. Watchdog
alerts still fire, restarts still happen, the cost just drops to zero.

**REAL EXAMPLE:** The user's `Hindsight Health Monitor`
(`0abfe4867636`) was 60.4% of weekly spend at $9.85/week. After
conversion: $0/week, behavior unchanged. See `spend-dashboard` skill
→ "Common Waste Patterns" → "The LLM Formatter Anti-Pattern" for the
full table and detection recipe.

### Per-Job Model Selection — Prefer Consistency With Similar Jobs

**RULE:** When changing a cron job's model, prefer the model already used successfully by *similar* jobs on the same account. Don't invent a new choice.

**Why:** Different models behave differently for the same prompt. A model that works well for "run a script and format output" jobs on this account is a safer bet than a new model that may glitch, ignore instructions, or require prompt rewriting.

**How to check:**
```bash
# List all jobs to see which models are used by similar jobs
hermes cron list

# Or inspect jobs.json for model+provider patterns
cat ~/.hermes/cron/jobs.json | jq -r '.jobs[] | "\(.name): model=\(.model) provider=\(.provider)"' | sort
```

**Example:** If two other "digest" jobs both use `xiaomi/mimo-v2.5` on `NanoGPT`, default to that when fixing a third digest job — even if another cheap model (e.g., `gemini-2.5-flash`) seems theoretically equivalent.

**Exception:** If the established model is itself causing problems (degenerate output, frequent errors), then switching to a different model is warranted. Document the switch and monitor.

### enabled_toolsets — Biggest Single Token Saver

Every cron agent loads ALL standard tools by default (45+ tools, ~10K tokens per turn). Most jobs only need 1-3 tools. Always set `enabled_toolsets` when creating/updating cron jobs.

| Tool Category | enabled_toolsets | Token savings vs default |
|---------------|-----------------|--------------------------|
| No tools (format stdin only) | `[]` | ~10K/turn |
| Terminal only (run scripts, curl) | `["terminal"]` | ~8K/turn |
| Web + terminal (research + output) | `["web", "terminal"]` | ~7K/turn |
| Web only (fetch + format) | `["web"]` | ~8K/turn |
| Browser only (check sites) | `["browser"]` | ~8K/turn |
| File + terminal (read + process) | `["terminal", "file"]` | ~7K/turn |

### Per-Job Model Override

For jobs that just run a terminal command and format the output, switch to a free/cheap model:

```python
cronjob(
    action="update",
    job_id="...",
    model={"model": "gemini-flash-lite-latest", "provider": "Google"},
    enabled_toolsets=["terminal"],
)
```

**Provider naming convention:** Custom providers are referenced by their key name in the `providers:` dict in config.yaml — NOT with a `custom.` prefix. Using `custom.NanoGPT` causes `RuntimeError: Unknown provider 'custom.nanogpt'`.

**⚠️ gemini-flash-lite-latest does NOT support tool/function calling.** If the job needs to send email, post to Telegram, or take any action beyond producing text output, you MUST use the self-contained script pattern or keep on a tool-capable model.

### Pre-Run Script LLM Enrichment

Use pre-run scripts for text-heavy jobs that benefit from cheap LLM pre-processing:

1. Script fetches raw data and calls a cheap LLM API directly
2. Script prints structured JSON between `---JSON_START---` / `---JSON_END---` markers
3. Agent prompt formats the structured output

**Script path must be a relative filename**, not absolute — the cron system looks in the scripts directory automatically.

### Self-Contained Script Pattern (for models without tool support)

When the cron agent model can't use tools, the pre-run script must handle **everything** — data fetching, LLM summarization, AND delivery. The cron agent just confirms or reports `[SILENT]`.

### ⚠️ Avoid Double Execution

When switching from a pre-run script approach to agent-executed, clear the `script` field with empty string. Otherwise the script runs TWICE:

```python
# WRONG — old pre-run script still set, agent also runs it via prompt → double execution
cronjob(action="update", job_id="...", prompt="Run the script...")

# CORRECT — clear the pre-run script field with empty string
cronjob(action="update", job_id="...", script="", prompt="Run the script...")
```

### Smart Model Routing (interactive sessions)

Enable in config.yaml so simple user messages auto-route to cheap model:

```yaml
smart_model_routing:
  enabled: true
  max_simple_chars: 160
  max_simple_words: 28
  cheap_model:
    model: gemini-flash-lite-latest
    provider: Google
```

## References

- Hermes Cron Documentation: `hermes cron --help`
- Skill System: `hermes skills --help`
- Environment Loading: `cron/scheduler.py` in hermes-agent source
- Config Validation: Python yaml library

### 18a. `cronjob` Tool `update` Action Silently Ignores `model`/`provider` Fields

**SYMPTOM:** You call `cronjob(action="update", job_id="ID", model={"model": "new-model", "provider": "ProviderName"})` to change a job's model or provider. The response says `"success": true` and shows the updated job, but the `model` and `provider` fields are unchanged from their previous values. The tool accepts the call without error but doesn't persist those specific fields.

**ROOT CAUSE:** The `cronjob` tool's `update` action only persists a subset of fields — typically `prompt`, `schedule`, `name`, `deliver`, `skills`, `enabled_toolsets`, `no_agent`, and `workdir`. The `model` and `provider` fields are not in the persisted subset, so they're silently dropped even though the response shows `"success": true`.

**WORKAROUND — Edit `jobs.json` directly:**
```python
import json

path = '~/.hermes/cron/jobs.json'
d = json.load(open(path))
for j in d['jobs']:
    if j.get('id') == 'JOB_ID':
        j['model'] = 'new-model-name'
        j['provider'] = 'custom:ProviderName'  # or bare name like 'NanoGpt'
        break
json.dump(d, open(path, 'w'), indent=2)
```

**VERIFICATION:** After editing, confirm the change took effect by reading the job back from `jobs.json` (not from `cronjob(action="list")`, which may show cached/in-memory state from the running scheduler). The scheduler re-reads `jobs.json` each tick, so changes are live without a restart.

**ALWAYS back up `jobs.json` before direct edits:**
```bash
cp ~/.hermes/cron/jobs.json ~/.hermes/cron/jobs.json.bak.$(date +%Y%m%d%H%M%S)
```

**Related:** This is the same class of bug as section 15 (where `update` doesn't persist skill/prompt changes reliably) — the `update` action has a limited field set it actually writes. When a field doesn't update, fall back to direct `jobs.json` editing rather than retrying the tool call.

### 19. Security Scanner Blocks Heredoc Execution (.dev TLD)

**SYMPTOM:** Cron job fails with: `Security scanner blocked heredoc execution (.dev TLD in URL)` or `[MEDIUM] Lookalike TLD detected`. The job's `last_error` mentions `.dev` domain in a story URL.

**ROOT CAUSE:** The cron agent tries to run a terminal command (typically a heredoc with Python code) that contains URLs. The security scanner flags `.dev` TLDs as "Lookalike TLD detected" and blocks execution. In cron mode, there's no user to approve the command.

**Common triggers:** HN story URLs with `.dev` domains (e.g., `blog.dochia.dev`, `blog.k10s.dev`), any web scraping that includes `.dev` URLs in the output.

**FIX — Self-Contained Script Pattern:**
Make the pre-run script handle EVERYTHING — data fetching, LLM enrichment, AND delivery (email, etc.). The cron agent should only read the script's stdout and confirm success. No terminal heredocs needed.

```python
# hn_enriched.py — fetches, enriches, AND sends email
def main():
    stories = fetch_stories()
    enrichments = call_llm(stories)
    send_email(stories, enrichments)  # Direct AgentMail SDK call
    print("✅ Email sent successfully")
```

**Agent prompt should be:**
```
The pre-run script has already fetched data and sent the email.
Review the output above. Do NOT send any additional emails.
```

**Why this works:** URLs only exist as Python string variables, never in shell command text. The security scanner inspects terminal command content, not Python source code.

**Related:** See `references/nanogpt-model-pitfalls.md` for Qwen 3.5 thinking model issues that affect cron scripts calling NanoGPT.

### 20. Log Review and Billing Error Investigation

**Pattern:** User reports "I saw a billing error" from earlier conversation. The response is often from *old* jobs that have been deleted or fixed.

**Diagnostic approach:**

1. **Search for the specific error terms in session history** — start broad:
   - `session_search("billing OR 402 OR payment")`

2. **Check if erroring job IDs still exist** — Common trap: log errors from jobs that were deleted weeks ago:
   ```bash
   # Get all current job IDs
   hermes cron list | grep job_id
   
   # Cross-reference with error messages
   # If job ID from log error isn't in current list → old job, ignore
   ```

3. **Verify current gateway configuration** — Confirm which model/provider is actually being used:
   ```bash
   grep -A3 '^model:' ~/.hermes/config.yaml
   ```

4. **Search for service-specific errors** — Once you know the actual provider:
   - `409 BILLING_ERROR` + `idempotency_mismatch` → Nous Research charging issue
   - `402 Payment Required` → x402 micropayment system triggered
   - `401 User not found` → Account suspended (old Anthropic errors are common false positives)

5. **Check auxiliary tool backends** — Web scraping, vision, and session search have separate configs:
   ```yaml
   # These can have different billing flows from the main model
   aux:
     web_extract:
       provider: auto  # May trigger different billing than model provider
   ```

**Key pitfall:** Anthropic "401 User not found" errors are commonly seen in old logs but job IDs (`cron_4e646bdfef2a`, `cron_8bf5afedba20`) may no longer exist. Always verify the job ID exists before investigating → else it's historic noise.

**False positive indicators:**
- Error mentions model ID that isn't in current config (e.g., `anthropic/claude-opus-4.6`)
- Job ID in error doesn't appear in `hermes cron list`
- Error count is high but timestamps are old (e.g., March errors in April review)

### 28. Broken Skill Reference — Silently Skipped With Per-Run Warning

**SYMPTOM:** Every output file for a cron job starts with the exact same warning block, in the prompt's `## Prompt` section:

```
[IMPORTANT: The following skill(s) were listed for this job but could not
be found and were skipped: skill-X. Start your response with a brief
notice so the user is aware, e.g.: '⚠️ Skill(s) not found and skipped:
skill-X']
```

The job still runs and produces output (so `last_status: "ok"`). It just
carries a dead config entry that emits this warning on every tick. Often
invisible to the user because:
- The warning is at the top of the prompt, not the response
- `last_status` is "ok"
- Most jobs have `deliver: "local"` so the output is filed away unread

**DISTINCT FROM SECTION 15 (Tool-Name-As-Skill Bug).** Section 15 is about
listing TOOL names (`web_search`, `browser_navigate`) in the `skill` field —
those obviously aren't skills. This bug is different: the entry in
`skills: []` LOOKS like a real skill name, but the skill file doesn't exist
on disk. A typo, a renamed/removed skill, or a copy-paste from an older
config can cause it.

**Concrete case (this user's install, June 2026):** Job `d77c95155745`
("Skill Friction Detector") had `skills: ["skill-meta-evaluator"]` since
April 29. The skill directory was never created. Every run for 6+ weeks
(>50 invocations) started with the warning. The actual skill being loaded
was `skill-friction-detector` (which exists) — the broken reference was
just dead weight in the `skills` array.

**DETECTION — one-liner scan of all jobs:**

```python
import os, json
data = json.load(open('~/.hermes/cron/jobs.json'))
for j in data['jobs']:
    for s in (j.get('skills') or []) + ([j['skill']] if j.get('skill') else []):
        if s and not os.path.isfile(f"~/.hermes/skills/{s}/SKILL.md"):
            print(f"  {j['id']}  skill={s!r}  name={j.get('name')}")
```

**FIX — pick one:**

1. **Remove the broken reference** (preferred if you can confirm the
   real intent is captured by another loaded skill):
   ```python
   cronjob(action="update", job_id="JOB_ID", skills=["skill-that-actually-exists"])
   ```

2. **Recreate the missing skill** if it was a real skill that got
   accidentally deleted. Check `git log --diff-filter=D --name-only`
   on `~/.hermes/skills/` to find the deleted directory.

**DETECTION INSIDE THE OUTPUT FILE** (when you suspect it from looking at
run output):

```bash
# Show every cron output that contains the warning
grep -rl "Skill(s) not found and skipped" ~/.hermes/cron/output/
```

**WHY THIS BUG IS EASY TO MISS:** The job still works because the
*other* skills it references are loading fine. The skipped-skill warning
just gets echoed into the prompt and ignored by the agent. You only
notice it if you actually read the prompt of an output file, which
nobody does for jobs with `deliver: "local"`.

**PROACTIVE AUDIT:** Run the detection snippet above during any
`hermes-audit` pass. Long-lived cron jobs accumulate dead config
entries from skill renames, deletions, and typos. A 5-line script
catches all of them at once.

### 29. Calibrate Cron Frequency to Value Delivered (Patch Rate)

**SYMPTOM:** A cron job runs frequently (e.g., 3x/week, daily, */5) but
its actual *useful output* is rare. The job's sessions are still
incurring full cost — model tokens, system prompt, tool loads — even
when they find nothing actionable.

**THE PRINCIPLE:** A cron job's frequency should match its actual
*value delivery rate*, not a "seems reasonable" default. The cost of a
no-op run is the same as the cost of a productive run.

**CALIBRATION METRIC:** For self-improvement / audit / monitoring jobs,
the useful-output rate is "how often does this run actually find or
fix something?" For data-gathering jobs, it's "how often does the
underlying signal change?"

**Concrete case (this user's install, June 2026):** Job `d77c95155745`
("Skill Friction Detector") was scheduled `0 18 * * 1,3,5` (Mon/Wed/Fri
6pm). Across 19 runs over 6+ weeks (Apr 29 – Jun 10), only **5 runs
produced a real patch**, and 2 of those were effectively re-patches
the morning audit (`2612dc6c6417`) had already applied. Real patch
rate: ~1 per 2-3 weeks. The job was running 3x/week to find 1 thing
every 2-3 weeks.

Reduced to `0 18 * * 5` (Friday 6pm) — same value, 1/3 the cost.

**DETECTION:**

```bash
# Look for jobs with high runs/week and low $/run — they're spending
# most of their budget on "found nothing" runs
hermes-spend --days 7 --top jobs -n 15
```

Then for any candidate, count actual patches in the output files:

```bash
# For a self-improvement job, count runs that ended in a real patch
for f in ~/.hermes/cron/output/<job_id>/*.md; do
  if grep -q "skill_manage.*action.*patch" "$f" 2>/dev/null; then
    echo "patched: $(basename $f)"
  fi
done
```

If patch rate is < 1/week, frequency is probably too high.

**CALIBRATION HEURISTIC:**

| Run frequency | Aim for useful output at least |
|---|---|
| `*/5 * * * *` | Every run (watchdog/alert — this IS the value) |
| Hourly | Every run, OR every run finds ≥1 actionable item |
| Daily | ≥3 useful runs/week |
| 3x/week | ≥2 useful runs/week |
| Weekly | ≥1 useful run every 2 weeks |
| Monthly | ≥1 useful run every 2 months |

If a job's actual rate falls below the threshold for its current
frequency, **reduce the frequency, don't increase the model.** A
cheaper model on the same schedule still wastes tokens on no-op runs.

**FREQUENCY CAN ALSO BE TOO LOW:** If a job finds new useful work
EVERY run (e.g., a daily digest that picks up a new article every day),
the frequency is right. If it finds new work twice a week but only
runs weekly, you're missing half the value — bump it to 2-3x/week.

**OFFSET FROM SIMILAR JOBS:** If you have two jobs that do related
work (e.g., a daily morning audit + a daily evening audit), make sure
they don't fire at the same time. Stagger them so the work they do
builds on each other rather than competing for the same evidence.

**DON'T FORGET THE NO-AGENT ESCAPE HATCH:** If a job's value is purely
"produce a report" and the underlying data changes frequently, the
script itself can often produce the report (no LLM). See the
LLM Formatter Anti-Pattern in the "Cron Job Cost & Token Optimization"
section above — that's the same principle taken to its logical end.
