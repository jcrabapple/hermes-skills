# Broad Search Delegation Pattern

When the user asks for a **multi-category job search** (e.g. "find me technical support engineer, enterprise support, and technical writer jobs"), use `delegate_task` with parallel subagents instead of sequential `web_search` calls.

## Why

- Each category requires 5-8 web searches + extractions → 15-24+ tool calls sequentially
- Parallel delegation completes all categories in ~7 minutes vs. 15-20 minutes sequentially
- Each subagent gets its own context window, so intermediate results don't flood the parent

## How

Spawn 3 subagents (max concurrent) via `delegate_task(tasks=[...])`:

```
Each subagent gets:
- goal: "Search for remote [CATEGORY] jobs paying $X+. Find 8-10 postings. Extract: title, company, salary, URL, description."
- context: User's background, salary threshold, location preference, specific sources to try
- toolsets: ["web", "search", "browser"]
```

## Category Prompt Template

For each category, include in the subagent's context:
1. **Role titles to search** — primary + adjacent titles (see title-expansion.md)
2. **Salary floor** — explicit minimum (e.g. "$110k+")
3. **Sources** — Wellfound, Built In, ZipRecruiter, LinkedIn, Glassdoor, Remotive API, Jobicy API
4. **User background** — current role, key skills, years of experience (so subagent can assess fit)
5. **Output format** — structured list with title, company, salary range, URL, brief description, fit notes

## Combining Results

After all subagents return:
1. Deduplicate by company name (same role may appear on multiple boards)
2. Group by category
3. Add a "Top Picks" section mapping results to the user's specific background
4. Present as a single consolidated report

## Pitfalls

- Don't exceed 3 parallel subagents (configured max for this user)
- Subagents can't access parent memory — pass all relevant context (user background, salary threshold, preferences) in the `context` field
- Some subagents will find overlapping companies across categories — dedup in the parent after results return
- Jobicy API frequently times out — if a subagent hits a 504, it should skip and fall back to web_search (already documented in base skill)
