---
name: concert-monitor
description: "Weekly concert digest for any metro area. Searches multiple ticket platforms, compiles upcoming shows with dates, venues, artists, and prices, and delivers a curated list via email or messaging. Configurable for any city with customizable venue lists."
tags: [concerts, music, live-music, events, cron, local]
---

# Concert Monitor

Weekly digest of upcoming concerts in your area. Searches multiple ticket platforms and compiles a clean, scannable list of shows.

## Configuration

Copy `config.example.yaml` to `config.yaml` and customize for your metro area:

```bash
cp config.example.yaml config.yaml
```

The config file defines:
- **Metro areas** you want to monitor (e.g. "Washington DC", "Austin TX")
- **Key venues** to check in each area
- **Delivery method** (email, Telegram, Discord)
- **How many weeks ahead** to look

See `config.example.yaml` for the full format.

## Search Strategy

For each metro area in your config, run these searches:

### Primary Searches (web_search)
1. `"concerts [METRO AREA]" upcoming [MONTH] [YEAR]`
2. `site:ticketmaster.com concerts [METRO AREA]`
3. `site:stubhub.com concerts [METRO AREA]`
4. `"VENUE NAME" upcoming shows [MONTH]` (for each venue in config)

### Venue-Specific Searches
Search each venue from your config individually:
- `"VENUE NAME" upcoming concerts [MONTH]`
- `site:ticketmaster.com VENUE NAME`

### Ticket Platforms
- Ticketmaster
- StubHub
- SeatGeek
- AXS
- Venue direct sites

## Output Format

```
🎵 Concert Monitor — [DATE RANGE]

📍 [METRO AREA 1]

📅 Fri [DATE]
• [Artist] @ [Venue] — [Time] — [Price or "Check tickets"]
• [Artist] @ [Venue] — [Time] — [Price]

📅 Sat [DATE]
• [Artist] @ [Venue] — [Time] — [Price]

📅 Mon–Thu [DATES]
• [Artist] @ [Venue] — [Date, Day, Time] — [Price]

📍 [METRO AREA 2]
[etc.]
```

## Rules

- Focus on the next 2 weeks of shows (configurable)
- Include: date, day of week, start time, artist(s), venue, ticket price
- Group by metro area, then by date (soonest first)
- Only include shows with confirmed dates — don't guess
- Mark sold out shows
- If price unavailable, say "Check tickets" with a link
- Sort by date ascending

## Delivery

Supports multiple delivery methods:
- **Email**: via AgentMail
- **Telegram**: via Hermes send_message
- **Discord**: via Hermes send_message
- **Local file**: save to disk

Configure in `config.yaml`.

IMPORTANT: When delivering via email through AgentMail, send the email exactly ONCE. Do not call the send method multiple times — the agent should compose the full digest, send a single email, then report back.

## Single-Show Lookup From a Ticket Alert

When a Bandsintown/venue alert email arrives and the user asks about the show, resolve it to a real ticket page this way:

1. Fetch the alert email's HTML from AgentMail (inbox API with the inbox's key from `~/.hermes/.env`) and regex out the `<a href>` anchors with their link text.
2. Alert emails bundle tracking redirects (SendGrid `ct.sendgrid.net/ss/c/...`) that return 403 to direct HTTP fetches. Open one in the browser instead and read the final URL — that gives the canonical event page (e.g. `bandsintown.com/e/<id>`). Note the alert may include several events' "Tickets" links (promoted similar artists); match the anchor to the headliner event, not the first link.
3. Bandsintown event pages sit behind Cloudflare for the browser but `web_extract` reaches them — use it to confirm date/venue.
4. Ticketmaster blocks automated access outright (consent wall, then "Your Browsing Activity Has Been Paused"). Don't burn turns retrying it. Get the official `ticketmaster.com/event/<id>` link from the venue's own site — venue splash pages list each show with a Get Tickets deep link — and confirm date, doors/show times, and lineup there.
5. Run `web_search` on the tour name for the announce coverage; news articles carry the presale/on-sale schedule (Spotify Reserved, artist, Live Nation/Citi presales, general on-sale) that venue and ticket pages omit before on-sale day.

When aggregator listings disagree on a venue's address, trust the venue's own site.

Report format for a single show: artist/headliner vs. opener, venue (which one if the city has similarly named venues), date, doors/show times, official ticket link, then the presale/on-sale ladder with dates and times in the venue's local zone.

## Pitfalls

- **Don't hallucinate shows.** Only list concerts you actually found via search. If nothing comes up for a venue, skip it.
- **Date format consistency.** Always include the day of week: "Fri May 2" not just "May 2"
- **Venue accuracy.** Many cities have venues with similar names — double-check you have the right one.
- **Price ranges.** If you find a range ($30-$60), list the range. If only resale available, note "Resale from $X".
- **Don't list festivals unless music-focused.** A food festival with a band isn't a concert.
- **Keep it scannable.** The whole point is to quickly see what's coming up.
- **Some venues don't list on major platforms.** Check venue websites directly for smaller clubs.
- **Timezone awareness.** Show times are local to the venue — note the timezone if delivering to a different one.
- **AgentMail SDK sending pattern:** When sending via AgentMail in cron sessions, use `client.inboxes.messages.send()` — NOT `client.inboxes.messages(inbox_id)` which raises `TypeError: 'MessagesClient' object is not callable`. The correct pattern:
  ```python
  from agentmail import AgentMail
  client = AgentMail()
  result = client.inboxes.messages.send(
      inbox_id="you@example.com",
      to="recipient@example.com",
      subject="🎵 Concert Monitor — DATE",
      html=html_body,
      text=text_body,
  )
  ```
  See the `agentmail` skill for full SDK reference and pitfalls.

## Ticket On-Sale Alert (announced show)

When the user asks to be alerted for a show whose on-sale is already
announced (the venue page carries an ON SALE badge), the drop date is
a known fact — alert AT the drop, don't wait to discover it:

1. **Resolve the ladder first** from the announce coverage (artist
   presale vs general, dates/times in the venue's local zone) and get
   the official `ticketmaster.com/event/<id>` link from the venue's
   own event page — the badge renders as a TM deep link.
2. **One-shot no-agent reminders** fire ~7 min before each drop
   (09:53 for a 10:00 sale). Create with absolute ISO one-shot
   schedules (`2026-10-30T09:53:00`), `deliver: discord`, `no_agent:
   true`, script = a one-line `echo` with the TM link. `no_agent` jobs
   are exempt from the cron model-pin rule. NEVER test-fire a one-shot
   reminder — a manual run delivers the real message at the wrong
   time; verify the schedule + `next_run_at` in jobs.json instead.
3. **Page-watch monitor** on the venue event page for what the
   reminders can't cover: badge → FIND TICKETS (on sale now), SOLD
   OUT, cancelled/postponed/rescheduled, date/doors/show changes.
   Reference script: `~/.hermes/scripts/chvrches_anthem_watch.py`
   (extract date/doors/show + the artist's TM anchor href+text, hash
   those lines only). PITFALL: event pages carry policy boilerplate
   ("tickets ... can be cancelled at the discretion of ...") that
   false-positives a cancellation marker forever — scan markers ONLY
   in a window ending ~30 chars past the badge phrase, never the
   whole page. Pick cron minutes no existing job fires on, pin the
   wake agent per the cron-job-administration rule, and make prompt
   rule 0 = one-line "watch armed" (baseline always runs the agent).
   Verified 2026-10-24 end-to-end: identical-hash tick = silent
   no_change, badge flip = wake, Discord delivery confirmed in the
   ledger/API.
4. The watch stays alive until the show (sold-out can relist); the
   wake-agent prompt pauses the job itself if the event is
   cancelled/rescheduled.

## Cron Setup

Run weekly via Hermes cron:

```
Schedule: "0 9 * * 1"  (every Monday at 9am)
```

Or use the Hermes CLI:
```bash
hermes cron add --name "concert-monitor" --schedule "0 9 * * 1" --prompt "Load the concert-monitor skill and run the weekly concert digest."
```
