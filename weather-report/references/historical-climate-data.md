# Historical / climate data pulls (daily archives)

When the user asks for past weather statistics (season totals, per-storm averages, records), NWS forecast APIs won't help — they only serve current/forecast data. Pull daily archives from the Iowa Environmental Mesonet (IEM) instead; no API key needed.

## Station discovery: snowfall lives in the CO-OP network

- ASOS/airport stations (network like `VA_ASOS`) do NOT report snowfall in IEM's daily archive — the `snow` field comes back null for every row even though temps/wind/precip are populated. Official snowfall is measured by NWS co-op observers.
- Find the co-op station via the network geojson, then filter by name:
  ```
  curl -s https://mesonet.agron.iastate.edu/geojson/network/{STATE}_COOP.geojson
  ```
  Properties include `sid` (use this as the station ID), `sname`, `county`, `ncei91`, and `archive_end` (null = still reporting).
- Example: Winchester VA → station `WSTV2`, network `VA_COOP` (Frederick County). Airport KOKV/OKV is useless for snow.

## Pulling the data

Use the JSON API, one call per calendar year:
  ```
  curl -s "https://mesonet.agron.iastate.edu/api/1/daily.json?station={SID}&network={NET}&year={Y}"
  ```
Each row has `date`, `snow`, `snowd` (depth), `precip`, `min_tmpf`/`max_tmpf`. Some rows have `snow: null` — check the non-null count for your window before computing statistics, and report seasons with heavy null coverage as data gaps rather than zeros (a co-op station can miss a whole winter of reports).

Pitfalls:
- The older `cgi-bin/request/daily.py` CSV endpoint ignores the `var=snow` parameter and returns only station/day/network columns, and it rate-limits aggressively (`Too many requests from your IP address`). Prefer the `api/1/daily.json` endpoint; if you do use the CSV endpoint, space calls out with `sleep`.
- ACIS (rap.ucar.edu / acis.uwm.edu) APIs may return empty bodies from this environment — don't burn calls retrying them; go to IEM.
- Trace snowfall can appear as a tiny nonzero value (e.g. 0.0001). Treat anything below 0.1 in as trace/unmeasurable when defining storm events.

## Computing per-storm statistics

Define a storm as a run of consecutive days with snow >= 0.1 in, merging runs separated by one day or less. State the definition in the answer — different merge rules change the event count. Sum snow per event, then report average, median, and a per-season table. Use Jul 1–Jun 30 'snow seasons' (labeled e.g. 2020-21) for winter stats, not calendar years, and say which window you used when the user's range is ambiguous (e.g. '2020-2025').
