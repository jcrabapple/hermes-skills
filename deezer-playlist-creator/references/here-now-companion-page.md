# Companion here.now share page

Standing deliverable: every Deezer playlist for Jason gets a shareable static here.now page so people who don't use Deezer (or any streaming service) can still explore the playlist. Reference builds: 2000s Alt Rock Revival → frosty-entry-6rx3.here.now; Autumn Vibes → amber-lemon-shj5.here.now; Norwegian Sad Girl Pop → noble-flame-4k85.here.now; Hexed & Haunted → verdant-epoch-d9qz.here.now.

Load the `here-now` and `modern-web-guidance` skills before building.

## Data (public API, no auth)

- The user often pastes `link.deezer.com/s/...` short links. Resolve them first (`curl -sI` → `location:` header, parse the `playlist-<id>` out of the utm_content/dest params) — never build from the short link directly.
- `GET /playlist/{id}?limit=100` gives per-track `title`, primary artist name, `album.cover_xl`, duration in seconds, and `link` (deep track URL). One request feeds the whole page ONLY for playlists ≤100 tracks — the public API silently truncates larger playlists at 100. Paginate with `GET /playlist/{id}/tracks?limit=100&index=N` until a page comes back empty, and compare the fetched count against the playlist's `nb_tracks` before building (a 124-track page built from 100 fetched tracks is missing an entire artist's section).
- Resize covers free by swapping the size token in the CDN URL: `https://cdn-images.dzcdn.net/images/cover/{hash}/1000x1000-000000-80-0-0.jpg` → `350x350-000000-80-0-0.jpg` (also 250/500).
- Group tracks by primary artist. When re-rendering from a saved track JSON, seed the playlist page from that file; otherwise fetch fresh.

## Page content (all four are the point of the request)

1. **Artwork** — mosaic hero of real album covers (not AI-generated art) + each band's cover next to its tracks
2. **Artist and track names** grouped by band, with durations
3. **Playlist link** as a CTA button near the top, repeated in the footer
4. **Non-subscriber path** — explicit note that every track link plays as a free 30-second browser preview with no account, plus a bandcamp.com/search link; band names double as search terms

## Design conventions (self-contained, single `index.html`)

- Dark mixtape-poster look, but THEME IT TO THE PLAYLIST'S VIBE, don't reuse a fixed palette: a 2000s alt-rock revival page wears punk red with system-ui sans; a dreamy folk/emo autumn page wears warm amber/brown with a serif stack. Match the music, not the previous build.
- `clamp()` display title; `aspect-ratio: 1/1` + explicit width/height attributes on every cover (no CLS); `loading="lazy"` on below-fold images only, NEVER on the above-fold mosaic tiles (LCP). Give the first mosaic tile `fetchpriority="high"`.
- Mosaic tile count: a fixed grid (e.g. 6 columns) needs a tile count that divides evenly. Per-artist tiles can dedupe below the target when several of an artist's tracks share one cover — don't assert an image count you didn't verify. Build the mosaic from the deduped per-artist cover set, then pad from the deduped pool of per-track covers NOT already in the artist set, then shuffle.
- One slugify (`&` → 'and', then `[^a-z0-9]+ → '-'`) applied identically to section ids AND toc hrefs. Raw artist names in hrefs break anchors — "Meet Me @ The Altar" produced `#band-meet-me-@-the-altar`.
- Generate section ids in a single pass over the built sections. A two-pass regex replacement assigned a counter that started one section early and gave the first section a DUPLICATE id. Build ids inline per section instead.
- OG meta tags (title, description, `og:image` = one real cover) for good unfurls in Discord/iMessage/Mastodon. here.now injects its own OG tags too; yours complement them.
- Normalize the Deezer playlist title before rendering: Deezer auto-titles use em dashes ("New Discoveries — <date>") and the lint fails on any dash in copy. Replace ' — ' with ': ' in the rendered H1/`<title>`/directory card, keep the blurb as your own dash-free copy.
- Verify artist-section counts against the DISTINCT artists in the source data (an artist with a single track still gets its own section, so sections == distinct artist names, not a guessed count).

## Pipeline

1. Generate `index.html` with `scripts/build_mixtape.py` (in the skill): `python3 build_mixtape.py <tracks.json> <out_dir> <config.json>`. Config holds accent colors, blurb, H1 markup, mosaic seed. Use it instead of hand-writing HTML. Mosaic is always 24 tiles, which fills 6×4 on desktop and 4×6 on phones with complete rows (30 tiles left a 4+2 orphan row on phones, which Jason caught). Copy must have no em- or en-dashes (SOUL.md); write the blurb yourself rather than pasting the Deezer description, which often has dashes. Pick a new accent per playlist that isn't taken: punk-red #e03c3c, porch-amber #d97a28, nordic-ice #7fe0d4, because-women plum #c98af0, emo-revival sun #f5c542, new-discoveries lime #b5e853, hexed ecto-green #8ef0b3. The subdir is the site root
2. Lint locally with `html.parser.HTMLParser`: assert `<title>` present, section ids unique, every TOC anchor resolves to a section id, section/track counts match the source data, and the image count matches what you actually built (mosaic tiles + band art)
3. Publish `publish.sh {dir} --client hermes` (auth comes from `~/.herenow/credentials`); keep terminal timeout ≤ 600s so it stays a foreground command
4. Verify the live site in a browser on a cache-busting URL (`?v=2`) on a FRESH navigation: count sections/anchors/track links, confirm zero `naturalWidth === 0` images (pending lazy below-fold images are normal), confirm the CTA href, then screenshot for the reply
5. Verify the served `<title>` with `curl -s <url> | grep '<title>'` — the browser harness may report a prefixed/mangled `document.title` that is a harness artifact, not what's on the wire. Compare against the OG tags read from the DOM (those come from the real HTML).
5. Relay siteUrl + persistence from `publish_result.auth_mode` (authenticated = permanent, no claim URL; anonymous = 24h + share the claim URL)

## Directory site (playlists.snakepit.us) — deliverable 3

After the playlist page is live, add its card to the directory hub.

**Hub constants** (re-verify via `GET /api/v1/publishes` or the live site if stale):

- Hub slug: `mantra-mirage-e6vq` — title: "Jason's Playlist Directory"
- Live at https://your-instance.example/ (custom domain, root link mounted on it) and https://mantra-mirage-e6vq.here.now/
- Source HTML + per-playlist track JSONs: each build lives in its own scratch dir (e.g. `~/.hermes/cache/scratch/<task>/directory/`), with one canonical JSON per playlist under `sources/{id}.json` and a `render_directory.py` that regenerates the FULL hub HTML from those JSONs — prefer re-running/adapting it over hand-editing the cards. Scratch is pruned after ~24h of idle — if the file is gone, curl the LIVE site's HTML and use that as the base (regex out the existing `<article class="card ...">` blocks to seed the script's card list); never rebuild the cards from memory because the manifest (which playlists exist) lives in that file, not anywhere else
- Current state: seven playlists on the hub: 2000s Alt Rock Revival (frosty-entry-6rx3), Autumn Vibes (amber-lemon-shj5), Norwegian Sad Girl Pop (noble-flame-4k85), Because Women (holy-hill-9345), Emo Revival: Like Roses (holy-juniper-5ah5), New Discoveries (gleaming-bridge-xjc9), Hexed & Haunted (verdant-epoch-d9qz). Totals 413 tracks, 141 distinct artists. Totals and the strip are computed from the source track JSON on every rebuild, never typed in by hand. Theme classes now include `theme-plum`, `theme-sun`, `theme-lime` (#b5e853 / #132008), and `theme-ecto` (#8ef0b3 / #07150d). Always re-verify the live site before a rebuild — this list goes stale every time a playlist is added.
- Recount from the API, not from saved JSONs: playlist track counts drift (user edits, Deezer dedup), so stat chips built from a previous run's `sources/{id}.json` ship wrong totals. At rebuild time, re-fetch every playlist's tracks fresh — paginate `GET /playlist/{id}/tracks?limit=100&index=N` (the single-call `/playlist/{id}` form truncates at 100), `assert len(fetched) == nb_tracks` per playlist, and overwrite the source JSONs. Compute BOTH the hub stat chips AND each card's per-playlist line (tracks / artists / runtime) from that fresh fetch.
- Hub design (v2, Oct 29): dark warm-neutral page, eyebrow + H1 "Jason's Playlist Directory", three stat chips (playlists / tracks / artists), an 8-cover strip across the top pulled round-robin from the playlists, then an auto-fill grid of `<article class="card theme-*">` cards. Each card = square cover linked to the mixtape page (`<a class="cover">`), title, one-line blurb, stat chips, and two buttons in a `.actions` row: "Open mixtape" (primary, accent fill) and "Deezer playlist". Theme classes set `--accent` and `--on-accent` (punk red #e03c3c, porch amber #d97a28, nordic ice #7fe0d4). Cards are `<article>` elements, never `<a>` wrappers: a card-wide link with buttons inside is the nested-anchor trap above.
- Spacing trap: `.wrap` sets `padding: 0 1.25rem` and beats a bare `main { padding }` rule by specificity, so the section gets zero top padding and the section label sits flush against the element above. Use `main.wrap { padding-top: ... }` or a class on the section itself.

**Card update steps:**

1. Add an `<article class="card {theme}">` block (see the nested-anchor trap below — cards are never `<a>`); update `<title>`, `<meta property="og:title">`, `<h1>`, `<meta name="description">`, and the `.stats` line with the new track total
2. Prefer regenerating the FULL HTML from a script over incremental edits. A 3-way fuzzy patch once inserted Python template braces literally into the served stats line ("{total_tracks} tracks") because the search string carried interpolation syntax — patched files must contain final values, never placeholders
3. Lint with HTMLParser: title present, one card per playlist, `deezer.com/playlist/` link count matches, card hrefs unique, AND no nested anchors (track a stack of open `<a>` tags and fail on any `<a>` opened while another is open). Nested `<a>` is invalid HTML, the browser repairs it by splitting the card into fragments (the Oct 29 directory shipped with this bug: 3 cards parsed as 9 with collapsed heights), and a plain start-tag count does not catch it
4. Republish in update mode: `publish.sh {dir} --slug mantra-mirage-e6vq --client hermes` (the --slug form UPDATES instead of creating a duplicate)
5. Verify live: `curl https://your-instance.example/` shows the new card and correct stats, HTTP 200

Note: custom domain plumbing (CNAME → fallback.here.now, DNS-only, via Cloudflare API with CLOUDFLARE_API_TOKEN from Infisical) is already set up and does not need repeating for content updates.
