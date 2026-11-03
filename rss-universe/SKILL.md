---
name: rss-universe
description: Update Jason's RSS Universe directory site.
---

# RSS Universe directory (your-site.here.now)

## When to use

Jason asks to update the RSS Universe site with new apps/services, edit or remove cards,
change counts, or redeploy the site.

Living directory of RSS readers, tools, and standards. Source of truth:
`~/projects/rss-universe/index.html` (single-file static site, git-tracked).

## Cross-listed cards and the Mastodon/fediverse section (14)

Section 14 (`id="fediverse"`) was added at a reader's request (Oct 2026) and mostly
CROSS-LISTS cards that live in their home category. Rules:

- A cross-listed copy is the home card verbatim, with `id="fn-…"` dropped and
  `data-dup="1"` added: `<article class="card" data-dup="1">`. Never give a copy an fn- id
  (duplicate ids, and the strip would point at two cards).
- Counts: the hero stat and footer are UNIQUE apps = `grep -c '<article class="card"'`
  minus `grep -c 'data-dup'`. The category stat is the number of sections (14).
- `scripts/gen_feed.py` ignores `data-dup` cards, so copies never show as feed additions.
- New fediverse-relevant tools go in their home category first, then get a `data-dup` copy
  in 14 (or, if genuinely new and fediverse-native, live in 14 with an fn- id). When adding
  a section, also update: nav menu entry, hero category stat, README category line.
- Mastodon facts: every account/tag page has a native `.rss` feed (docs.joinmastodon.org
  /user/network/#syndication); verified against your-instance.example.

## Issue-suggestion intake (externally filed GitHub issues)

Suggestions arrive as GitHub issues on the repo. For each:

1. Read the issue body (`gh issue view N --json title,body,author,createdAt` — the
   `--comments`/plain-text form can return empty output; the JSON form always works).
2. Vet like any candidate (200 check, confirm the product exists as described) but SKIP the
   launched-before-the-previous-sweep rule — that gate is for proactive sweeps only;
   a user-submitted item Jason asked to add goes in even if it predates the last sweep.
3. Weigh small projects on substance, not stars: an actively maintained repo (recent push,
   real license, working install) qualifies even at low star count if it fills a gap the
   directory doesn't cover. A suggested product is self-promotion — verify the pricing and
   feature claims against the product's own site, not the issue body's description.
4. Pick the section by primary job: hosted/browser readers → 01 Web, self-hosted → 02,
   native apps → 03, feed generators → 05, cross-posting/POSSE platforms → 07, dev libs →
   10. A tool that straddles two sections goes where the RSS-relevant feature leads. Say
   which section you used in the issue comment so the reporter can redirect it.
5. Add the card per the sweep procedure (steps 6–10, including the feed-generation
   hands-on vet at step 5), then close the loop:
   `gh issue comment N --body <link to live site>` then
   `gh issue close N --reason completed`. Comment with the live-site URL, not the commit.
   Keep bare `&` out of comment bodies written inline (write "Desktop and mobile"): a
   literal ` & ` mid-command trips the terminal tool's backgrounding guard and the whole
   batch of comments/closures gets rejected — use a heredoc or drop the ampersand.

   NEVER close an issue before its card is verified present on the LIVE site. A
   batch that looked like 12 issues was actually 13: one issue got closed with a
   "now live" comment while its card was still missing, and only a full
   issue-number-to-card-name cross-check against the deployed HTML caught it. The
   issue count is whatever `gh issue list` says, never a number you carried in your
   head from an earlier list. Before closing anything, fetch the live HTML and
   assert every issue in the batch has its card:
   `assert all(names.count(n) == 1 for n in expected)` — then close. If a card is
   missing, add it, redeploy, and post a correction comment on any issue already
   closed in error.

## Issue monitor (cron)

A daily cron job checks the repo for new issues via a pre-run script
(`~/.hermes/scripts/rss_universe_issues.py`) and answers `[SILENT]` on
`NO_NEW_ISSUES`, so quiet days never ping. When asked whether anything is
open, don't trust a remembered count: `gh issue list --state open` is the
answer, and issue numbering can have gaps (#1/#2 deleted, #7 was a PR) —
check those individually rather than assuming the range is dense.

Running the pre-run script by hand is a safe probe ONLY if you read its
output and act on anything it prints: it MUTATES state on every run
(advances the `since` boundary, appends reported issue numbers to the
seen-set in `.rss_universe_issues_last`), so an ignored run can swallow a
new issue before the next cron tick ever sees it. The seen-set is the
durable protection (6h overlap window for GitHub list lag), so a manual
run is harmless when it returns `NO_NEW_ISSUES` and harmful otherwise.

When you handle an issue that the monitor has not yet reported (filed between
the last cron tick and now), add its number to the seen-set in
`.rss_universe_issues_last` yourself, then dry-run the script and require
`NO_NEW_ISSUES` — otherwise the next cron tick re-reports it as new and pings
Jason about an issue already closed.

## Update procedure (new apps/services sweep)

1. Research what launched or changed since the date in the hero badge (`updated <date>`).
   Search app-release coverage per category (Apple readers, Android, desktop, self-hosted,
   feed generation, read-it-later, dev tools).
2. VET every candidate before adding:
   - `curl -sIL -A "Mozilla/5.0" <url>` must return 200 — no exceptions; dead or parked
     domains stay off the site.
   - A Cloudflare bot-challenge 403 is NOT a dead domain: the site is live, bots just
     can't pass the interstitial. Verify in a real browser (the harness runs a real
     Chrome and can clear the challenge), then link the canonical URL. If the project
     has a GitHub repo, prefer the repo URL — it is always fetchable and it is where
     the code lives. A 403 with a "Just a moment..." body is a pass, not a fail.
   - Verify platform and pricing claims against primary sources, never the vendor's own
     marketing pages: download badges don't prove a storefront listing (a site-wide App
     Store link can fail the `itunes.apple.com/lookup` for the real country store —
     omit the platform from the card until the lookup returns a result). A self-submitted
     site's subpages can 404/410 while the homepage loads; pricing often lives on a
     compare/alternative page (`/en/<competitor>-alternative`) rather than /faq or /about.
   - Check the launch date: an item that launched BEFORE the previous sweep date stays off
     (it was already considered and excluded or should already exist). Only genuinely new
     since the last update qualifies.
   - Confirm the product actually exists as described (App Store/Play/GitHub release notes),
     not just a blog mention. For App Store apps, `https://itunes.apple.com/lookup?id=<id>&country=us`
     returns JSON with the real price, current version, release date and minimum OS —
     far better than scraping the storefront page. Use it to get prices right
     (many readers are free-with-IAP or a one-time purchase, not subscriptions).
   - Check existing cards for link rot and duplicates when the topic comes up: hit
     `https://api.github.com/repos/<owner>/<repo>` for each GitHub card URL. A 404 from the
     API while the browser URL still loads means the repo MOVED and the card is following a
     redirect — update it to the new owner. A redirecting old-org URL plus a card under the
     new-org URL is a duplicate entry (both render as the same product); drop the stale one.
     A card pointing at a project's docs/forum repo when the product is a binary app also
     warrants checking where the canonical link should lead.
3. REMOVALS are a sweep outcome too (dead/delisted products), and get their own commit
   separate from the additions commit. Delete the `<article>` line, drop its stale
   `id="fn-…"`, rebuild the strip around what remains, and update hero/footer counts (they
   go DOWN — recompute programmatically, don't reuse the old number). gen_feed.py emits a
   `Removed: X.` item from the removal commit automatically; feed ORDER still follows the
   same commit-then-generate rule. Verify the removal live by grepping the deployed HTML
   for the product name case-insensitively across the WHOLE page (nav, blurbs, other
   cards' text) — not just the card grid.

   A "product is gone" report means check every store the card claims, one by one —
   availability shrinks silently per store. A Chrome Web Store listing can resolve to a
   blank page (no title, no install button) when delisted while Edge/AMO still list it;
   an Edge listing can carry an explicit "no longer meets standards / may be removed";
   an AMO release page shows the last-release date. The card's browser line must match
   what all the stores actually show today, and an unmaintained MV2-only build (years
   without a release) isn't a recommendation a "verified live" directory stands behind
   even where it still installs.

4. Edit `index.html`: each entry is one `<article class="card">` line placed in its section's
   grid. Card shape:
   `<article class="card"><div class="card-head"><h3><a href="https://…" target="_blank" rel="noopener">Name</a></h3><div class="card-meta"><span class="chip paid|free|os|saas">…</span></div></div><p>One-sentence description with the differentiator.</p><span class="url">host.tld/path</span></article>`
   The chip CSS only defines four classes — `os`, `free`, `paid`, `saas` — so the label text
   varies but the class must be one of those. A hosted service with a trial but no ongoing
   free tier is `saas` + `paid`; "free tier" is only honest if something stays free.
4. Update content-change cards in place (new versions, new sync backends) — don't duplicate.
5. For feed-generation/conversion tools, EXERCISE the product before adding — paste a real
   profile/social URL and confirm it returns a parseable feed (RSS/Atom content-type,
   items present, sane refresh), and that native-feed surfacing works where claimed. A
   homepage's own claims are marketing; a working feed is the product. Verify pricing
   from the ToS/pricing page and set the chip accordingly ("free, tip-funded" → `free`).

   A NEW product that shares its name with a dead/removed one is a collision, not a
   return: check it launched AFTER the previous sweep (the gate still applies), flag the
   collision to Jason as a decision, and don't add it unilaterally.

6. Update the What's New strip under the hero (a `wn-card` per new entry, each linking to
   `#fn-<slug>`): replace the whole card batch with the current sweep's additions and
   REMOVE the `id="fn-…"` attributes from the previous batch's full cards — stale anchors
   silently dead-link the strip. EXCEPTION — same-day batches: when a second sweep lands
   the same day, fold BOTH batches into the strip (restore the earlier batch's `fn-` ids
   and add their mini-cards) so the blurb count equals the day's total additions. The
   site's own numbers must never contradict an announcement post about them: if the strip
   says 13 and a post says 15, the post links to a page that visibly disagrees. Before
   posting about an update, re-derive the day's total (current count minus count before
   the first batch of the day) and make strip, blurb and post all carry it. Each new full
   card also gets the matching `id="fn-<slug>"` attribute.

   Verify pairing before deploy: the set of `href="#fn-…"` targets must equal the set of
      `id="fn-…"` values, zero missing, zero orphans. The head blurb has TWO spans that must
      be updated together or mobile shows stale text: `.blurb-full` (desktop) and
      `.blurb-short` (mobile — displayed ≤720px, `white-space: nowrap` so it never wraps;
      keep it under ~26 chars or it overflows a 320px viewport). Build string replacements
      from text read out of the FILE, not from rendered terminal output — the file contains literal
      characters (a real em-dash in the blurb, for one) that a prior sed/grep display renders
      differently; keep asserts so a mismatch aborts before write instead of corrupting it.

   LONG BATCHES AND THE MOBILE STRIP: a 13-card batch stacks into one column at
   ≤720px and pushes the directory ~2000px down before any content. The mobile
   media query sets `.wn-grid { grid-template-columns: repeat(2, 1fr) }` with
   tighter card padding to keep the strip scannable. Verify after deploy at a
   320px viewport: check `mainTop` (distance to the first real section) and
   `document.documentElement.scrollWidth > window.innerWidth` (horizontal
   overflow). Note the harness can serve a STALE cached page — confirm the live
   HTML actually contains the new rule before trusting a measurement, and bust
   the cache with a unique `?nocache=<ms>` on every check.
7. Update the numbers: hero stat `<b>N</b> apps &amp; tools` must equal
   `grep -c '<article class="card"' index.html` minus the `data-dup` cross-listed copies, the footer "N apps, tools and standards,
   every link checked live on <date>" line, and the hero badge date. Count cards
   programmatically — never by feel.
8. Regenerate the changelog feed before deploying: `python3 scripts/gen_feed.py`
   (derives feed.xml from the git history of index.html; commits with no net
   card additions/removals are skipped).
   ORDER MATTERS: feed.xml reflects COMMITTED history only. Commit index.html first,
   THEN run gen_feed.py (item count must go up), then commit feed.xml. Running it
   before the HTML commit regenerates identical bytes — `git status` shows feed.xml
   unchanged and a naive push ships a stale changelog. Commit the regenerated feed.xml, then
   commit and push all changes — a local-only commit is invisible to issue
   reporters and they will file "no commit on the repo" comments (happened with
   b2f188e/issue #8). `git log origin/main..main` must be empty before closing
   the loop. README carries the same count — update it too, and verify it: the
   README count can drift from the HTML across sweeps since only the HTML has a
   programmatic source of truth.
9. Deploy with `python3 scripts/deploy.py` — it implements the here-now
   workspace API flow end to end (slug lookup, PUT, presigned uploads, finalize
   with retries) for both index.html and feed.xml, and asserts the workspace has
   exactly one publish so it can never target the wrong site.

   DANGER — slug confusion: the RSS Universe site lives in the rss WORKSPACE
   (org account) as slug `proud-hollow-p79v`; the label your-site.here.now
   maps to it. `waxen-thistle-ckbr` on the PERSONAL account is the Feed Gazette
   site (a different project). Looking up publishes WITHOUT the
   `X-HereNow-Account` org header returns the personal account's sites and will
   overwrite Feed Gazette. deploy.py pins ORG_ACCOUNT_ID and asserts, so don't
   bypass it.

   Manual fallback (workspace API flow): every call needs
   `Authorization: Bearer $(cat ~/.herenow/credentials)` AND
   `X-HereNow-Account: {org accountId}`. `GET /api/v1/publishes` (with the
   workspace header) → find the slug. `PUT /api/v1/publish/{slug}` with
   `files: [{path, size, contentType, hash}]` (feed.xml uses contentType
   `application/rss+xml; charset=utf-8`). PUT each presigned URL with the
   matching Content-Type and `--data-binary @file` — plain `-d` strips
   newlines. `POST /api/v1/publish/{slug}/finalize` with `{"versionId": ...}`
   as a curl `-d` argument; retries are idempotent (`replayed: true`).
10. Verify the LIVE url after deploy: download to a file first — `curl -sL -o
    /var~.hermes/cache/scratch/live.html "https://your-site.here.now/?nocache=$(date +%s)"`
    — then grep/count the FILE. Piping curl through terminal stdout truncates around
    50KB (the page is ~63KB), so a card count off that output reads ~77 instead of 107
    and looks like a bad deploy. Then grep for the new
    entry names, the new card count, and the date, plus
    `curl -sL "https://your-site.here.now/feed.xml"` for the new feed item.
    Finalize success does not guarantee the new version is what's being served;
    check the content itself. For the What's New strip, re-derive the
    mini-card/anchor pairing FROM THE LIVE HTML, not the local file — the
    deployed bytes are the only thing that counts. Note the label URL may lag
    the slug URL (waxen-thistle-ckbr.here.now) briefly on subpaths like
    /feed.xml while KV propagation settles; wait and retry before concluding
    failure.

## Site chrome edits (nav, layout, styling — no card changes)

Header/nav/styling edits follow the same commit → push → deploy.py → verify-live flow,
but skip the content steps:

- gen_feed.py will SKIP the commit when card count is unchanged — that is correct, not a
  bug; don't force a feed item for a chrome-only change.
- Verify the live HTML by downloading to a file and grepping for the changed markup
  (e.g. the new component, the count of its links, the removed old markup), plus
  `article.card` count unchanged.
- Behavior checks (menus, toggles) go through the browser against the LIVE url. Verify
  interactive state via DOM/hash (`element.open`, `location.hash`), never via
  `window.scrollY` — in the browser harness fragment navigation doesn't scroll and even
  `window.scrollTo` can hang the evaluate, on old and new pages alike; a stuck scrollY
  there is a harness quirk, not your regression. Confirm it's pre-existing by testing the
  pre-change live site before blaming new code.

Full API details: load the `here-now` skill and read its `references/REFERENCE.md`.
