# Paywalled Job Listing — Company Identification

Some job boards (e.g., Virtual Vocations) hide the company name behind a subscription paywall. The UI shows only "Company Name" / "Headquarters" / no hiring org. This guide covers techniques to extract the hidden company.

## Technique: Distinctive Phrase Search (Most Reliable Fallback)

When JSON-LD is empty/generic and the Apply button is gated, search for **unique phrases from the job description** — not generic terms. Pick 3-4 distinctive phrases that would only appear in this specific listing and combine them:

```
"customer datacenters" "on-call rotations" "Linux" "OpenStack" "Kubernetes" "IaaS"
```

This works because:
- Aggregators (Built In, SmartRecruiters, Himalayas, Remotive, jobera.com) scrape listings with the company name visible
- Multiple aggregators often have the same listing, giving you cross-verification
- Unique tech stack combinations (e.g., "OpenStack + Ceph + KVM + Nova/Neutron/Cinder") are effectively fingerprints for a specific company

**What makes a good distinctive phrase:**
- Specific tech stack combinations (not just "Linux" or "Kubernetes" alone)
- Unique responsibility descriptions ("lead incident calls", "shift-level technical leader")
- Customer/client names if mentioned
- Specific benefits or perks phrased unusually

**What to avoid:**
- Generic phrases like "technical support engineer" or "remote job" — too many matches
- Single tech terms — "Kubernetes" returns thousands of results

**Example (from a real session):**
Virtual Vocations hid a Mirantis listing. The description mentioned "Linux, OpenStack, Kubernetes" + "customer datacenters" + "on-call rotations" + "IaaS-related needs". Searching for those phrases returned the same role on SmartRecruiters, Built In, and Himalayas — all showing "Mirantis" clearly.

## Technique: JSON-LD Structured Data Extraction

Many job boards embed a `<script type="application/ld+json">` block with valid schema.org `JobPosting` markup — even on pages where the company name is redacted from the visible UI. The `hiringOrganization` field is often populated in the JSON.

### Browser Console Method (preferred)

1. Navigate to the paywalled job listing page using `browser_navigate()`
2. Extract the structured data with:

```javascript
document.querySelector('script[type="application/ld+json"]')?.textContent
```

3. Or use the longer-form variant to grab all script content:

```javascript
Array.from(document.querySelectorAll('script'))
  .map(s => s.textContent)
  .filter(t => t.includes('hiringOrganization'))
  .join('\n')
```

Pass the expression via `browser_console(expression=...)`.

### What to Look For

The JSON-LD `@type` is `JobPosting`. Key fields:

```json
{
  "@context": "https://schema.org/",
  "@type": "JobPosting",
  "hiringOrganization": {
    "@type": "Organization",
    "name": "Sweet Security Ltd."
  },
  "title": "Technical Support Engineer",
  "datePosted": "2026-05-05",
  "validThrough": "2026-06-05T00:00",
  "jobLocation": { ... },
  "applicantLocationRequirements": { "@type": "Country", "name": "USA" }
}
```

The `hiringOrganization.name` field is what you're after.

### Verification

Once you have the company name, cross-reference by searching:
- `"<company>" "<role>" careers apply` to find the official careers page
- `"<company>" greenhouse` or `"<company>" lever` to find their ATS portal
- The company's own careers page for the same posting

## Technique: Follow the Apply Link

Some paywalled boards still expose the external application URL in the page even when company details are hidden. Try:

- Clicking the "Apply" button via `browser_click()` — it may redirect to the employer's ATS (Greenhouse, Lever, etc.) revealing the company in the URL
- Inspecting anchor elements' `href` attributes for external links

## Technique: Cross-Index via Job ID

If you have the job ID from the paywalled site, search for it:

```
site:greenhouse.io "job ID"
site:linkedin.com "job description excerpt"
```

Other aggregators (ZipRecruiter, Indeed, Remote Rocketship) often scrape the same listings with the company name visible.

## Virtual Vocations Specific Workflow

Virtual Vocations is the most common paywalled board in this user's workflow. Follow this exact sequence when you encounter a `virtualvocations.com/job/...` URL:

### Step 1: Extract visible metadata first

`web_extract()` on the listing URL returns partial details (title, location, required skills, responsibilities). Save these — they're your distinctive phrases.

### Step 2: Try distinctive phrase search with what you have

Combine 3-4 phrases from the extracted content. For Virtual Vocations, the visible section usually includes:
- Required tech stack (e.g., "JavaScript, HTML, CSS, APIs")
- Tools (e.g., "Postman", "Zendesk", "Salesforce")
- Experience level (e.g., "4+ years", "B2B SaaS")
- Location constraint (e.g., "US East Coast")

Query pattern:
```
"<tech1>, <tech2>, <tech3>" "<tool1>" "<tool2>" "<experience>" "<location>" remote
```

If this returns 0 results, **do not stop** — proceed to Step 3.

### Step 3: Browser console JSON-LD extraction

Virtual Vocations often embeds JSON-LD even when the UI hides the company. Use browser tools:

1. `browser_navigate(url)` — load the paywalled page
2. `browser_console(expression='document.querySelector("script[type=\"application/ld+json\"]")?.textContent')` — grab the JSON-LD block
3. Parse the result for `hiringOrganization.name`

If JSON-LD is missing or `hiringOrganization.name` is empty/generic, proceed to Step 4.

### Step 4: Job ID cross-index search

Virtual Vocations URLs contain a numeric ID (e.g., `3055971`). Search for it:

```
site:greenhouse.io "3055971"
site:lever.co "3055971"
site:linkedin.com "3055971"
site:wellfound.com "3055971"
```

Also search the job title + a distinctive phrase combination on free aggregators:
```
"Technical Support Engineer" "JavaScript, HTML, CSS" "Postman" site:indeed.com
"Technical Support Engineer" "Zendesk" "Salesforce" site:glassdoor.com
```

### Step 5: Report what you found (even if incomplete)

If all techniques fail, tell the user:
- What you extracted (title, skills, location)
- Which techniques you tried
- That Virtual Vocations hides the company behind a subscription
- Offer to search for similar roles on free boards using the extracted requirements

**Never** just say "subscribe to Virtual Vocations" without attempting extraction first.

## Pitfalls

- **Not all paywalled job boards embed JSON-LD.** Some use server-rendered React data in different script blocks (`__NEXT_DATA__`, `__INITIAL_STATE__`, etc.). Check those as fallbacks.
- **JSON-LD may be present for SEO but incomplete.** Sometimes `hiringOrganization.name` is an empty string or generic placeholder — the board intentionally omits it from structured data too. In that case, fall through to the other techniques.
- **Company name in JSON-LD may be the legal entity name** (e.g., "Sweet Security Ltd.") rather than the brand name ("Sweet Security"). Adjust when searching.
- **Virtual Vocations Apply button may stay on the same page** without redirecting (it's gated behind login). In that case, rely on distinctive phrase search or JSON-LD.
