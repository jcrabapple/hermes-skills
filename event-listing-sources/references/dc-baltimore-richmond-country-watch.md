# DC / Baltimore / Richmond country-show watch (birthday gift monitor)

Worked recipe from the "Carrie Birthday Concert Watch" build (cron job `3a38e75d4f75`, Sept 2026).
Canonical implementation: `~/.hermes/scripts/country_concert_watch.py` — read it before rebuilding; the scan is a deterministic pre-run script gating a cron agent.

## Use case
Targeted gift-hunt monitor, not a generic digest: one genre (country), a date window around a birthday (Nov 10 - Dec 31 for a Nov 27 birthday), three metros (DC, Baltimore, Richmond + DC suburbs: Silver Spring, Annapolis, National Harbor).

## Sources that work with plain fetch for this corridor (no JS, no API key)

1. **concerts50 metro pages** — server-rendered tables. Per-metro pages for DC/MD/VA. Gotcha: some metro pages render `<tr><td>DATE</td><td>BODY</td></tr>` tables, others are div-based — code both paths or fall back to generic regex chunking on date tokens.
2. **JamBase metro pages** — server-rendered dated listings, but often stop ~2 weeks out. Good for the near window, useless for Nov-Dec in August.
3. **Ticketmaster discover** (`ticketmaster.com/discover/...`) with keyword + date filters — server-rendered, catches shows the aggregators miss. Segments include redundant booking text ("Open additional information for...") — truncate at "Find Tickets" / dedupe.

Bandsintown HTML pages throw Cloudflare 403 to plain urllib/curl (use the keyless JSON endpoint from the parent SKILL.md instead) — the JSON endpoint remains the reliable Bandsintown path.

## JSON-LD pollution filter (general technique)
Listing pages embed `<script type="application/ld+json">` whose dates/offers bleed into naive date-regex scans. Defense in depth, in order:
1. Strip from the first `{"@context"` in each candidate segment.
2. Skip regex matches preceded by a `"` — they sit inside a JSON string, not visible text.
3. **Bulletproof final filter:** drop any line containing JSON marker tokens — `"offers"`, `"@context"`, `priceCurrency`, `"@type"`. Visible listing text never contains these; JSON fragments always do. (1) and (2) alone were insufficient on concerts50 — the JSON started before the matched date, so positional cuts missed it.)

Also: a date regex must capture the DAY group (`Nov 11, 2026` → day 11) — a build where the day wasn't captured produced wrong dates silently.

## Deterministic pre-run scan for monitor-gated cron
Cron `monitor` gating hashes the script's raw bytes: any non-determinism (timestamps, random ordering, network-dependent variation) makes every tick look changed. Before wiring a script to `monitor`: run it twice, `diff` the outputs, confirm identical. `python3 script.py > /tmp/a; python3 script.py > /tmp/b; diff -q /tmp/a /tmp/b`.

## Cron shape that worked
- Schedule: `0 9 * * 2,5` (Tue+Fri 9am) — twice weekly catches announcements without noise.
- `monitor: <script>` — agent only fires when the scan output changes; first tick is baseline.
- `continuity: true` — agent sees its own previous output to dedupe (never re-list unchanged shows).
- `repeat: 30` — bounded lifetime covering the window (Sep → mid-Dec).
- `deliver: telegram` (Jason's alert pattern), `attach_to_session: true` so he can reply to an alert and act on it.
- `enabled_toolsets: [web, terminal]`, skills `[concert-monitor, event-listing-sources]`.
- The agent prompt must include a genre-disambiguation block (see below) and a hard rule: never invent shows, every reported show needs a confirming search + real ticket URL.

## Genre disambiguation (country watch)
Aggregator genre tags are loose — every candidate needs a genre check before reporting:
- **Two Nate Smiths** — country singer vs jazz drummer; "Nate Smith - Jazz" is the drummer.
- **State Champs** = pop-punk. **Chris Tomlin / tobyMac / Third Day** = Christian. **Geese / Fruit Bats** = indie/rock. **Paula Cole / Richard Thompson** = folk.
- Country-side acts that do show up tagged wrong on these pages: The War And Treaty, Mickey Guyton, Avery Anna, Austin Snell, Colby Acuff.
- John Denver Christmas tribute shows are country-flavored but tribute acts — marginal, flag as such.

## Timing reality (late-Nov birthday)
- A Nov 27 birthday lands on Thanksgiving weekend — many tours skip the holiday weekend entirely; the weekends just before (Nov 21-22) and after (early Dec) are often the real options.
- Most late-Nov/Dec tour legs are announced 1-3 months ahead (Sep-Oct for a Nov show). An August scan finds little in the window — that's expected, and the point of the ongoing watch.

## Baseline finds (Nov 10 - Dec 31 2026, DC corridor)
| Date | Artist | Venue | From |
|---|---|---|---|
| Thu Nov 12 | Austin Snell | The Atlantis, DC | $45 |
| Fri Nov 13 | The War And Treaty | Fillmore Silver Spring | $42 |
| Sun Nov 22 | Colby Acuff | Union Stage, DC | $49 |
| Wed Dec 9 | Mickey Guyton | Rams Head On Stage, Annapolis | $74 |
| Fri Dec 11 | Avery Anna | Fillmore Silver Spring | $42 |

Near window: LeAnn Rimes Mon Nov 16 Warner Theatre DC. Tribute: John Denver Christmas, Sat Nov 21 M&T Bank Exchange Baltimore (2pm + 7:30pm).
