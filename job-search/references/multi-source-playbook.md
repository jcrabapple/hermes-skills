# Multi-Source Job Search Playbook

## Expanded Source List (beyond the base skill)

The base job-search skill covers Remotive, Jobicy, and generic `site:` queries. This reference adds proven sources and query patterns discovered through active use.

### Wellfound (AngelList)

**Best for:** Startup roles, especially Series A-C. High-quality listings with salary data.

**Query patterns:**
```
site:wellfound.com "enterprise technical support engineer" remote
site:wellfound.com "senior solutions engineer" remote fintech
site:wellfound.com "support manager" OR "support lead" remote SaaS
site:wellfound.com "head of customer experience" remote
```

**Tip:** Wellfound listings often include salary ranges and funding stage. Always extract both.

**Direct application links:** Many Wellfound listings point to Ashby, Greenhouse, or Lever application portals. Always follow through to the direct application URL — it's more reliable than applying through Wellfound itself.

### Built In (Regional Sites)

**Best for:** Tech-focused roles with salary ranges. Better signal-to-noise than Indeed/LinkedIn.

**Regional sites:**
- `builtinsf.com` — San Francisco / Bay Area
- `builtinla.com` — Los Angeles
- `builtinaustin.com` — Austin
- `builtinboston.com` — Boston
- `builtincolorado.com` — Denver / Boulder
- `builtinseattle.com` — Seattle

**Query patterns:**
```
site:builtinsf.com "technical support manager" remote fintech
site:builtinla.com "solutions engineer" remote SaaS
site:builtinaustin.com "customer support manager" remote
site:builtinsf.com "senior solutions engineer" remote
```

**Tip:** Built In listings often include salary ranges that other boards omit. Prioritize these for comp research.

### Direct ATS Portals

Many companies apply through their own ATS (Ashby, Greenhouse, Lever). When you find a listing on an aggregator, always try to find the direct ATS link:

- **Ashby:** `jobs.ashbyhq.com/[company]/[job-id]`
- **Greenhouse:** `boards.greenhouse.com/[company]/jobs/[job-id]`
- **Lever:** `jobs.lever.co/[company]/[job-id]`

Direct ATS links are more reliable than aggregator redirects and let you track application status.

### Company Career Pages

For target companies, always check their careers page directly:
- `[company].com/careers`
- `[company].com/jobs`
- `careers.[company].com`

This catches listings that may not be syndicated to aggregators yet.

## Search Workflow for "Find me jobs in [domain]"

1. **Broad discovery:** Run 3-4 `web_search` queries across Wellfound + Built In regional sites + generic
2. **Extract listings:** Use `web_extract` on individual job URLs (not category pages)
3. **Salary research:** For each promising role, search `[company] [role] salary` to establish comp context
4. **Save to Obsidian:** Create a note per company in `Jobs/[Company]/` with full JD, fit assessment, tailored resume links, and application status
5. **Tailor resume:** Use the tailored-resume-generator skill for each high-priority role

## Role Title Expansion

When searching for a specific role type, include adjacent titles:

**CX Leadership:**
- "Head of Customer Experience"
- "Director of Customer Experience"
- "VP of Customer Experience"
- "Support Manager"
- "Technical Support Manager"
- "Support Lead"
- "Customer Experience Manager"

**Solutions Engineer:**
- "Solutions Engineer"
- "Solutions Architect"
- "Pre-Sales Engineer"
- "Sales Engineer"
- "Forward Deployed Engineer"
- "Customer Solutions Engineer"

**Senior IC Support:**
- "Senior Technical Support Engineer"
- "Enterprise Technical Support Engineer"
- "Staff Support Engineer"
- "Technical Account Manager"
- "Support Lead"

**Customer Success Engineer (CSE):**
- "Customer Success Engineer"
- "Technical Customer Success Engineer"
- "Customer Success Manager (technical)"
- "Customer Success Architect"
- "Customer Success Lead"
