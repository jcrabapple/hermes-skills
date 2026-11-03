# Denver / Boulder live-event sources — worked recipe

Verified 2026-08-24 while researching Mon Aug 24 + Tue Aug 25 concerts for a traveler in Denver. All endpoints below worked as described.

## Winning sources

### do303.com (server-rendered dated listings)
- Day page: `https://do303.com/events/2026/8/24` — note no zero-padding on month/day.
- Detail page: `https://do303.com/events/2026/8/24/<slug>-tickets` — slug comes from the day page's `href="/events/...-tickets"` links (regex: `href="/events/2026/8/24[^"#]*"`).
- Detail pages carry the real pricing (`$59-$502` on `ian-munsick-tickets`), age restriction (`16+`, `21+`), and direct AXS/Ticketmaster ticket URLs.
- Covers AEG rooms (Mission Ballroom, Ogden, Bluebird, Gothic) that 404 for plain fetchers.
- One listing can appear twice (duplicate slug with a suffix like `-kez9oky`) — dedupe.

### Bandsintown keyless JSON
```
https://www.bandsintown.com/all-dates/fetch-next/upcomingEvents?date=2026-08-24,2026-08-25&page=1&longitude=-104.9903&latitude=39.7392&per_page=60
```
- No API key. JSON `{"events":[{...}]}` with `startsAt` (ISO, venue-local timezone), `artistName`, `venueName`, `locationText`, `timezone`, `eventUrl`.
- Per-artist entries: the Nas & The Roots bill returned separate Nas and The Roots records. Dedupe by eventUrl/venue/time.
- Cross-check vs do303: both independently listed Santana (Red Rocks), Eagles of Death Metal (Summit), Lucki (Mission Ballroom), Nas & The Roots (JUNKYARD), Ian Munsick (Red Rocks), Josh Tatofi (Bluebird). Agreement = confidence.

## Dead ends (confirmed, do not repeat)

| Source | Result |
|---|---|
| Songkick metro-areas URL with date filters | 404 |
| AXS browse page (`axs.com/browse/denver-co`) | no useful content |
| Tribe Events REST (`/wp-json/tribe/events/v1/events?start_date=...`) | 404 on every Denver venue tried (Cervantes, Levitt, Oriental, hi-dive, Globe Hall, Larimer, Lost Lake, Red Rocks, Ophelia's, Dazzle, Grizzly Rose, Herman's) |
| Red Rocks + Cervantes event pages | titles present, dates JS-injected; raw HTML has `2026-08-24` only inside unparsable JS blobs |
| Westword `/music/concerts` | served a 2019 Thanksgiving article — stale archive |
| AEG venue sites (missionballroom.com, ogdentheatre.com, bluebirdtheater.net, gothictheatre.com) | HTTP 404 / URLError for plain requests |
| JSON-LD `application/ld+json` | only Oriental Theater exposed Event schemas; most venues none |

## Small-club reality (Denver)

hi-dive, Larimer Lounge, Globe Hall, Lost Lake, Oriental Theater: no shows Sun–Tue; first listing appears Wednesday (Aug 26+). Check the venues' own pages for this pattern before reporting "nothing found" — a quiet Monday is normal, not a miss.

## Date-format sniffing for unknown venue sites

When a venue page has dates but in an unknown format, sniff which patterns exist before writing the extractor:

```python
pats = {
    "iso":     re.findall(r"20\d\d-\d\d-\d\d", html)[:6],
    "slash":   re.findall(r"\b\d{1,2}/\d{1,2}/?\d{0,4}\b", html)[:6],
    "monname": re.findall(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\b", html)[:8],
    "dow":     re.findall(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]*,?\s+\w{3,9}\.?\s*\d{1,2}", html)[:6],
}
```

## Timezone note

Venue/aggregator times are venue-local (MDT for Denver). When the digest goes to a user in another timezone, keep venue-local times and label the zone (e.g. "7:00pm MDT") rather than converting silently.
