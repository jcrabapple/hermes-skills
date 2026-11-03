---
name: gtm-lead-research
description: "Find GTM leads and contact info for local SMBs and trades."
---

# GTM Lead Research & SMB Contact Discovery

Use this skill when tasked with finding Go-To-Market (GTM) leads, ideal customer profiles (ICPs), business owners, and contact details (emails, phone numbers, LinkedIn, social profiles) for local SMBs, contractors, and non-tech businesses.

## Workflow Pipeline

### Phase 1: Business Discovery
1. **Define Criteria & Scrape Maps**: Use Google Maps scraper (`monid run -p damilo -e /google-maps-scraper` or similar) to find businesses by trade/industry and location.
2. **Filter Target ICP**: Filter for specific criteria (e.g., businesses with poor, outdated, or missing websites, low review count vs high rating).

### Phase 2: B2B Database Match (Apollo)
1. **Company/Owner Search**: Search Apollo (`apollo/mixed_people/api_search`) or enrich via `apollo/people/match`.
2. **Pitfall**: Local SMB trades (1–5 person shops) are frequently unlisted or lack direct email/LinkedIn on Apollo. If Apollo fails to find verified personal contacts, do NOT stop or assume the contact is impossible to find.

### Phase 3: Public Records & Web Synthesis (Fallback)
When B2B database lookups return empty or missing social/email info for local SMBs:
1. **Identify Owners & Licenses via State & Local Filings**:
   - **Virginia SCC & Local Business License PDFs**: Query Virginia State Corporation Commission (SCC) or local county license PDF rosters (e.g., Frederick County `buslicinfc.pdf`) for corporate officer names, LLC owners, and active license statuses (e.g. Class A Contractor #).
   - **Contractor & Trade Directories**: Search BuildZoom, National Contractor Index (NCI), BlueBook ProView, Procore, Manta, and MapQuest. These often list exact license numbers, corporate status, establishment years, revenue/employee estimates, and owner names (e.g. Larry Henry, Scott Fisher).
   - Search BBB (Better Business Bureau), YellowBook, or town business directories.
2. **Find Social & Contact Profiles via Web Search**:
   - Query targeted search strings: `"<Owner Name>" linkedin "<City ST>"`, `"<Company Name>" facebook "<City ST>"`.
   - **LinkedIn Work History Mining**: Search LinkedIn for owner/president/foreman profiles. Even when small shops don't have a company LinkedIn page, the owner's personal profile often lists exact prior commercial projects (e.g., Target, Home Depot, shopping centers), license tiers (Master Electrician, Class A), and employment history.
   - Search review mentions: `"Stillwell Heating" "Harpers Ferry" reviews owner OR contact`.
3. **Extract Direct Contact Info**:
   - Fetch basic company sites via `web_extract` to pull personal emails (e.g., comcast.net, gmail.net) or direct phone lines.

## Tool & Provider Pitfalls

### Phase 4: Prospect Demo Site Generation & Sales Call Pitch
When preparing cold call pitches for SMB prospects without a website:
1. **Gather Specific Credibility Signals**:
   - Years in business, state license numbers (e.g., VA Class A / Master Electrician), employee count, owner background, and notable past commercial projects from directory/LinkedIn research.
2. **Build Tailored HTML Demo Sites**:
   - Include a visible **DEMO SITE** banner at the top clarifying it's a preview created by the agency, linking back to the agency site.
   - Use industry-matched color palettes and dark/light UI tokens (e.g. steel/amber for electrical contractors, slate/electric blue for commercial contractors).
   - Pre-populate real business name, location, phone number, licensing info, services, and owner background.
3. **Publish & Verify**:
   - Host on static hosting (e.g. `here-now` skill via `publish.sh`) for instant shareable live URLs.
   - Verify live HTTP status before making the sales call.
   - Present the live preview URL during the cold call ("I noticed you don't have a website, so I built a live demo to show you what your business could look like online").

## Tool & Provider Pitfalls

- **TikHub API**: TikHub LinkedIn endpoints (`/api/v1/linkedin/*`) can return 400 errors under strict query schemas or parameter constraints. Fall back directly to Kagi `web_search` for LinkedIn URL discovery rather than blocking on API errors.
- **Local SMB Owners**: Owners of local trades businesses often do not maintain active B2B LinkedIn profiles or personal domain emails. Look for personal Facebook business pages, Nextdoor business listings, or local chamber of commerce directories.
