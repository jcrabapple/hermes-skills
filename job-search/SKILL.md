---
name: job-search
description: >-
  Search and aggregate remote job postings from multiple sources for support
  engineer, support manager, support lead, and related technical roles. Use when
  the user asks about finding a job, searching for remote work, job postings,
  "any openings?", or similar career/employment queries. Triggers on: job search,
  find me a job, remote work, job postings, job openings, job hunt, job board.
author: Hermes
tags: [jobs, remote, career, automation]
requires_env:
  - USER_EMAIL
---

# Job Search Skill

Search for remote support engineer job postings from multiple sources and aggregate results.

## ⚠️ Tested Approaches That Don't Work

> See [references/pitfalls.md](references/pitfalls.md) for the full list of
> tested approaches that fail: dead RSS feeds, broken Remotive search params,
> Jobicy control character issues, and why `scripts/search_jobs.py` cannot be used.

## Working Approach: Multi-Source Web Search + API + Browser

> For paywalled job boards that hide the company name, see
> [references/paywall-company-extraction.md](references/paywall-company-extraction.md)
> for JSON-LD extraction and cross-referencing techniques.

> See [references/multi-source-playbook.md](references/multi-source-playbook.md) for the
> expanded source list (Wellfound, Built In regional sites, direct ATS portals), 
> query patterns per source, role title expansion, and the end-to-end workflow 
> for "find me jobs in [domain]" requests.

> For **multi-category searches** (e.g. "find support engineer AND technical writer AND enterprise roles"),
> use parallel delegation. See [references/broad-search-delegation.md](references/broad-search-delegation.md)
> for the delegate_task pattern, subagent prompt templates, and dedup strategy.

Use a three-phase strategy:

### Phase 1: Web Search (Broad Discovery)

Use `web_search()` with targeted queries to discover current postings across all job boards:

```
Queries:
- "remote technical support engineer jobs 2026"
- "remote support engineer hiring now"
- "senior technical support engineer remote job"
- "site:remotive.com technical support engineer"
- "site:jobicy.com support engineer remote"
- "site:weworkremotely.com support engineer"
- "site:ziprecruiter.com remote technical support engineer"
```

Filter results for URLs pointing to individual job listings (not category pages).

### Phase 2: API Calls (Structured Data)

**Remotive API** — Use category filter, NOT search. Response has control chars — use `json.loads(raw, strict=False)`:
```python
import json
raw = curl_output["output"]
data = json.loads(raw, strict=False)  # strict=False required, control chars in descriptions
jobs = data.get("jobs", [])

# WORKS: Returns jobs by category
curl "https://remotive.com/api/remote-jobs?category=customer-service&limit=50"

# BROKEN: Returns 0 results
curl "https://remotive.com/api/remote-jobs?search=technical+support+engineer&limit=30"

# NOTE: customer-service category often yields 0-5 support engineer jobs.
# Web search with site:remotive.com is more reliable for finding Remotive listings.
```

**Jobicy API** — Returns RSS-in-JSON, parse with regex:
```python
# Fetch
curl "https://jobicy.com/api/v2/jobs?tag=technical-support&count=20"

# Parse with regex (json.loads fails due to control chars in descriptions)
# NOTE: json.loads(..., strict=False) also works as a fallback,
# but regex is more reliable for Jobicy's inconsistent JSON.
import re
raw = response_text
titles = re.findall(r'"title"\s*:\s*"([^"]+)"', raw)
links = re.findall(r'"link"\s*:\s*"([^"]+)"', raw)
pub_dates = re.findall(r'"pubDate"\s*:\s*"([^"]+)"', raw)
# First title/link is the channel itself, skip index 0
```

### Phase 3: Extract Individual Listings

Use `web_extract()` on individual job posting URLs found in Phase 1 & 2 to get full descriptions. Category/listing pages return summaries, not structured data — always target individual job URLs.

## Technical Interview Prep Feedback

> See [references/interview-prep-feedback.md](references/interview-prep-feedback.md)
> for the feedback framework when Jason practices technical interview answers,
> including OpenRouter-specific knowledge and common support interview topics.

## Exclusion-Based Searches (e.g., "without management experience")

When the user wants a title but excludes a common requirement, don't just filter — expand into alternative titles that inherently lack that requirement. See [references/title-expansion.md](references/title-expansion.md) for the strategy and alternative title mappings.

## Constraint-Based Pivot Searches

When the user rejects a listing for a specific reason (wrong shift, wrong location, bad company fit), immediately pivot to similar roles without that constraint. See [references/constraint-pivot-search.md](references/constraint-pivot-search.md) for the pivot workflow, exclusion query patterns, and a table of key employers in the Linux/cloud support space.

## Job Title Filter Keywords

```python
SUPPORT_KEYWORDS = [
    'support engineer', 'technical support', 'customer support',
    'help desk', 'helpdesk', 'it support', 'support specialist',
    'support analyst', 'application support', 'product support',
    'desktop support', 'support technician', 'support lead',
    'support operations', 'support manager', 'tech support',
]
```

Match against `title.lower()`. For broader catch, also check `description.lower()` for strong signals like "support engineer" or "technical support engineer".

## Output Format

Returns list of job dictionaries:
```python
{
    'title': 'Senior Technical Support Engineer',
    'company': 'Company Name',
    'url': 'https://example.com/job',
    'description': 'Brief description...',
    'source': 'remotive',
    'posted_date': '2024-01-15',
    'location': 'Remote'
}
```

### Date Filtering

When filtering to the last 24–48 hours, parse `posted_date` as `YYYY-MM-DD` and compare against `datetime.now() - timedelta(days=1)`. Skip jobs with no `posted_date` (treat as unknown age). On low-yield days with 0–3 results, still send the report — do not silently skip.

## Example

**Input:** User says "any remote support engineer jobs out there?"

**Output:**
```json
[
  {
    "title": "Senior Technical Support Engineer",
    "company": "DataDog",
    "url": "https://remotive.com/remote-jobs/senior-technical-support-engineer-1234",
    "description": "Provide technical support for our monitoring platform...",
    "source": "remotive",
    "posted_date": "2026-04-01",
    "location": "Remote (US)"
  }
]
```

## Email Sending (AgentMail)

In sandbox/cron, must manually load AgentMail credentials:

```python
import os

# Read .env dotfile for AGENTMAIL_API_KEY
with open(os.path.expanduser("~/.hermes/.env")) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip().strip('"').strip("'")

from agentmail import AgentMail

# Read API key explicitly - env var alone doesn't work
api_key = None
with open(os.path.expanduser("~/.hermes/.env")) as f:
    for line in f:
        line = line.strip()
        if line.startswith("AGENTMAIL_API_KEY="):
            api_key = line.split("=", 1)[1].strip().strip('"').strip("'")

client = AgentMail(api_key=api_key)
result = client.inboxes.list()
inbox = result.inboxes[0]  # you@example.com

msg = client.inboxes.messages.send(
    inbox_id=inbox.inbox_id,
    to="you@example.com",
    subject="📋 Daily Remote Support Engineer Jobs",
    text=report_body
)
```

## Gap Mitigation & Learning Resources

When a job search reveals skills gaps (e.g., user has strong Linux but no Kubernetes experience), provide targeted learning resources alongside the tailored resume. This is standard follow-up, not optional.

**Structure for learning resource recommendations:**
1. **Free/Self-paced** — Open-source tutorials, GitHub repos, interactive platforms (KillerCoda, freeCodeCamp)
2. **Paid/Structured** — Pluralsight, A Cloud Guru, KodeKloud, Udemy courses with specific instructor recommendations
3. **Hands-on labs** — Local tools for practice (Kind/Minikube for K8s, Docker Desktop, Vagrant)
4. **Recommended ramp path** — Week-by-week plan to reach "working knowledge" level (typically 2-4 weeks for infrastructure skills)
5. **Certification path** — If a relevant cert exists (CKA for K8s, AWS SA-A for cloud), mention it with cost and study time estimates

**When to proactively include learning resources:**
- JD lists a "working knowledge" or "nice-to-have" requirement the user lacks
- User explicitly asks about closing a gap ("how do I learn X?")
- The gap is closeable in 2-4 weeks with focused effort (not years of specialization)

**Obsidian job notes** should include the learning resources section under the gap assessment, so the user has everything in one place when they revisit the application.

## Pitfalls

- **Job listings may be removed by the time you check them.** Job boards (Lever, Wellfound, Remotive, Jobicy) frequently return stale or removed listings. Always verify a listing is still live by extracting the full job page — if the page returns 404, a "this job has been removed" notice, or redirects to a generic careers page, mark it as dead and skip it. Don't report dead listings to the user without noting they may be expired.
- **API rate limits and timeouts are common.** Remotive and Jobicy APIs may return empty results or time out under load. If an API fails, fall back to web_search with site-specific queries (e.g., `site:wellfound.com/jobs` or `site:builtin.com`).
- **Salary data is often missing or outdated.** Don't assume posted salary ranges are current — they may reflect the original posting, not the actual offer range. Note when salary data comes from the posting vs. estimation.
- **Duplicate listings across platforms.** The same role may appear on multiple job boards with slightly different titles or descriptions. Deduplicate by company name + role similarity before presenting to the user.
- **Indeed blocks automated access.** Indeed job listing pages (`indeed.com/viewjob?jk=...`) are protected by Cloudflare CAPTCHAs that block `curl`, `web_extract`, and browser automation. When a user shares an Indeed link, don't burn multiple tool calls trying to scrape it — immediately ask them to paste the key details (title, company, salary, location, description) and proceed from there. If you need the same job's details, search for it by title + company on other boards (LinkedIn, Glassdoor, ZipRecruiter) which are less aggressive with anti-bot protection.

## Cron Job Integration

```yaml
schedule: "0 9 * * *"  # Daily at 9 AM ET
deliver: email
prompt: |
  Use the job-search skill to find remote support engineer jobs posted in the last 24 hours.
  Send a formatted report to you@example.com with:
  - Job title
  - Company
  - Application URL
  - Brief description (first 200 chars)
  - Source
```

## Proven Sources (as of 2026-04-19)

| Source | API/Method | Status | Notes |
|--------|-----------|--------|-------|
| Remotive | `remotive.com/api/remote-jobs?category=customer-service` | ⚠️ Works | Use category filter, not search param. Low yield (0-5 support jobs). Use `json.loads(raw, strict=False)`. Web search `site:remotive.com` is more reliable. |
| Jobicy | `jobicy.com/api/v2/jobs?tag=technical-support` | ⚠️ Works (when it responds) | Parse with regex, not json.loads. **Can be slow to time out (>15s) — always use `timeout` parameter on subprocess calls and have a fallback.** If Jobicy times out, skip and rely on web_search + web_extract for that source. |
| Wellfound | `site:wellfound.com "senior technical support engineer" remote` | ✅ Works | High-quality listings, good salary data |
| Built In | web_search + web_extract | ✅ Works | Tech-focused, includes salary ranges |
| WWR | web_search discovery → web_extract individual listings | ✅ Works | No direct API; RSS broken |
| Remote Rocketship | web_search + web_extract | ✅ Works | Good aggregator with many listings |
| ZipRecruiter | web_search discovery | ✅ Works | Aggregator, good for salary ranges |
| LinkedIn Jobs | web_search discovery | ✅ Works | High volume, may need login for details |
