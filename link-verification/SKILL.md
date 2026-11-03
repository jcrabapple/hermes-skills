---
name: link-verification
description: Verify external links before publishing pages or sites.
---

# Link Verification

Check every external link before publishing a page or sending a digest that carries URLs. A dead link on a published page is a failed action for every reader, and it is cheap to catch before deploy.

## When to use

- Building or publishing any HTML page or site with outbound links (here.now sites, blog posts, dashboards, r/Feed).
- A curl or web_extract check returns 403 or 404 and you need to decide: dead link or bot-blocking?
- Digest-style deliverables and published posts (cron reports, newsletters, weekly posts, social posts) that cite URLs. In a post or digest the citations ARE the deliverable's provenance, so a link you cannot confirm is a claim you cannot make.

## Workflow

1. Collect the URLs from the built page (not just the source, in case of templating):

   ```bash
   grep -oE 'href="https?://[^"]+"' index.html | sed 's/href="//;s/"//' | sort -u > urls.txt
   ```

2. Check each with GET and a real browser UA. Some sites reject HEAD; some reject curl's default UA.

   ```bash
   for url in $(cat urls.txt); do
     code=$(curl -sL -o /dev/null -w "%{http_code}" \
       -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36" \
       --max-time 25 "$url")
     echo "$code  $url"
   done
   ```

3. Classify each status:
   - `200` — fine.
   - `403` — ambiguous. WAF/CDN bot-blocking (Cloudflare, campus security) or datacenter-IP blocks. NOT evidence the page is dead. Confirm the page exists via web_search (results containing the URL) or a real browser, then ship it. If you already pulled the page's text earlier in the same task (`web_extract` returned its body, or a browser snapshot rendered it), that IS the confirmation: a later curl 403 is the WAF, not a regression. Wire copy, the Federal Register, and federal agency pages (recall notices, inspection guidance, press releases) 403 bare curl systematically, so expect a band of them in any news/policy citation list and don't spend calls re-checking each one.
   - `404` / `410` — genuinely dead. Find the replacement with web_search (page title + site name) or by checking the org's current site structure, patch the page, re-verify.
   - `301/302` — fine when using `-L`; the request followed to the final page.

4. Re-run the check on any URL you changed. Then publish. If the page is time-sensitive (deadlines, prices, availability), add a "checked <date>" footer so readers know the snapshot age.

## Pitfalls

- **Don't re-litigate URLs you already read.** When the deliverable is a report or digest whose citations you fetched while researching, a URL you extracted earlier in the task is live by construction. Run the curl sweep on the citations whose body you never pulled; flagging or silently dropping a source because a fresh curl returned 403 strips working provenance out of the deliverable.
- **Cite the page you read, not the identifier.** Publisher DOIs (`doi.org/10.…`) and paywalled journal links 403 bot traffic routinely, so a sweep can never confirm them even though the paper is real. Link the journal landing page, the institution's newsroom post, or an abstract page whose body you extracted: a 200 keeps the sweep meaningful and proves a reader can reach the source. Dropping the citation entirely is worse than linking the alternate page that resolves.
- **Site-wide 403 is different from a per-link 404.** If every path on a domain 403s (observed: niche.com, wvu.edu, hub.wvu.edu), the domain blocks curl wholesale. Treat those links as unverifiable-via-curl, confirm the specific pages with web_search, and move on. Do not report them as dead.
- **One 404 among many ambiguous 403s is the real signal.** Example: wvu.edu/cost-aid 404'd while every other WVU path 403'd; the 404 was genuine and the org had moved the page (now hub.wvu.edu/types-of-aid/grants/wvu-guarantee). A lone 404 in a domain that otherwise blocks curl is worth chasing; treat it as dead and find the moved page.
- Use `-sL`, not a bare HEAD or GET: a raw 301 on a moved page is not a failure, and HEAD is frequently rejected.
- The browser UA string matters; swap in a mobile UA if the desktop one still 403s, but do not over-invest — web_search is the fast confirmation path.
- When the page is for someone else (family, clients), verify harder. One dead link undermines the whole deliverable.
- Keep the verify step separate from the build: run it right before publish, on the final HTML, so edits made after the last check are still covered.

## Overlaps

- Recovering content FROM a blocked page (not verifying it) is `blocked-page-recovery`.
- Choosing the right tool to extract page content is `web-content-extraction`.
