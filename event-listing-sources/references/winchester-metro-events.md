# Winchester, VA metro — proven sources + printable calendar artifact

## Sources (in order of yield)

1. **Visit Winchester CVB** (`visitwinchesterva.com`) — the anchor calendar. Event pages are server-rendered (`/event/<slug>/`), `web_extract` works directly; recurring series live under `/series/<slug>/` and list all future dates. Pull candidate slugs via `site:visitwinchesterva.com/event <month topic>` searches, then batch-extract detail pages (5 per `web_extract` call).
2. **Venue/organization season schedules** — a single season-subscription page beats per-event searches. Example: Winchester Little Theatre publishes ALL performance dates for a production on one page (`/tickets/renewing-reserved-seat-season-subscriptions`). For any recurring/season venue, search for the season schedule page first.
3. **City government events** (`winchesterva.gov/News-Happenings/Events/`) — parades, tree lightings, application deadlines. Search `winchesterva.gov <event> <year>`.
4. **Local newspaper bulletin board** — Winchester Star's community bulletin board (`winchesterstar.com/eedition/community-bulletinboard`) carries small events (cemetery programs, dance nights, veteran ceremonies) that CVB calendars miss.
5. **Venue own sites** — breweries/venues with WordPress event calendars (e.g. Vibrissa `vibrissabeer.com/event/<slug>/<date>`), parseable server-side.

Pitfalls: **Bandsintown blocks this metro's programmatic access** — lean on venue calendars instead of the keyless JSON endpoint. **Small-city media aggregator pages** (allevents.in) are scrape-tolerable for cross-checks but never sole source. **Seasonal productions**: the CVB page gives the run window only; get exact per-night dates from the venue's season page before putting dates on anything.

## Printable calendar deliverable (single-page letter, B&W laser)

Workflow that produced a verified one-pager on the first revision:

1. Build an HTML file with `@page { size: letter portrait; margin: 0.35in }` and a `table-layout: fixed` 7-col grid. B&W laser rules: pure `#000` on `#fff` only, hairline `0.75pt` borders, no fills/backgrounds/shadows; body text 6.5pt with bold times; abbreviations keyed in a legend line; dense recurring detail (run dates, prices, hours) pushed to footnotes below the grid so cells stay uncluttered.
2. Render and count pages in one command:
   `chromium-browser --headless --no-sandbox --print-to-pdf=OUT.pdf --no-pdf-header-footer IN.html` then `pdfinfo OUT.pdf | grep Pages`.
3. **Expect 2 pages on the first pass** if cells are dense. Fix by cutting, not shrinking: trim wording to venue abbreviations, move detail to footnotes, then reduce font 8pt→6.5pt and cell height. Shrink alone rarely saves a dense month.
4. **Verify visually before delivering**: `pdftoppm -png -r 100 OUT.pdf` and vision-check for clipped cell text (dense cells clip silently — `overflow: hidden` hides the cut without any warning).
5. Deliver the PDF as the primary artifact plus the HTML so the user can edit and re-print.
