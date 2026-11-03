# Artist tour watches (multi-artist, specific metro)

Recipe for "tell me when ARTIST schedules a show in METRO" monitors: watch the
artist's own listing pages across aggregators, filter listing lines for metro
markers. Verified 2026-09 building the Halsey watch, extended 2026-10-01 to
multi-artist (Halsey + Honey Revenge) in ONE script/job — an ARTISTS list with
per-artist tag prefixes on every line ("<TAG> SK | ..."), one wake prompt that
attributes by tag. Adding an artist = 3 URLs (Songkick id, JamBase /band/ slug,
Ticketmaster artist id) + a tag; find the TM id via `site:ticketmaster.com
<artist> tickets artist` (guessed ids 404). Script:
`~/.hermes/scripts/halsey_watch.py`, monitor-gated cron, delivers origin.

Quirk worth encoding in the wake prompt: JamBase event names credit the
HEADLINER when the watched artist supports ("Dead Poet Society - Baltimore -
Baltimore Soundstage" was a Honey Revenge date) — judge by tag, not name. JB
names also carry "[CANCELED]"/"[POSTPONED]" markers that Songkick lags on
(SK kept listing a canceled date); marker changes on DMV shows are real news.

## Working sources (all server-rendered; plain urllib + browser UA is enough)

1. **Songkick artist calendar** — `https://www.songkick.com/artists/<id>-<slug>/calendar`.
   Artist id: web search the artist (page title "Concert Tickets — YYYY Tour
   Dates") or Wikidata's "Songkick artist ID" property. 404s on a wrong id.
   - Parse ONLY the `<ol class="event-listings tour-calendar-summary ...">`
     block. The page also carries a `tour-gigography-summary` list (PAST gigs)
     — parsing that breaks the watch.
   - Per item: `<li title="start – end">` (covers multi-date festivals),
     `<time datetime>` for the ISO start, `.primary-detail` = city,
     `.secondary-detail` = venue or festival name.
   - Exclude `.event-rsvps` ("N RSVPs" changes every tick) and compare the
     "Upcoming concerts (N)" heading against parsed item count as a tripwire.
   - PITFALL: a lazy capture `(.*?)(?=<li title="|</ol>)` silently drops the
     LAST item when the enclosing capture already stopped before `</ol>` —
     capture to `</li>` instead and verify the parsed count matches the heading.
2. **JamBase band page** — `https://www.jambase.com/band/<slug>` (note: `/band/`,
   NOT `/artist/`; wrong path 404s). The `application/ld+json` `@type: MusicGroup`
   block carries an `event` array: startDate/endDate, name, location.name (venue),
   location.address.addressLocality/addressRegion/addressCountry. Cleanest signal
   of the three; upcoming only.
3. **Ticketmaster artist page** — `https://www.ticketmaster.com/<artist>-tickets/artist/<id>`.
   Parse EVERY real `<ul data-testid="eventList">` on the page (US +
   international; `<li data-id=...>` items, date in a plain
   `<span>Month D, YYYY</span>`, ticket URL on `data-testid="event-list-link"`).
   - Do NOT grep city names across the raw page: the footer embeds a city-nav
     JSON ("Baltimore", "Washington, D.C.", ...) that yields dummy matches.
   - Do NOT key on section headers ("Concerts in United States",
     "International Concerts") or the empty-state text: they flap between SSR
     variants (the strings survive in an i18n JS blob either way). Header-keyed
     parsing turned a healthy zero-upcoming page into a parse error.

## Empty states and variant flapping (verified 2026-10-01)

All three sources legitimately go to ZERO upcoming between tours, and each
renders that zero differently — sometimes per-request A/B variants:

- **Songkick**: when the last event ends, the `tour-calendar-summary` ol and
  the "Upcoming concerts (N)" heading both vanish; the event ages into the
  `tour-past-events-gigography-summary` ol. Parse the calendar ol when
  present; absent + `tour-calendar` marker still in the page = 0 upcoming,
  NOT a parse error.
- **JamBase**: the MusicGroup JSON-LD `event` array key disappears when
  empty. `d.get("event") or []` is the correct read; only a missing
  MusicGroup block entirely is a layout error.
- **Ticketmaster**: see above — parse the eventList uls, treat none-found
  as 0.

General rule: a healthy (large) page with no listings is a legitimate state;
sentinel errors are for fetch failures only. Guard against 200-served block
pages with a per-source minimum page size.

## Transient bot-blocks

Sources 406/403 individual clients intermittently (urllib and curl fail on
DIFFERENT sources in the same minute — Songkick 406'd curl while serving
urllib). Build the fetcher as: 2 urllib attempts (short sleep between) ->
`curl -sL --fail` fallback -> fixed per-source sentinel. The monitor hash
changes on ERR either way, so the WAKE PROMPT must grade ERR appearing or
clearing as noise, and report a persistent outage once instead of every
tick.

## Email-alert ingestion path (BandsInTown via AgentMail)

When the artist's ticketing accounts can't change their email address (Ticketmaster and AXS
lock it), an email path still works: create a Fastmail rule that FORWARDS the alert provider's
mail to a dedicated AgentMail inbox, whose webhook runs the matching filter. Notes:

- The matching filter only reacts to inboxes it holds a scoped key for (`INBOX_KEYS` in
  `~/.hermes/scripts/ticket_alert_filter.py`). A forward landing in an inbox the filter
  doesn't watch gets no artist matching — check the rule's target address against INBOX_KEYS
  before assuming coverage.
- Login codes / password-reset subjects are silenced before matching (`SENSITIVE_RE`), and
  non-matches are never written to disk — the store only holds watchlist hits.
- Before declaring the path broken, verify mail is arriving AT ALL: the provider may simply
  not have sent anything yet (no tour activity), which looks identical to a misconfigured rule.
  Check the provider's mail in the source mailbox (Fastmail, across folders) and the AgentMail
  inboxes before touching the filter.

## Dead ends (verified 2026-09)

- **Artist official site** — usually a Bandsintown widget (`widget.bandsintown.com`),
  no SSR dates. Check once, then stop trying.
- **Bandsintown keyless fetch endpoint** —
  `/all-dates/fetch-next/upcomingEvents?date=A,B&longitude=&latitude=&page=&per_page=`
  works for metro windows, but IGNORES `artist_id` / `artist` params (returns
  the same metro feed), is capped (~36/page, soonest-first) so far-future dates
  hide behind pagination, and 403s when extra params (e.g. radius) are added.
  Not usable for an artist watch.
- **Bandsintown artist pages** (`/a/<id>`) — Cloudflare 403 to urllib and curl.
- **Live Nation artist pages** — render but served stale/partial dates.

## Metro-marker filter

Match the emitted LISTING LINES (never raw page HTML) against markers for the
metro: city names first (Washington DC, Baltimore, Silver Spring, National
Harbor, Columbus/Bethesda, Bristow, Manassas...), then the venue names the
metro's rooms use (The Anthem, 9:30 Club, Merriweather, Fillmore Silver Spring,
CFG Bank Arena, Pier Six, Rams Head...). Keep it a touch loose: a false
positive only costs one agent wake (the wake prompt verifies before reporting),
while a false negative silently misses a ticket drop.

## Cron wiring

Monitor-gated agent job: `monitor_script` = the watcher (byte-deterministic
output, fixed `fetch-error` sentinels per source), continuity (`context_from:
["self"]`), `deliver: origin` (captures the Discord thread that asked), toolsets
`[web, terminal]`, model pinned via CLI (`hermes cron edit <id> --model .. --provider ..`;
neither the cronjob tool nor `hermes cron create` args are the right place — the
TOOL cannot set model at all). Wake prompt grades: metro match -> verified alert
(one search, ticket URL, on-sale info); new US dates elsewhere -> one-line
heads-up; past-event pruning -> no action; noise -> [SILENT]. First (baseline)
tick -> [SILENT]; verify wiring end-to-end before walking away: temporarily
swap the job's stored prompt for a test line, inject a sentinel into the
script output, fire, confirm the message lands, restore both, fire once more
to settle. (The `run` action's transient `prompt` param did NOT reach the
agent when tested 2026-09-13.)
