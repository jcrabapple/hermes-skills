---
name: add-vinyl-to-catalog
description: Identify a vinyl record from a photo and add it to the vinyl catalog website. Works with photos of the album sleeve, barcode, or record itself. Load when the user sends a photo of a vinyl record.
version: 1.0.0
---

# Add Vinyl Record to Catalog

When the user sends a photo of a vinyl record (sleeve, barcode, or record itself), identify the album and add it to the catalog.

## Catalog API

The catalog lives at `https://your-catalog.fly.dev`. The API endpoint is:

```
POST https://your-catalog.fly.dev/api/records
Content-Type: multipart/form-data

Fields:
  artist          (required) — artist name
  album           (required) — album title
  year            (optional) — release year
  edition         (optional) — pressing details ("First Press", "180g Black", "Gold Vinyl", etc.)
  label           (optional) — record label
  catalog_number  (optional) — catalog number (e.g., "SPINE800003P")
  barcode         (optional) — UPC/EAN barcode
  format          (optional) — "LP", "2xLP", "7\"", "12\"", "10\"", "Box Set". Default "LP".
  cover_image_url (optional) — URL to album cover art
  notes           (optional) — any additional info
  discogs_id        (optional) — Discogs RELEASE id of the exact pressing owned
  discogs_master_id (optional) — Discogs MASTER id (the album across pressings)
```

### Always store the Discogs IDs you resolved

The release you pick in Step 2 is the whole point of the research, so POST it.
Later features (valuation, genres/styles, image gallery) look pressings up by
these IDs instead of re-searching.

- **Pressing pinned** (Jev clear winner, or barcode + catno both match one
  release): send `discogs_id=<release id>` and `discogs_master_id=<master_id
  from the release detail>` (omit master if the release has none).
- **Pressing ambiguous** (close margin, retailer colorways sharing a catno,
  represses reusing one barcode) and the user has not said which: send
  `discogs_master_id` only. Never guess a `discogs_id`; a wrong release id
  poisons valuation later.
- PATCH with `discogs_id=0` / `discogs_master_id=0` clears a wrong value (PATCH
  treats omitted fields as unchanged, so 0 is the only way to unset).
- Barcodes are NOT unique per pressing: labels reuse one barcode across
  represses (AFI *Black Sails* 794171582419 maps to 5 releases, 1999-2023).
  Discogs barcode/catno search is fuzzy (a junk barcode returns 50 unrelated
  hits) and uses all-zero placeholder barcodes. A search hit only counts when
  the candidate's own `barcode` list (digits only) or `labels[].catno`
  (alphanumerics only) actually contains the record's value.
- **Barcode + catno can BOTH match and still be the wrong colourway.** Labels
  reuse both across colour variants (real cases: owned Translucent Amber
  matched a Verde Green release; owned Pink matched Black & White Marble).
  Compare the colour words in the edition against the release's
  `formats[].text`; disjoint colours = wrong release, ask the user. A release
  that matches only the catno (no barcode listed) while the record has a
  barcode is weak evidence unless its colour text agrees.
- **Many existing covers are from the wrong pressing** (the old cover script
  took `results[0]`): the backfill found 7+ where the barcode+catno pin a
  different release than the one the cover was decoded from. When adding a
  new record, take the cover from the release you actually pinned.
- Existing pressings are backfilled with `python discogs_backfill.py plan` →
  review `discogs-report.json` → `apply --commit`; resolve ambiguous rows with
  `set --id N --release R --commit`. The tool decodes the release id embedded
  in i.discogs.com cover URLs (base64 path → `R-<release_id>-...`) and
  cross-checks it against barcode/catno before trusting it.

  Test the backfill against a LOCAL MIRROR, never prod, before any live run
  (plan/apply hit both the catalog API and live Discogs): curl the prod API
  (`/api/records`, `/api/tracks/{id}` per record) into a snapshot JSON under
  `~/.hermes/cache/scratch/vinyl-local/`, rebuild a mirror DB preserving real
  record IDs (point `VINYL_DB_PATH` at the mirror, let the app init the
  schema, INSERT the snapshot rows), and serve it on 127.0.0.1 via a
  `systemd-run --user` unit running uvicorn with `VINYL_DB_PATH=<mirror>` and
  a throwaway `VINYL_AUTH_TOKEN`. Production runs happen only at deploy time,
  after backing up the live DB and with flyctl authed. Run project venv tools
  with `env -u PYTHONPATH` (Hermes injects PYTHONPATH and it breaks the venv).

  Real-data lessons from the first mirror run, both now encoded in the
  catalog repo's `docs/specs/discogs-id-design.md` (Amendment 1) — the tool
  enforces them; do not hand-pick around them:
  - **Color variants share barcodes AND catalog numbers**: a barcode+catno
    match can still be a different color pressing, so the tool compares color
    words (amber/green/red/clear/...) between the edition text and the
    candidate's formats; a mismatch demotes the row to review instead of
    auto-attaching.
  - **A wrong-edition cover URL is a strong hint, not an identifier**: when
    the sleeve photo's embedded release id fails the barcode/catno check but
    those identifiers match exactly one other release, the row auto-resolves
    to that release (with the old cover id recorded for later art repair)
    instead of becoming a manual conflict.
  review `discogs-report.json` → `apply --commit`; resolve ambiguous rows with
  `set --id N --release R --commit`. The tool decodes the release id embedded
  in i.discogs.com cover URLs (base64 path → `R-<release_id>-...`) and
  cross-checks it against barcode/catno before trusting it.

The API responds with a 303 redirect to the record detail page. For programmatic use, follow the redirect or note the record ID from the URL.

### Writes require a token (reads do not)

Since 2026-09-23, POST/PATCH/DELETE return **401** without `VINYL_AUTH_TOKEN`.
GET stays public. Load the token from Infisical and send it as a header:

```bash
eval "$(infisical-login)"
VINYL_TOKEN=$(infisical secrets get VINYL_AUTH_TOKEN \
  --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev --plain)

curl -s -X POST https://your-catalog.fly.dev/api/records \
  -H "X-Auth-Token: $VINYL_TOKEN" \
  -F "artist=..." -F "album=..."
```

The token is also accepted as a form field `auth_token=` or a cookie set by
visiting `/login?k=<token>` once per browser. A 401 on a write means the header
is missing, not that the record is bad.

### Purchase and condition fields

Also accepted on POST and PATCH (all optional):

```
  media_condition   — Goldmine grade of the vinyl ("NM", "VG+")
  sleeve_condition  — Goldmine grade of the jacket
  purchase_price    — number, what was paid
  purchase_date     — ISO date
  purchase_source   — shop name, Discogs seller, "gift"
```

### Play history and tracklists

Written by Shelf DJ, not by this skill, but useful to know about:

```
  GET  /api/plays          recent spins
  GET  /api/plays/top      most-played PRESSINGS (not albums)
  POST /api/plays          record a spin (needs external_id for idempotency)
  GET  /api/tracks/{id}    tracklist grouped by side
  PUT  /api/tracks/{id}    replace a tracklist
  GET  /api/random         weighted toward records not played lately
```

One play == one SPIN, not one side. Shelf DJ collapses the ten side sessions
of a 3xLP box set into a single play before pushing; never POST one play per
side or box sets dominate the chart.

## Workflow

### Step 1: Identify the album

Use `vision_analyze` on the photo. Look for:
- Artist name
- Album title  
- Edition/pressing info (stickers, hype stickers, "180g", colored vinyl, etc.)
- Barcode numbers (if visible)
- Catalog number
- Label logo/name

If the photo is a barcode only, use the barcode to look up the album.

### Step 2: Research metadata via Discogs API (primary)

We have authenticated Discogs API access stored in Infisical. Load credentials first:

```bash
eval "$(infisical-login)" && eval "$(infisical-env)"
```

Then use them in Python:

```python
import os
from requests_oauthlib import OAuth1Session

discogs = OAuth1Session(
    os.environ["DISCOGS_CONSUMER_KEY"],
    client_secret=os.environ["DISCOGS_CONSUMER_SECRET"],
    resource_owner_key=os.environ["DISCOGS_ACCESS_TOKEN"],
    resource_owner_secret=os.environ["DISCOGS_ACCESS_TOKEN_SECRET"],
    signature_method="HMAC-SHA1",
)

# Search for release
resp = discogs.get(
    "https://api.discogs.com/database/search",
    params={"q": f"{artist} - {album}", "type": "release", "per_page": 5},
    headers={"User-Agent": "VinylCatalog/1.0"},
    timeout=15,
)
data = resp.json()
```

The search response includes `cover_image`, `year`, `label`, `catno`, `format`, and `id` for each result. Use the best match. For detail, fetch `https://api.discogs.com/releases/{release_id}`.

#### Jev match ranking (run after every Discogs search)

Never pick a pressing by hand when the helper can rank. `jev_discogs_rank.py`
sends the candidates + owned-copy context to Jev and returns them re-ordered
best-first with probabilities:

```python
import sys
sys.path.insert(0, "~.hermes/scripts")
from jev_discogs_rank import rank_discogs
result = rank_discogs(results, artist=artist, album=album, catno=catno,
                      barcode=barcode, year=year, edition=edition, format=fmt)
# result["ordered"]: candidates best-first, each with .jev_prob
# result["no_match"]: True when Jev says NONE of the candidates is the owned pressing
# result["margin"]: winner prob minus runner-up prob
```

Interpretation:
- `no_match=True` (or winner prob < 0.5): the owned pressing is probably NOT in
  the returned page — search again with the catno or barcode as the query, or
  widen per_page. Do NOT attach a wrong edition.
- Clear winner (prob >= 0.7): use it, fetch its release detail for exact
  edition/label/art.
- Close margin (< 0.15): retailer-exclusive colorway situation — use the
  barcode and ask the user which color/exclusive they have.
- Any ranker error returns the original order (`fail_open=True`) — proceed with
  the heuristic pick and note it.

Live calibration (2026-09-18): correctly refused NONE at 0.93 when the owned
catno was absent from results; correctly separated three releases sharing one
catno by year (0.87 winner, 0.75 margin). Log: `~/.hermes/jev/discogs-rank.jsonl`.

Fallback sources (if API is rate-limited or unavailable):
1. **Discogs web** — `web_search site:discogs.com "{artist}" "{album}"`
2. **MusicBrainz** — `web_search site:musicbrainz.org "{artist}" "{album}"`
* **iTunes API** — `https://itunes.apple.com/search?term={artist}+{album}&entity=album&limit=3` (returns `artworkUrl100`, bump to 600x600). *Note: iTunes artwork is often not edition-specific and is unreliable for variants and legacy releases. Avoid as primary source.*

For the cover image retrieval workflow:

**Use `cover_art.py` in the catalog repo instead of doing this by hand.** It
encodes everything below plus verification, and replaced five ad-hoc scripts
that each got some of it wrong:

```bash
cd ~/projects/vinyl-catalog
python cover_art.py audit              # check every cover, writes nothing
python cover_art.py fix --id 95        # dry run for one record
python cover_art.py fix --commit       # repair everything it can
```

Source preference, in order, and why:

1. **Deezer** (`api.deezer.com/search/album`, no auth) — flat label artwork at
   1000x1000. Preferred because it is the front cover, not a photograph of one.
2. **iTunes** — decent fallback, but frequently the wrong edition. Bump
   `artworkUrl100` to `1000x1000`.
3. **Cover Art Archive** via MusicBrainz MBID — release-specific, so it can
   carry art for an edition the streaming services never listed. Rate limit is
   one request per second, respect it.
4. **Discogs** — authoritative for pressing METADATA, poor for artwork. Many
   releases have no `primary` image at all, only user photos of a
   shrink-wrapped sleeve, sometimes with the photographer reflected in the
   plastic. Record 95 (Thornhill, Bodies: Definitive) had seven images, every
   one of them a `secondary` user photo.

### Verify artwork before storing it, always

A URL that looks fine in the database can be dead. Record 95 held a Discogs URL
with a `/` dropped from the signed base64 path; Discogs signs that path, so it
returned **403 with an HTML body** while the database looked perfectly healthy.
Nothing in the old pipeline ever fetched what it stored.

Checking the status code is not enough. Two records (Our Lady Peace *Clumsy*,
Green Day *Dookie*) returned a clean 200 while serving **299x300 thumbnails**.
Only a dimension check catches that.

Minimum bar before writing a cover URL:
- HTTP 200 after following redirects (legitimate covers do 307; two in this
  catalog do)
- `content-type` actually contains `image` (a CDN block page is `text/html`)
- at least ~5KB and no smaller than 300px on either side

`cover_art.py` does all of this. If working by hand, at minimum:

```bash
curl -sL -o /tmp/c.jpg -w "%{http_code} %{content_type} %{size_download}\n" "$URL"
file /tmp/c.jpg   # must say JPEG/PNG with real dimensions, not "HTML document"
```

### Never fall back to "first search result"

The old `fetch_covers.py` used `results[0]` when nothing matched, which
silently attaches art from the wrong release. Require a similarity score, treat
a wrong artist as disqualifying no matter how well the title matches, and use
**track count to break edition ties** — Thornhill's *BODIES* (11 tracks),
*BODIES X* (12) and *BODIES Definitive* (12) are near-identical strings, and
the tracklist is what separates them. Leaving a cover missing beats attaching a
plausible-looking wrong one.

When a search cannot find the release at all, two lookups still worth trying by
hand: scrape the `og:image` meta tag from a known Discogs release page with
`web_extract` (bypasses Cloudflare where curl is blocked), or, given an Apple
Music URL, pull the album id and hit
`https://itunes.apple.com/lookup?id={album_id}&entity=album`. Verify whatever
comes back the same way as anything else.

### Step 3: Deduplication check (MANDATORY)

Before confirming with the user, ALWAYS check the catalog for existing records. Query the search API:

```bash
curl -s "https://your-catalog.fly.dev/api/records?q=$(echo '{artist}' | python3 -c 'import urllib.parse,sys; print(urllib.parse.quote(sys.stdin.read().strip()))')" | python3 -c "
import json, sys
data = json.load(sys.stdin)
artist = '{artist}'.lower().strip()
album = '{album}'.lower().strip()
edition = '{edition}'.lower().strip() if '{edition}' else ''
for r in data:
    r_artist = r['artist'].lower().strip()
    r_album = r['album'].lower().strip()
    r_edition = (r.get('edition') or '').lower().strip()
    # Match on artist + album
    if artist in r_artist or r_artist in artist:
        if album in r_album or r_album in album:
            print(f'MATCH|{r[\"id\"]}|{r[\"artist\"]}|{r[\"album\"]}|{r.get(\"edition\",\"\")}|{r.get(\"year\",\"\")}')
"
```

**Decision tree based on results:**

**A. Exact duplicate** — same artist, album, AND edition (fuzzy match: same color/format)
→ Tell the user: "You already have {album} ({edition}) in the catalog — record #{id}. Skipping."
→ **DO NOT add.** Move on.

**B. Variant** — same artist + album, but different edition (different color, pressing year, reissue vs original)
→ Tell the user: "You already have {album} in the catalog (#{id}: {existing_edition}). This appears to be {new_edition}. Add as a variant?"
→ **Ask before adding.** Only add if user confirms.

**C. New addition** — no match on artist + album
→ Proceed to Step 4 (confirm and add).

**Edition comparison rules:**
- "Clear" and "Clear Ltd" → same edition (variant only if pressing year or catalog # differs)
- "Gold Vinyl" and "Translucent Gold" → same edition (color descriptions vary)
- "LP" and "LP" with different years → variant (different pressing)
- "Black" and "Blue" → different edition = variant
- Different formats (LP vs 2xLP) → always a variant

### Step 4: Confirm with user

Show what you found:
```
**Artist:** Sleep Token
**Album:** Take Me Back to Eden
**Year:** 2023
**Edition:** Gold Vinyl (2xLP)
**Label:** Spinefarm Records
**Catalog №:** SPINE800003P
```

Ask: "Add this to the catalog?" before posting.

### Step 5: Post to catalog

Use `terminal` with curl to POST to the API:

```bash
curl -s -o /dev/null -w "%{{redirect_url}}" -X POST https://your-catalog.fly.dev/api/records \
  -H "X-Auth-Token: $VINYL_TOKEN" \
  -F "artist=..." \
  -F "album=..." \
  -F "year=..." \
  -F "edition=..." \
  -F "label=..." \
  -F "cover_image_url=..."
```

### Step 6: Confirm

Report the URL of the new record: `https://your-catalog.fly.dev/record/{id}`

## Edge Cases

- **Can't identify from photo**: Ask the user for the artist and album name. Still handle the search and metadata lookup.
- **Multiple editions exist**: Ask which edition/pressing they have (color, year, etc.)
- **Barcode only photo**: Use the Discogs API search with the barcode as the query, then follow the normal flow.
- **Obscure/independent release**: Try Bandcamp, the label's website, or MusicBrainz. The iTunes API is a good fallback for cover art.
- **Duplicate found (same edition)**: Tell the user and do NOT add. Example: "You already have Bleed American (LP) — record #15."
- **Variant found (different edition)**: Ask the user before adding. Example: "You have Futures (Clear Ltd) at #22. This is Futures (Blue Ltd). Add as variant?"
- **Infisical creds unavailable**: stop and tell the user. There is no hardcoded fallback and there must never be one. (An earlier version of this skill claimed fallbacks lived in a "reference section" that never existed; the live Discogs OAuth keys were in fact sitting in the catalog repo's scripts, and were purged from its git history on 2026-09-23.)

## Pitfalls

- **Dedup is mandatory**: Never skip Step 3. Check the catalog before every addition. Exact duplicates (same artist + album + same edition) are blocked. Variants require user confirmation.
- **Visual-only identification limitation**: Identifying albums solely from the physical record (e.g., translucent color) or general artwork description is prone to failure without explicit text (artist, album title, catalog number, barcode). Web search tools rely on textual keywords; direct reverse image lookup against music databases is not currently supported.
- **Edition comparison is fuzzy**: Discogs and store listings describe colors differently. "Translucent Amber" and "Gold Translucent" may be the same thing. When in doubt, treat as a variant and ask the user.
- Album artwork URLs from Discogs can expire or be blocked. Test the URL with a quick `curl -s -o /dev/null -w "%{http_code}"` before using it.
- **i.discogs.com blocks bursts hard**: a handful of image fetches in quick succession from one IP returns 403 `Forbidden` (plain text, ~9 bytes), and the block also hits the browser tool, `vision_analyze`, and public image proxies (wsrv.nl, statically.io) for 20+ minutes. Fetch the primary image once, confirm a single 200, then move on. The stored URL stays fine because the catalog hotlinks it from the visitor's browser, not from this machine. Do not retry-storm or route through proxies.
- **vision_analyze cannot load i.discogs.com URLs directly** (403 from its fetcher). If a visual check matters, download the bytes locally once the CDN is not blocking, then point vision at the local file.
- **Retailer-exclusive variants share catalog numbers**: one catno can cover many colorways (six `UNFD199DLP` variations of Bodies: Definitive, distinguished only by barcode/color/retailer). Disambiguate releases by barcode + notes and ask the user which exclusive/color they have. The Discogs API `images[]` may not include a `primary` type; the first image is the de facto cover and matches the search endpoint's `cover_image`.
- **curl -F semicolon truncation**: In `curl -F "field=value; more"`, curl parses the first top-level `;` as the start of form properties, silently dropping everything after it. Use a period or comma instead of semicolons in form values (e.g. notes), or pass `--form-string` to disable parsing.
- **PATCH for corrections/enrichment**: `PATCH /api/records/{id}` accepts the same form fields (all optional). If an existing record just needs barcode/edition/notes filled in, PATCH the specific fields rather than re-posting.
- Some editions are subtle (matrix/runout differences). Don't over-research — the user can edit later via the PATCH endpoint.
- Catalog API is on fly.io with auto-stop. First request may be slow (cold start). That's fine — just wait for the response.
- **Discogs API can return wrong artwork**: For releases with shared catalog numbers, or specific variants (e.g., "Phoenix Sessions" or certain box sets like the Toad The Wet Sprocket one), the Discogs API search may return a generic or incorrect cover. If Discogs API returns the wrong cover, fallback to Cover Art Archive if an MBID is available or use `web_extract` on the specific Discogs release page.
- **iTunes API is unreliable for variant artwork**: The iTunes API often returns generic versions of album art, even for releases with specific variant pressings (e.g., "Phoenix Sessions" records). Avoid it as a primary source for variant artwork.
- **Discogs Cloudflare protection**: Direct `curl` requests to Discogs image URLs or release pages may be blocked by Cloudflare. `web_extract` can often bypass this protection.
- **Catalog year semantics**: 'from YEAR' means the album's original release year, never the pressing year (Rotoscope: album 2022, pressing 2023). Verify the Discogs pressing year separately when recording it.
- **'Serial number' = catalog number with dash**: the user's 'serial number' is the catno with its dash (8898535-4461 = Discogs id 88985354461). Match on catno first.
- **Catalog search `?q=` is FTS5**: punctuation kills matches — 'Vol. 2' returns empty. Query broad (drop punctuation), then filter results in code.
- **Different pressing = update, not duplicate**: a genuinely different pressing is an update to the existing record; only a confirmed variant gets added as a new entry after the user says so.