---
name: rss-to-static-site
description: "Turn RSS/Atom feeds into a static site with reader popups."
version: 1.0.0
---

# Rendering Feed Content as a Static Site

For "turn these RSS feeds into a website/page", "newspaper format", "tap a story and read
it there instead of leaving the site", "add a settings section so someone else can point it at
their own feeds", refreshing or re-styling any of those later, and packaging the finished site
for open source ("sanitize it and publish it as a repo so anyone can run it"). Expect these requests to
arrive as a series of follow-ups on an already-live site (themes, fonts, scroll behaviour, reader
mode, per-visitor config), so keep every change inside the generator and republish the same slug in
place. The output is a
static snapshot built by a generator script, not a live service (for feed cross-posting to
Mastodon/Bluesky/email see `feed-syndication-service`; for reading feeds into a report see
`rss-feeds`).

Reference implementation: `~/projects/feed-gazette/build.py` (BBC world + tech feeds,
broadsheet layout, reader popups, stdlib unittest + Playwright suites, GitHub Actions
CI + scheduled Pages deploy) publishing to `https://waxen-thistle-ckbr.here.now/` and
at `https://jcrabapple.github.io/feed-gazette/` and
open-sourced at `github.com/jcrabapple/feed-gazette` (MIT) — the public repo is the sanitized view of
that project, so compare the two if a session needs to see what "packaged" looks like.
Start from `templates/build_site.py` in this skill.

## Shape: one generator, one self-contained page

- `~/projects/<site>/build.py` fetches the feeds, extracts full article text, writes
  `site/index.html`, then the publish step uploads `site/`. Refresh = rebuild + republish.
- Never hand-edit the generated HTML. Every change belongs in the generator, or the next
  rebuild silently discards it.
- Bake the article data into the page rather than fetching it at read time (see below). The
  page is a snapshot: stamp the build time on the page and in the popup footer so nobody
  mistakes it for live content.

## Procedure

1. **Pull the feeds first, before designing.** Print item counts per feed and read a couple
   of summaries. Layout decisions (columns, how many images) follow from the real item count
   and summary length, not from a guess.
2. **Write the generator** with the standard library only (`urllib.request` +
   `xml.etree.ElementTree`); no dependency install for a script that may run on a cron box.
3. **Extract full article text per item at build time** and attach it to the item dict.
4. **Render one self-contained page**: inline CSS, inline JS, article data as an inline
   `<script type="application/json">`. Publish a single directory with `index.html` at its
   root.
5. **Publish and then verify the live bytes**, not the publish exit status:

```bash
/var~.hermes/skills/here-now/scripts/publish.sh site --slug <slug> --client hermes
sleep 5 && curl -s https://<slug>.here.now/ | grep -c 'art-link'
```

`--slug` updates the existing site in place (same URL for the user); without a saved API key
under `~/.herenow/credentials` the site is anonymous and expires in 24h, so check that first
if permanence matters. A clean `publish_result` line does not prove the new markup is being
served yet, so curl for a marker you added this run.

6. **Harden the generator before calling it cron-ready.** A dead or malformed feed must not kill the build — catch per feed and render a visible "unavailable" section, exit 0, so the refresh always ships the rest. Parse by root tag (RSS `item` vs Atom `entry`; Atom uses `rel="alternate"` links, `summary`/`content`, `published`/`updated`) and support ISO 8601 dates, or the README's "any feed" claim is false. Dedupe: identify a story by its normalized link path with query strings stripped (so utm-tagged syndicated copies collapse) or, when links differ across sites, by normalized title — and only for titles ≥25 chars, so generic headlines cannot false-match.
7. **Write the test suite before the README** — stdlib `unittest`, no dependencies, covering both parsers, date formats, extraction, dedupe, failure isolation, and escaping. Writing the escape tests is how you find the injection: feed-supplied hrefs render into `<a href>`, so a malicious feed can inject `javascript:` URLs. Route every link through a `safeLink`/`safe_link` filter (allow only http(s) and mailto, else `#`) on BOTH the server render and the client-side article builder, and neutralize it in the inline data JSON too.
8. **Offer the cron refresh** rather than assuming it: a daily/6-hourly job that reruns the
   generator and republishes the same slug, with `deliver` set to the platform the user wants
   the link on (bare `telegram`, not `origin`) and the model pinned so a future default change
   cannot drift-skip it. For open-sourced sites the zero-infra alternative is a GitHub Pages
   deploy from a scheduled workflow (build → upload artifact → deploy, on the same 6h cadence);
   if the repo also runs browser tests, scope that workflow's unittest discovery by pattern
   like the CI job — it runs the same import trap. Template and theme changes need no cron edit — the job reruns the
   generator, so the next tick republishes them; equally, anything not in the generator is lost
   on that tick.

## Full text: extract at build time, never in the browser

The story body is not in the feed. Feed summaries are typically the first paragraph only, so
a "read the full story here" popup built from feed data alone is a lie.

- What works on BBC-style SSR markup: isolate the `<main>...</main>` region (so nav, related
  stories and footers do not leak in), then collect every `<p>` whose `class` contains
  `Paragraph` (BBC ships `ssrcss-…-Paragraph`), stripping inline tags. Cap the paragraph
  count (~40) and keep the feed summary as the fallback.
- Run these per-article fetches through `ThreadPoolExecutor(max_workers=8)`; 30 articles
  serially is a needlessly slow rebuild.
- **Do not fetch articles from the browser at read time.** Cross-origin fetches of the source
  site are blocked by CORS, and the here.now proxy-route escape hatch drags in a
  `.herenow/proxy.json` manifest that must be re-uploaded on every update (the file list is
  replaced wholesale, so omitting it kills the routes). Build-time extraction has none of
  that surface and opens instantly with no network call.
- **Filter boilerplate out of extraction, and grade what remains.** Drop video-fallback lines ("This video can not be played"), image captions, promo blocks, and consecutive duplicate paragraphs, on both the build path and the browser path. Then label the popup by confidence: `Full story` (3+ paragraphs), `Partial story` (1-2), `Summary` (feed fallback only). Class-hash scraping breaks on a redesign, and a silent fallback turns that into a bug nobody notices.
- **Strip WordPress syndication footers at the text layer, in all their shapes.** A wide-syndication feed ships descriptions ending `... appeared first on <Site>.` bare, as `The post <TITLE> appeared first on <Site>.` (which repeats the headline you just rendered), or mid-paragraph after a `[…]` truncation marker. Cut the `appeared first` tail first, then cut a sentence-boundary-anchored `The post ...` lead-in (match it only at text start or after `.!?]'"`), and drop a paragraph ENTIRELY when the footer was nearly all of it — keeping a 10-char stub reads as garbage in the page. The sentence-boundary anchor is what keeps a story genuinely about the post office from being truncated. Verify by grepping the live page for `appeared first on` and `The post `, and expect the first pass to miss the mid-paragraph variant — that one only shows up against real served HTML.
- **Give the browser-side fetch chain an article-text fallback past the relays.** `https://r.jina.ai/<full-article-url>` returns clean pre-extracted text with CORS headers, works when both public relays are degraded, and needs its own paragraph splitter because it comes back as markdown (strip heading/backlink lines). Keep it last in the chain, with the same 15s timeout as the relays, and add it to the relay disclosure copy — it sees the article URL too.
- **Race the backends, do not walk them.** After the direct attempt, fire every backend at once with `Promise.any` of `tryFetchText(url).then(extractParas, () => [])` — the first backend returning real paragraphs wins, and a 200-with-error-body from a degraded relay loses by yielding 0 paragraphs. Serial chains with per-hop 15s timeouts take ~50s of sequential failure when every backend is degraded; the race settles in the time of the fastest healthy one (measured ~600ms cold). Note the tradeoff before enabling it: racing triples requests per uncached tap, and Jina's anonymous tier is ~20 req/min.
- **Cache the winner client-side and prefetch.** Store fetched paragraphs in `localStorage` under `gazette-ft-<hash of article url>` with a 12h TTL (warm taps skip the network entirely); after the edition renders, prefetch the top ~2 stories per section through a small (~2-wide) idle pool so the most-tapped articles are warm before the tap.
- **Resolve the confidence kicker at open time, not only in the fetch callback.** When a cached/prefetched article already has paragraphs, the kicker must be set from them in the open path; if it is only assigned inside the lazy-fetch completion, warm opens draw the full text with an empty kicker — and add the prefetch warm-up test to the suite, because a synchronous-path-only test misses it.

## Reader-mode popup rules

- Use a native `<dialog>` + `showModal()`. Esc-to-close and the focus trap come free; do not
  hand-roll an overlay.
- **Never give that dialog `position: relative` (or `static`).** A global `* { margin: 0 }` reset
  plus a positioning override defeats the UA's fixed-centred modal placement, so the dialog lays
  out in document flow at the end of the page and the browser scrolls it into view. The user sees
  "the page jumped back to the top and I lost my place" and reports it as a scroll bug. Leave the
  dialog's `position` to the UA; if it must be set, `position: fixed`.
- Save and restore the background scroll anyway: capture `window.scrollY` before `showModal()`
  and `window.scrollTo(0, savedY)` immediately after. Closing must use `dlg.close()` — never a
  re-render, which resets scroll as a side effect.
- **Scroll restore must be owned by ONE shared mechanism, not by an open path.** When a later
  feature adds a second way to open the reader (a resolver hook for custom editions, a search
  result, a deep link), move the save/restore into the shared open/close functions or a single
  module-level store (`window.__gazetteScrollY`). If each open path writes its own guard, the
  one without it leaves the position unset and close restores to 0 — the original fix looks
  done while the newer path still throws the reader back to the top.
- Keep a real `href` on each headline and intercept the click (`preventDefault`) — but only for unmodified left clicks. Bail out of the handler on any modifier key (`e.metaKey || e.ctrlKey || e.shiftKey || e.altKey`) or non-primary button; otherwise cmd-click cannot open the source in a new tab and the user reads the popup hijack as broken link behavior.
- Put `data-idx` on the headline and the excerpt, both opening the same entry; the index keys
  into the inline JSON blob.
- Backdrop-tap close must test `e.target === dlg` (clicks on inner content bubble to the
  dialog too, so a looser test closes it while the reader is scrolling).
- Inject scraped text with `textContent`, never `innerHTML`.
- Mobile: give the dialog `width: 100%; max-width: none; height: 100dvh` under 640px,
  otherwise it renders as a cramped floating box with the page visible behind it.
- Mobile close affordance: a bare corner × is untappable — 44px circular bordered
  button on desktop; under 640px make it a fixed FAB bottom-right (56px, ink fill)
  offset above the popup's footer bar. Measurement-based verification recipe: the
  `mobile-web-layout` skill, close-targets section.
- Never reserve layout space for an empty search-status line (`min-height` on a
  usually-empty div) — it renders a permanent blank gap between the toolbar and
  the first section and gets reported as a broken mobile layout. Hide it with
  `:empty { display: none; }` and carry the spacing in a margin applied only when
  it has content.
- Keep a `Read at <source> →` link in the popup footer so the original is always one tap away.

## Themes and fonts: paper, dark, e-ink

These sites ship three themes cycled from one small button in the dateline bar, plus a second button
cycling the typeface. Keep every colour in CSS custom properties at the top of the template and
scope the overrides to `html[data-theme="…"]`; a hardcoded hex left in a component rule is what
makes the next theme leak the previous palette. Full palettes, the pre-paint snippet, the toggle JS
and the font switcher: `references/themes.md`.

- The font switcher is the same machinery on a second attribute: `--font-head` / `--font-body`
  variables, `html[data-font="…"]` overrides, one cycling button next to the theme button, the same
  pre-paint script and the same `localStorage` treatment. Keep the two attributes independent so
  every theme × font combination works, and expect a `grep -n 'font-family'` sweep to be part of the
  change: the declarations that get missed are the small ones (the reader's close button, dateline
  micro-type, drop caps), and a font that applies to headlines but not body copy reads as broken.

- Persist the choice in `localStorage` and re-apply it with a tiny inline script in `<head>`,
  before the stylesheet links. Applying the theme after load flashes the light theme on every
  navigation.
- Route the easily-forgotten surfaces through variables too: multi-column rules, figure borders,
  `dialog::backdrop`, the dialog shadow, and the per-theme image filter (`sepia(…)` on paper,
  `grayscale(1)` on e-ink).
- E-ink is not inverted dark mode: pure `#000` on `#fff`, no `box-shadow` anywhere, images
  grayscale, and a hard 1-2px black border wherever the paper theme used a shadow or hairline.
- Dark keeps the warm cast (`#191612` paper, `#e8e0d0` ink). A neutral `#111`/`#eee` pair reads
  as a generic app rather than the same newspaper at night.
- Paper is the absence of the attribute, not `data-theme="paper"`, so the default has one code
  path and stale storage still renders correctly.

## Per-visitor editions (Settings panel)

When the user wants others to use the page as an actual reader ("my friend wants to read their
own feeds in this"), do not convert the build into a live service. Keep the server-built page as
the default and add an opt-in client-side mode: the visitor's feed list lives in `localStorage`,
so every reader gets an independent edition with no backend and the cron job keeps republishing
the default one unchanged.

- Engage the client-side path only when saved feeds exist; otherwise the static baked-in edition
  stands and anonymous visitors see exactly what the cron built.
- Custom feeds are fetched **in the browser**, which means CORS: try a direct `fetch` first (some big feeds — BBC, hnrss — send CORS headers and never need a relay), then a relay chain `allorigins → codetabs` with a 15s timeout each. Render per-feed failure in place, never drop the section. Do not relay-hop when a host refuses relays: some feed hosts (hnrss) block public-relay egress IPs specifically while direct curl works — no second relay fixes that, so the UI error must say the source is unreachable, not "relay down".
- Disclose the relay chain and its privacy cost in the settings copy itself: relay services see the URLs of the visitor's custom feeds and of every article they open. The user wants that stated on the page, not buried in the README.
- **Cap the edition and pool the fetches.** Enforce the same limits at build config, in Settings, in OPML import (with a truncation notice), and in shared hashes: a hard cap on feed count (~20) and on the serialized URL length (~2048 chars, the browser navigation limit). Visitor editions fetch through a small concurrency pool (~4), not one fetch per feed fired simultaneously.
- **A shared edition link must preview, never overwrite.** Opening another reader's `#feeds=` link renders a visible preview banner ("Preview only — your settings are untouched") with explicit "Use this edition" and "Dismiss" buttons; only "Use" writes `localStorage`. Writing on load is the clearest data-loss bug this design can have — the recipient's own curated edition vanishes with no undo.
- Publish the reader's data through a resolver hook rather than forking the popup code: the static
  `open()` checks `typeof window.__gazetteResolve === 'function'`, calls it, and falls back to the
  inline JSON when the call returns nothing — it delegates to a live handler when the item is
  flagged. One popup, two data sources.
- **The fallback key is the resolver's return value, not its existence.** A hook defined
  unconditionally in the custom-edition script exists even when no custom edition is loaded, and
  resolves static articles to `undefined` — every popup on the default edition silently does
  - Test the default edition AND a custom edition through the popup after touching this hook; a
    custom-mode-only pass passes while the main page is broken.
  - **In CI/browser tests, wait on a state change, not on an element the static page already has.**
    The fixture page's own articles exist before the custom edition loads, so `wait_for_selector
    ("#sections article")` matches instantly and the test races the edition fetch; wait for the
    edition's distinguishing signal (its section label text, then assert content) instead.
- Put a timeout (AbortController + `setTimeout`, ~15s, cleared in `finally`) on every
  browser-side fetch of a feed or article page through a public relay. A degraded relay returns
  slowly or with a stub body, and an untimed fetch leaves the popup spinning on
  "Loading full story…" forever instead of settling to the summary with a visible failure
  message.
- State the relay dependency and its failure mode in the settings copy itself. An edition built on
  a third-party relay is a real limitation; the user wants it disclosed on the page, not buried.
- For offline reading add a service worker generated per build with a versioned cache name (bump it on every rebuild or stale assets serve forever). Cache-first for fonts, stale-while-revalidate for the page. It only works because the whole article corpus is baked into the HTML — a reader-mode popup that lazy-fetches article bodies cannot be offline.
- **Installable PWA** = that service worker + `manifest.webmanifest` + an `icons/` dir, all written into `site/` by the build (`write_pwa_assets(out)`; icons live in the repo at `icons/` and get `shutil.copytree`'d). Rules that matter:
  - Every manifest URL is relative (`id`/`start_url`/`scope` = `./`, icon `src` = `icons/…`). The same build ships to a domain root (here.now) AND `/<repo>/` on GitHub Pages; a leading `/` breaks install on Pages. Pin this with a unit test.
  - Icons: 192 + 512 `purpose: any`, 192 + 512 `purpose: maskable` (art shrunk to ~78% on a full-bleed background so a circle mask clips nothing), 180px `apple-touch-icon`. Generate from an SVG with `magick -density 300 icon.svg -resize 512x512 -depth 8 -strip`; check the maskable one through a circle mask with vision before shipping.
  - Add the manifest + icons to the SW `CORE` precache so a home-screen launch works offline, and add a unit test that every CORE entry exists in the output.
  - `theme-color` must follow the reading theme: keep a `THEME_COLORS` dict matching `--paper`, set the meta in the pre-paint `<head>` script (else dark/e-ink flash the paper-coloured status bar) and in the theme toggle.
  - Verify install with CDP, not by eye: `Page.getAppManifest` errors and `Page.getInstallabilityErrors`. pytest-playwright contexts are incognito (`in-incognito` is expected, filter it); for a clean live check use `launch_persistent_context(tmpdir)`, then go offline and open a story in the reader.
  - here.now uploads subdirectories fine (icons/ served 200). GitHub Pages needs the scheduled/push workflow to finish (~25s) before the new files stop 404ing, so do not read an early 404 there as a bug.
- Working engine (dual-mode detection, relay fallback, RSS+Atom parse, section render, resolver
  hooks, browser verification recipe): `references/client-side-editions.md`.

## Packaging for open source

That request arrives as one more follow-up on the same generator. The code is rarely the problem —
the local crutches around it are. Sanitize before `git init`, not after.

- **Account for every path in the working tree first.** The leaky ones are never the code: the
  publish-state dir (`.herenow/` holds an API claim token and the proxy manifest), the generated
  output (`site/`), and the refresh/cron script the user keeps under `~/.hermes/scripts/` with
  absolute paths and the publish slug baked in. Gitignore the first two with a one-line comment
  saying why the state dir must never be committed; keep the refresh script out of the repo entirely
  and let the README describe the refresh generically instead. Repo = generator + example config + docs.
- **Genericize every hardcoded string**: feed list, masthead title, tagline, and source-specific copy
  (`Read at <source>`, `Reset to <source> defaults`). Feeds move to an optional `feeds.json` beside
  the script, with a committed `feeds.example.json` as the template and the real `feeds.json`
  gitignored — shipping your own edition's config is not the point of the release.
- **Keep ONE feed list.** The client-side edition engine needs the same defaults as the generator, so
  the JS block must not carry a second copy: give it a `__DEFAULT_FEEDS__` placeholder and substitute
  at render time — `feeds_script = SCRIPT.replace("__DEFAULT_FEEDS__", json.dumps([{"n": n, "u": u}
  for n, u in FEEDS]))` — then interpolate `{feeds_script}` into the template. Two hand-maintained
  lists drift the first time one is edited, and the drift stays invisible until a visitor resets
  their edition.
- **Write the README against the real limitations, not the pitch**: extraction is tuned to the source
  markup it was built against, visitor editions ride a third-party relay that some sites refuse, and
  the page is a snapshot refreshed by a cron. "Works with any feed" is the first claim a reader
  trips over. MIT LICENSE in the user's name; no self-congratulatory copy on the page or the README.
- **Then publish, and verify from the API rather than the push output:**

```bash
cd ~/projects/<site> && git init -q -b main && git add -A && git status --short   # this list IS the release
GITHUB_TOKEN=$(grep "^GITHUB_TOKEN=" ~/.hermes/.env | head -1 | cut -d= -f2 | tr -d '\n\r')
curl -s -X POST -H "Authorization: token $GITHUB_TOKEN" https://api.github.com/user/repos \
  -d '{"name":"<repo>","description":"...","private":false,"has_wiki":false}' \
  | python3 -c "import sys,json; r=json.load(sys.stdin); print(r.get('full_name') or r)"
git remote add origin git@github.com:<user>/<repo>.git && git push -q -u origin main
curl -s -H "Authorization: token $GITHUB_TOKEN" https://api.github.com/repos/<user>/<repo>/contents/ \
  | python3 -c "import sys,json; print([f['name'] for f in json.load(sys.stdin)])"
```

  Add the remote over SSH, never an HTTPS remote with an embedded token — the push then works
  regardless of the PAT's scope limits. Do not pass `"auto_init": true` when pushing an existing
  local repo (the remote's own initial commit makes the first push unrelated history). `git push`
  exiting 0 says nothing about what is public, so list the contents and check `license.spdx_id` on
  the repo object before telling the user it is live. (Repo/PR mechanics for this account live in the
  user-owned `github-workflow` skill; the commands above are the self-contained path.)

## Pitfalls

- Decode entities to a fixed point (loop `html.unescape`-style passes until the string stops changing, capped at ~4). Some feeds ship double- or triple-encoded text (`you&amp;#8217;re`, `&amp;amp;#39;`); a single pass renders the residue as literal text on the page. Apply the same passes to feed descriptions, titles, and extracted paragraphs alike — and strip literal backslash escapes (`\'`, `\"`) that some feeds carry inside quoted speech.
- Escape the inline JSON: `json.dumps(data).replace("</", "<\\/")`. A paragraph containing
  `</script>` otherwise terminates the block and kills all the page's JS.
- `write_file` refuses to overwrite a generator that was not read in the current session; run
  `read_file` on it first, then rewrite wholesale.
- Keep the generator's HTML/CSS in plain (non-f) strings: doubling every CSS brace inside an
  f-string is where this kind of template silently breaks. For a large JS block, hoist it to a
  module-level `r'''...'''` constant and interpolate it with a single `{BLOCK}` placeholder — the
  raw string keeps JS regexes (`\s+`, `\d`) intact and the braces stay single. After rebuilding,
  grep the built HTML for a marker string from that block: defining the constant but forgetting
  the placeholder yields a page that silently lacks the script.
- Paywall/metered sources will extract the teaser only, if anything. Check what came back for
  one article before wiring up all of them.
- Zero stories is a different failure from a failed fetch. Before touching the parser or the relay
  when a feed renders empty, check the source: `curl -sL <feed-url> | wc -c` and
  `grep -c '<item>'`. Publishers legitimately serve a header-only stub while regenerating (arXiv
  does), so both the feed and your code are fine and the bug is your choice of test feed. Model
  empty and failed as two distinct UI states so the next reader can tell them apart too.
- Bylines and author names sit outside the paragraph stream; if the design needs them, extract
  them separately rather than assuming the first paragraph covers it.
- A wholesale template rewrite silently drops CSS for classes the markup still uses: a
  `<figure class="art-fig">` with no `.art-fig` rule renders unstyled and nothing errors. After
  rebuilding the template, list the `class` attributes in the generator's markup strings and
  confirm each has a rule before publishing.
- Not every element is styled by a rule you kept. Do not assume a rewrite preserved a rule just
  because the markup still references it — check the CSS, not the intent.
- **Assert UI text case-insensitively.** Rendered labels are often CSS-uppercased
  (`text-transform: uppercase`), so an exact-case Playwright assertion (`"Partial story"`) fails
  against DOM text that reads `PARTIAL STORY` even though the feature works. Compare
  `page.inner_text(sel).lower()`, or the bug report is a test artifact.
- A relay-fetch fallback chain test can pass for the wrong reason: fixture stories sharing one
  article link get clustered/deduped, so the "second feed's" story may already be gone via the
  link key. The dedupe key strips query strings, so fixture items must differ in PATH
  (`article-extra-1.html`, not `article.html?x=1`) — query-only variation collapses every
  filler item into one cluster and the page shrinks to unscrollable, which then fails any
  scroll test with a confusing "page not tall enough".

## Verification

Run `python -m unittest discover -s tests -p 'test_<name>.py'` before every rebuild, and wire a
GitHub Actions workflow running the suite on two Python versions. **Scope unittest discovery by
pattern whenever `tests/` also holds pytest browser tests** — bare `discover -s tests` imports the
pytest/playwright modules into the stdlib job and the Pages deploy job alike, and both fail on an
import error that has nothing to do with the code. Pushing workflow files over the SSH remote
works even when the PAT lacks the `workflow` scope (the scope only gates API/HTTPS pushes), so
commit CI from the start instead of skipping it.

Add a Playwright suite (`pytest tests/browser`) once the page has interactive state — shared
links, OPML, search, settings. Serve fixtures from a local HTTP server started in a fixture so
nothing depends on the network, and **test the relay fallback chain by stubbing `window.fetch`
with a queue** that returns canned responses per URL: asserting the order (direct → relay 1 →
relay 2) is impossible against a live relay, and live-relay tests flake with the relay itself.
Give the browser suite its own CI job (Chromium) and remember the release deploy runs the
stdlib suite too — keep its discovery command scoped the same way.

All items extracted, not most: the generator prints `full text: N/M articles`, so a partial
run is visible in its own output before publishing. Then `curl` the live URL and count the
markup markers you expect (one per story) plus the dialog element, and open one story to
confirm the popup shows many paragraphs rather than the single-paragraph summary.

For anything interactive (theme, font, settings, reader), verify in a real browser and read the
resulting state back rather than eyeballing the markup:

- Click the control once per option inside one `js()` call and read
  `getComputedStyle(<element>).fontFamily.split(',')[0]` (or the colour vars) at each step — this is
  what proves the attribute→CSS wiring, and it catches a family that reached the headline but not
  the body. Click one step past the last option to prove the cycle wraps back to the default.
- Then store a non-default value, reload, and check the attribute is already applied before the
  button's JS runs: that is the only test of the pre-paint script, and it is the failure the user
  actually notices (a flash of the wrong theme/font on every navigation).
- **Measure fetch latency against the loading-note disappearance, never the kicker.** Once the kicker resolves at open time it is non-empty before the fetch starts, so a settle-wait keyed on it returns instantly and reports a bogus number (a few hundred ms for a fetch that was still in flight). Wait until the popup's `.loading-note` is gone, or paragraphs > 1, then read the timer. Also re-navigate before measuring: the browser session's tab can fall back to `about:blank` between calls, and a stale `js()` read against it silently reports empty page state.
- **Write the JS for `js()` as a raw Python string** (`r"""…"""`). In a non-raw block Python turns an
  escape sequence inside a JS string literal (`join('\n')`) into a real newline and the eval dies
  with `SyntaxError: Invalid or unexpected token` — which looks like a bug in the page. Join results
  with a plain separator (`' || '`) rather than an escape sequence.
- **Playwright scroll tests: express every expression as an IIFE that returns the value.**
  `page.evaluate("window.scrollTo(0, 600) || window.scrollY")` returns the scrollTo result, not
  the position; `page.evaluate("(() => { window.scrollTo(0, y); return window.scrollY; })()")`
  is the reliable form. `window.scrollTo` also CLAMPS to the real scroll range
  (`scrollHeight - innerHeight`) — a fixture page in three columns may only have ~150px of
  scroll, so compute the target as `Math.min(600, scrollHeight - innerHeight)` and assert the
  measured value, not a hardcoded 600.
- A Playwright `click()` auto-scrolls the target into view first, so the scroll position at
  click time is not the position you just set. For open/restore tests, capture `scrollY`
  AFTER the click (that is what the reader saved) and assert the position equals it after
  close — asserting the pre-click value fails on pages shorter than the offset you scrolled to.
