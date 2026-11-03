---
name: event-listing-sources
description: "Use when pulling dated event listings for a metro area."
tags: [events, concerts, listings, api, scraping, leisure]
related_skills:
  - concert-monitor
  - weekend-planner
---

# Event Listing Sources (direct data)

Class-level skill: getting **exact-dated** event/concert listings for a metro area from machine-readable sources, fast, without fighting JS-heavy ticketing sites or relying on web_search snippets that lose dates.

Related skills (user-owned, may overlap): `concert-monitor` (recurring concert digest workflow), `weekend-planner` (the Thursday digest that consumes this). `local-events-discovery` was archived; the copy now at `.archive/local-events-discovery` still holds `winchester-va-sources.md` in its references folder, and that file must be read with `read_file`, not `skill_view`. This skill is the source-level knowledge both build on.

## When to use

- "Concerts tonight/tomorrow in [city]"
- Any query needing exact dates, times, and prices for live events in a specific metro area.

## Proven sources (try in this order)

1. **Server-rendered metro event calendars** — e.g. do303.com for Denver/Boulder: `https://do303.com/events/YYYY/M/D` (no zero-padding on month/day). A plain fetch returns the full dated listing: time, venue, price, category. Detail pages `/events/YYYY/M/D/<slug>-tickets` (slug from the day page's `href="/events/...-tickets"` links) add price, age restriction, and direct AXS/Ticketmaster deep links. Also covers AEG-operated rooms (Mission Ballroom, Ogden, Bluebird, Gothic) that block plain fetchers.
2. **Bandsintown keyless JSON endpoint** (any city, no API key):
   `https://www.bandsintown.com/all-dates/fetch-next/upcomingEvents?date=YYYY-MM-DD,YYYY-MM-DD&page=1&longitude=<lon>&latitude=<lat>&per_page=60`
   Returns `{"events":[{...}]}` with `startsAt` (ISO, venue-local), `artistName`, `venueName`, `locationText`, `timezone`, `eventUrl`. Same bill can appear as separate per-artist entries (e.g. Nas and The Roots listed individually) — dedupe by eventUrl/venue/time.
3. **Venue JSON-LD** — fetch the venue events page, parse `<script type="application/ld+json">` blocks for `@type` containing "Event" with a `startDate`. Works on some WordPress venues; most embed dates only in JS.
4. **Unofficial venue guide pages** (fillmoreauditorium.org style) render month-by-month server-side — good for gap-filling, but they're resale sites; buy from the official box office.
5. **concerts50 metro pages** — server-rendered per-metro listings; some metros render `<tr><td>date</td><td>body</td></tr>` tables, others div-based (code both paths or fall back to date-regex chunking).
6. **JamBase metro pages** — server-rendered dated listings, but often stop ~2 weeks out; useless for far-future windows.
7. **Ticketmaster discover** (`ticketmaster.com/discover/...`) with keyword/date filters — server-rendered, catches shows aggregators miss; truncate segments at "Find Tickets" to drop redundant booking text.

## Rules

- **JSON-LD pollution filter:** when regex-scanning dates out of any listing page, `<script type="application/ld+json">` blocks bleed fake matches into the scan. Defense in depth: strip from the first `{"@context"`, skip matches preceded by a `"` (inside a JSON string), and ALWAYS finish with a marker filter dropping any line containing `"offers"`, `"@context"`, `priceCurrency`, or `"@type"` — the marker filter is the bulletproof one; positional cuts alone miss fragments whose JSON starts before the matched date.
- **Deterministic pre-run scans for cron monitors:** if a script gates a cron `monitor`, run it twice and diff the outputs before wiring it in — monitor gating hashes raw bytes and non-determinism makes every tick look changed.
- **Cross-validate:** only list a show that appears in two independent sources (e.g. do303 + Bandsintown).
- **Missing price:** fetch the detail page or say "Check tickets" with the official link — don't guess.
- **Small-club dead nights:** many smaller clubs are dark Sun–Tue (first listing Wednesday). Check the venues' own pages for the pattern before reporting "nothing found".
- **Always verify the observation station** for a new city with one curl before trusting it (see `weather-report` skill for the NWS pattern).

## Dead ends (do not repeat)

- **Tribe Events REST** (`/wp-json/tribe/events/v1/events`) → 404 on most venue sites; not a general scrape path.
- **Red Rocks / Cervantes-style calendars** — titles render, dates are JS-injected and vanish under web_extract/static fetch.
- **Local media event archives** can serve stale content (Westword `/music/concerts` → 2019-era article).
- **AEG venue sites** (missionballroom.com, ogdentheatre.com, bluebirdtheater.net, gothictheatre.com) → 404/URLError for plain fetchers.
- **Songkick metro URLs and AXS browse pages** — JS-heavy or 404.

## Reference Files

- `references/denver-live-events.md` — worked recipe: exact URLs, parse snippets, the two-source cross-check table, small-club reality, date-format sniffing for unknown venue sites.
- `references/dc-baltimore-richmond-country-watch.md` — targeted gift-hunt monitor (genre + birthday window + multi-metro): working sources for the DC corridor, the JSON-LD pollution filter in practice, deterministic monitor-gated cron shape, genre disambiguation (two Nate Smiths, pop-punk/Christian tags on country lists), Thanksgiving-timing reality, baseline finds.
- `references/winchester-metro-events.md` — Winchester VA source map (CVB, season-schedule pages, city gov, newspaper bulletin board; Bandsintown blocked) plus the validated single-page letter/B&W-laser printable-calendar workflow (HTML shape, chromium headless render, 2-page fix pattern, pdftoppm visual clip check).
- `references/artist-tour-watch.md` — single-artist watch recipe: Songkick calendar / JamBase `/band/<slug>` JSON-LD / Ticketmaster artist-page parsers, metro-marker filter, verified dead ends (official-site widgets, Bandsintown keyless endpoint ignoring artist filters).
