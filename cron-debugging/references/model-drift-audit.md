# Cron Job Model Drift Audit

Session reference: 2026-05-07 — discovered newsletter digest was hardcoded to Gemini Flash Lite while cron job config said Qwen 3.5 via NanoGPT.

## The Problem

A cron job's `model` and `provider` settings control which LLM the *agent* uses. But the pre-run script or self-contained script may **independently call a different LLM API** using hardcoded endpoints and API keys. This creates "model drift":

```
┌─────────────────────────────┐     ┌──────────────────────┐
│ Cron job config             │     │ Pre-run script       │
│ model:    Qwen 3.5          │     │ (hardcoded)          │
│ provider: NanoGPT           │     │ model: Gemini Flash  │
│                             │     │ url: googleapis.com  │
│ ↳ Agent formats output      │     │                      │
│   using Qwen 3.5            │     │ ↳ Summarizes data    │
│                             │     │   using Gemini       │
└─────────────────────────────┘     └──────────────────────┘
```

The cron job says one thing, the script does another. Both can pass independently.

## Detection — Two-Pronged Audit

### Prong 1: Check Cron Job List

```python
cronjob(action="list")
# Look at model + provider fields for every job
# Jobs with model: null inherit default — may or may not be what you want
```

All 24 LLM-using jobs should show:
```
model:    qwen/qwen3.5-397b-a17b-thinking
provider: NanoGPT
```

### Prong 2: Check Scripts for Hardcoded API Calls

The pre-run scripts (referenced in the `script` field of each cron job) are separate Python files. They can make their own API calls to any provider.

```bash
# Search for model names in scripts
grep -rl 'gemini\|claude\|gpt-4\|mistral' ~/.hermes/scripts/*.py

# Search for API endpoint URLs (by provider)
grep -rl 'generativelanguage.googleapis.com' ~/.hermes/scripts/*.py
grep -rl 'api.anthropic.com' ~/.hermes/scripts/*.py
grep -rl 'api.openai.com' ~/.hermes/scripts/*.py

# Search for API key references
grep -rl 'GEMINI_API_KEY\|GOOGLE_API_KEY\|ANTHROPIC_API_KEY' ~/.hermes/scripts/*.py
grep -rl 'OPENAI_API_KEY\|NANOGPT_API_KEY\|nano-gpt.com' ~/.hermes/scripts/*.py

# Search for model strings
grep -rl '"model":\|model = ' ~/.hermes/scripts/*.py | xargs grep -l 'qwen\|gemini\|claude\|gpt' 2>/dev/null
```

**Key signals in scripts:**
| Signal | What it means | Example |
|--------|---------------|---------|
| `generativelanguage.googleapis.com` | Google/Gemini API (hardcoded) | `hn_enriched.py`, `changedetection_enriched.py` |
| `api.anthropic.com` | Anthropic/Claude API | |
| `GEMINI_API_KEY` or `GOOGLE_API_KEY` | Using Google auth | |
| `"model": "gemini-flash-lite-latest"` | Specific Gemini model | Both enriched scripts |
| No `nano-gpt.com` or `OPENAI_API_KEY` | Not using NanoGPT | |
| `requests.post(` with a URL containing `chat/completions` | Making direct LLM call | Script's own API integration |

### What To Check Per Script Type

#### Self-contained scripts (the cron job itself is just a launcher)
These scripts do EVERYTHING — fetch, summarize, deliver. The cron agent just reports success.

Examples: `newsletter_digest.py`

Check:
- Which API endpoint does each API call go to?
- Which API key does it use?
- Does the model name match the expected target?
- Is the API key loaded from `~/.hermes/.env` or hardcoded?

#### Pre-run enrichment scripts (feed data to cron agent for formatting)
These scripts fetch raw data and use LLM to enrich it (add summaries, categories, etc.). The cron agent formats the enriched output for delivery.

Examples: `hn_enriched.py`, `changedetection_enriched.py`

Check:
- Same as self-contained scripts, but note: the script's LLM choice affects QUALITY but not delivery. If it fails, the cron agent may still produce output with missing fields.

#### Data-collection-only scripts (no LLM calls at all)
These just fetch data. No model drift risk.

Examples: `check_new_ai_models.py`, `openrouter_balance.py`, `nightly_backup.py`

## API Key Resolution Pattern

When rewriting a script to use a different provider, use the established key resolution order:

```
1. OPENAI_API_KEY from ~/.hermes/.env (NanoGPT)
2. NANOGPT_API_KEY from ~/.hermes/.env (NanoGPT fallback)
3. config.yaml custom_providers (fallback for anything not in .env)
```

The old Gemini pattern resolved through `config.yaml` -> `custom_providers[name=Google]` -> `GOOGLE_API_KEY`. The new pattern reads `.env` first.

## Tools vs Skills vs Scripts Triple Check

When debugging "why does this job use model X?", check all three:

1. **Cron job `model` field** — What the cron agent uses
2. **Cron job `script` field** — Path to a pre-run script
3. **Script content** — What the script does internally (may have own LLM calls)

A single job can have THREE different LLM interactions:
- The job's own model (for agent reasoning)
- The pre-run script's hardcoded LLM (for data enrichment)
- The self-contained script's hardcoded LLM (for everything)

## Migration Steps

When switching provider for a script:

1. **Identify all hardcoded references** in the script:
   - API endpoint URL
   - Model name
   - API key variable name
   - Key loading function
   - Error messages mentioning old provider

2. **Update the endpoint**:
   ```python
   # OLD
   GOOGLE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
   
   # NEW
   NANO_URL = "https://nano-gpt.com/api/v1/chat/completions"
   ```

3. **Update the key loader**:
   ```python
   # OLD
   def load_google_api_key():
       # read from config.yaml custom_providers[name=Google]
       
   # NEW
   def load_nano_api_key():
       # read OPENAI_API_KEY from .env, fallback to config.yaml
   ```

4. **Update the model name**:
   ```python
   # OLD
   "model": "gemini-flash-lite-latest"
   
   # NEW
   "model": "qwen/qwen3.5-397b-a17b-thinking"
   ```

5. **Update function names** (cosmetic but aids future maintenance):
   ```python
   # OLD
   def call_flash_lite(prompt):
   def parse_flash_lite_response(text, count):
   
   # NEW
   def call_qwen(prompt):
   def parse_qwen_response(text, count):
   ```

6. **Syntax-check**:
   ```bash
   python3 -c "import py_compile; py_compile.compile('script.py', doraise=True)"
   ```

7. **Test with a manual run**:
   ```bash
   python3 ~/.hermes/scripts/script.py
   ```

8. **Verify via AgentMail outbox** if the script sends email:
   ```bash
   python3 ~/.hermes/skills/agentmail/agentmail/scripts/agentmail_helper.py list-messages your-agent@agentmail.to --limit 5
   ```

## Concrete Example from May 7, 2026

Three scripts were hardcoded to Gemini Flash Lite while cron jobs used Qwen 3.5 via NanoGPT:

| Script | What it does | Gemini reference | Fix |
|--------|-------------|-----------------|-----|
| `newsletter_digest.py` | Self-contained: fetch 12 newsletters → summarize → email | `GOOGLE_URL`, `GEMINI_API_KEY`, `gemini-flash-lite-latest` | Switched to `NANO_URL`, `OPENAI_API_KEY`, `qwen/qwen3.5-397b-a17b-thinking` + 5 retries with exponential backoff |
| `hn_enriched.py` | Pre-run: fetch HN stories → Gemini summaries + categories | Same three references | Same three fix steps |
| `changedetection_enriched.py` | Pre-run: fetch CD page diffs → Gemini change summaries | Same three references | Same three fix steps |

The newsletter digest was the critical one because it ran its own pipeline. The other two were pre-run enrichment — if Gemini was down, the cron agent would still deliver output (just with empty summary fields).

## Prevention

1. **Audit all scripts after any provider migration** — don't just update cron job configs
2. **Search for all standard API endpoints** (`googleapis.com`, `anthropic.com`, `openai.com`, `nano-gpt.com`) across `~/.hermes/scripts/`
3. **Standardize key loading** — always prefer `.env` over `config.yaml` for scripts (avoids drift between config formats)
4. **Pin model names in scripts** rather than using `-latest` tags (prevents unexpected behavior from provider model updates)
5. **Add a comment header** to each script noting which model and provider it targets
