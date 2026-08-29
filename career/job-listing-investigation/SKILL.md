---
name: job-listing-investigation
description: Investigate job listings to identify the hiring company and find free alternative application channels, especially for paywalled or restricted job boards.
---

# Job Listing Investigation

## When to Use
- User provides a job listing URL from a paywalled/restricted board (e.g., Virtual Vocations, premium LinkedIn)
- User wants to know the company name behind an anonymous listing
- User wants to apply for free instead of paying for a subscription
- User needs to find the same job posted on other boards

## Workflow

### 1. Extract Available Metadata
Use `web_extract` on the provided URL to get:
- Job title
- Requirements/skills listed
- Any visible company info (may be hidden)
- Job ID if present

### 2. Search by Job ID
If a job ID is visible (e.g., "3055971"), search:
```
"<job-id>" "<job-title>"
```
This often finds cross-postings on other boards.

### 3. Search by Exact Keyword Combinations
Construct a search query from the most unique requirements:
```
"<job-title>" "<unique-skill-1>" "<unique-skill-2>" "<location-requirement>" remote
```
Example: `"Technical Support Engineer" "JavaScript, HTML, CSS" "Postman" "Zendesk" "Salesforce" "4+ years" "B2B SaaS" remote`

### 4. Identify the Company
- Look for consistent company names across search results
- Check job board company pages (e.g., Remote Rocketship company profiles)
- Cross-reference with the job description details

### 5. Find Free Application Channels
Once the company is identified:
- Search for the job on free boards: Indeed, LinkedIn Jobs (free to apply), Glassdoor, Built In, Remote Rocketship, Jobgether
- Look for direct company career pages (often linked from job boards)
- Check if the job is on the company's Lever/Breezy/Workable application page

### 6. Provide Direct Links
Return:
- Company name
- Direct application URL (if found)
- Free board URLs where the job is listed
- Any relevant notes about the application process or job quirks

## Pitfalls

- **Paywalled listings hide company name** - Virtual Vocations, premium LinkedIn Recruiter seats, etc. Use indirect search methods.
- **Job IDs are not universal** - A job ID on one board means nothing on another. Search by content, not ID.
- **Slight variations in postings** - Same job may have different titles or requirements across boards. Look for core requirement matches.
- **CAPTCHAs and rate limits** - Some boards (Indeed, LinkedIn) may block automated access. Use web_search instead of browser tools for these.
- **Application redirects** - Some "apply" links go through aggregators. Try to find the direct company career page for better tracking.

## Tools
- `web_extract` - for extracting content from job listing URLs
- `web_search` / `nanogpt_web_search` - for finding cross-postings and company info
- `browser_navigate` - only if interactive navigation is needed (rare)

## Output Format
```
Company: [Company Name]
Job Title: [Title]
Direct Apply: [URL if found]
Free Board Alternatives:
- [Board Name]: [URL]
- [Board Name]: [URL]

Notes: [any relevant details about the company, application process, or job quirks]
```
