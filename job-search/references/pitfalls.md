# Job Search Skill - Pitfalls & Workarounds

## Updated: 2026-03-28

## Pitfall 1: RSS Feeds Are Dead
All five RSS feed URLs return HTML pages, not XML:
- `weworkremotely.com/remote-job-rss-feed` → HTML landing page
- `remotive.com/remote-jobs/rss-feed` → HTML with JS
- `jobicy.com/jobs-rss-feed` → HTML/React app
- `workingnomads.com/jobs/rss/all` → HTML Angular app
- `remote.co` → Empty response via curl

**Never use RSS URLs directly.** Use APIs or web_search discovery.

## Pitfall 2: Remotive Search Param Returns Zero Results
```python
# BROKEN — returns {"jobs": []}
requests.get('https://remotive.com/api/remote-jobs?search=support+engineer')

# WORKS — returns jobs
requests.get('https://remotive.com/api/remote-jobs?category=customer-service&limit=50')
```

## Pitfall 3: Jobicy API JSON Has Control Characters
The Jobicy API returns JSON-wrapped RSS data, but description fields contain unescaped newlines/tabs that crash `json.loads()`.

```python
# BROKEN
data = json.loads(raw_output)  # JSONDecodeError: Invalid control character

# WORKS — regex extraction
titles = re.findall(r'"title"\s*:\s*"([^"]+)"', raw_output)
links = re.findall(r'"link"\s*:\s*"([^"]+)"', raw_output)
# Skip index 0 (channel metadata, not a job)
```

## Pitfall 4: web_extract Summarizes Category Pages
When you pass a job listing page URL (e.g., `weworkremotely.com/remote-jobs-technical-support`), `web_extract()` returns an LLM summary of the page, not structured job data.

**Always extract individual job posting URLs first** (via web_search or API), then use `web_extract()` on those specific URLs.

## Pitfall 5: scripts/search_jobs.py Is Broken
The script imports from `job_search.skills.job_search` which doesn't exist. The module path is wrong and the search functions referenced are not implemented. **Do not use the script.** Execute the search logic directly in the cron job prompt using `web_search` + API calls + `web_extract`.

## Pitfall 6: AgentMail in Sandbox Needs Manual env Loading
AgentMail doesn't pick up API keys from `~/.hermes/.env` automatically in cron/sandbox. Must manually read the dotfile:
```python
with open(os.path.expanduser("~/.hermes/.env")) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip().strip('"').strip("'")
```

## Pitfall 8: Jobicy API Can Time Out (>15s)

The Jobicy API is intermittently slow and can exceed standard `subprocess.run(timeout=15)` limits, crashing the script entirely. Observed timeout on 2026-04-30.

**Defensive pattern:**
```python
result = subprocess.run(
    ['curl', '-s', 'https://jobicy.com/api/v2/jobs?tag=technical-support&count=20'],
    capture_output=True, text=True, timeout=10  # use 10s to leave margin
)
```

**If Jobicy times out:**
- Catch `subprocess.TimeoutExpired`
- Skip Jobicy and note it in the run log
- Rely on `web_search` + `web_extract` for that source instead
- Do NOT let a single source timeout abort the entire search run

## Pitfall 7: Low Yield Days Are Normal
Not every day has new support engineer postings. On slow days, Remotive API might return 0-3 matching jobs total. The cron job should handle empty results gracefully (send a "no new postings today" message or use [SILENT]).
