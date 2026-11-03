---
name: weather-report
description: Fetch detailed weather conditions for any US location using NWS data. Returns current conditions, today's forecast, and 5-day outlook with weather alerts.
version: 1.0.0
author: hermes
license: MIT
metadata:
  hermes:
    tags: [weather, nws, forecast, conditions]
    related_skills: [web-content-extraction]
prerequisites:
  tools: [browser_navigate, browser_snapshot]
  notes: >-
    Use browser tools for NWS/weather.gov data — web_extract returns summaries,
    not full forecast tables. browser_snapshot(full=True) is required to capture extended
    forecast rows; the compact default omits most data.
    NOTE: web_search is a native Hermes agent tool, NOT importable in execute_code.
    Do NOT try `from hermes_tools import web_search` in execute_code — it will fail.
    Use browser_navigate to weather.gov URLs directly instead.
---

# Weather Report

Fetch detailed weather data for US locations using National Weather Service (NWS) data.

## Workflow

1. **Search for NWS data** using web_search (native agent tool, not importable in execute_code):
   ```
   web_search("{location} weather forecast site:weather.gov")
   ```
   Or navigate directly if you know the coordinates:
   ```
   browser_navigate("https://forecast.weather.gov/MapClick.php?lat={lat}&lon={lon}")
   ```

2. **Use browser for detailed NWS data** - weather.gov pages have rich structured data:
   ```python
   browser_navigate(f"https://forecast.weather.gov/MapClick.php?lat={lat}&lon={lon}")
   browser_snapshot(full=True)  # ← Required! Compact mode omits extended forecast rows
   ```

3. **Parse current conditions** from the page:
   - Temperature, humidity, wind, barometer
   - Sky conditions, visibility, dew point

4. **Extract extended forecast** (5-7 days):
   - High/low temps, conditions, precipitation chance
   - Note any weather alerts

5. **Format output** with clear sections:
   - Current conditions table (temp, humidity, wind, etc.)
   - Today's forecast (high/low, conditions)
   - 5-day outlook table
   - Weather alerts (if any)
   - Source attribution

## Location Coordinates

For Winchester, VA: `lat=39.18, lon=-78.18`

For other locations, use web_search to find the NWS point forecast page, which shows coordinates.

## Output Format

⚠️ CRITICAL: pick the format from the actual delivery target, not from this skill. Chat channels (Telegram, Discord) do NOT render markdown tables or codeblocks well, so anything delivered to chat must be PLAIN TEXT only: no markdown tables (no `|` pipes), no code fences, no table syntax. Use emoji, bold, line breaks, and indentation instead. Email or file deliverables hold markdown fine, so when a job's own prompt asks for a markdown body (the Weekly Energy Snapshot does), follow the prompt and keep tables out of anything that also lands in chat. The examples below are the chat-safe form.

✅ Good (plain text):
🌤️ Winchester, VA Weather Report
📅 Tuesday, April 28

📍 Current Conditions (7:55 AM EDT)
🌡️ Temperature: 52°F (11°C) — Partly Cloudy
💧 Humidity: 67%
💨 Wind: 8 mph NW
👁️ Visibility: 10 mi
📊 Barometer: 30.12 in

📅 Today's Forecast
☀️ Day: High 68°F — Mostly Sunny
🌙 Night: Low 45°F — Clear

🔮 5-Day Outlook
• Tue 4/28: 68°F / 45°F — Mostly Sunny ☀️ — 0%
• Wed 4/29: 72°F / 50°F — Partly Cloudy ⛅ — 10%
• Thu 4/30: 65°F / 48°F — Showers 🌧️ — 60%
• Fri 5/1: 60°F / 42°F — Rain 🌧️ — 70%
• Sat 5/2: 63°F / 44°F — Mostly Sunny ☀️ — 10%

⚠️ Weather Alerts
No active alerts.
📡 Data: weather.gov (KOKV)

❌ Bad (don't do this — codeblocks with markdown tables):
```
| Condition | Value |
|-----------|-------|
| Temp | 52°F |
```

No code fences at all. No `|` pipe tables.

## Cron Delivery Note

When running as a cron job with `deliver: telegram` or `deliver: email`, the output is automatically routed. Do NOT call send_message or use terminal commands to send. Just return the formatted report as the final response.

## Pitfalls

- **web_extract loses current conditions data (CRITICAL):** `web_extract` on the NWS MapClick page reliably returns the forecast table but consistently fails to parse current conditions — temperature and humidity come back as "N/A" or are missing entirely. This was confirmed across 4+ consecutive daily runs (May 29–June 1, 2026). **Fix:** Use the NWS API directly via terminal for current conditions:
  ```bash
  curl -s "https://api.weather.gov/stations/KOKV/observations/latest" | python3 -c "
  import sys, json
  d = json.load(sys.stdin)['properties']
  temp_c = d.get('temperature',{}).get('value')
  temp_f = round(temp_c * 9/5 + 32) if temp_c else 'N/A'
  humid = d.get('relativeHumidity',{}).get('value')
  print(f'Temp: {temp_f}°F | Humidity: {humid}%')
  "
  ```
  Then use `web_extract` only for the forecast table. Alternatively, use `browser_navigate` + `browser_snapshot(full=True)` which captures both.
- **Do NOT import web_search in execute_code** — `from hermes_tools import web_search` will fail with ModuleNotFoundError or ImportError. `web_search` is a native Hermes agent tool available in the agent's tool context, not a Python module. Use it as a direct tool call, or use `browser_navigate` to weather.gov URLs directly.
- **Avoid DDGS in execute_code** - the package doesn't persist across sandbox executions. Use web_search as a direct agent tool call instead.
- **web_extract may return summaries** not full data. Use browser tools or the NWS API for comprehensive data.
- **NWS API for current conditions:** Use `https://api.weather.gov/stations/{STATION_ID}/observations/latest` for real-time temp, humidity, wind, dewpoint, pressure, visibility. Station IDs: KOKV (Winchester VA), KBOU (Denver CO), KBWI (Baltimore-Washington). **User-Agent header is required** (e.g. `User-Agent: hermes-agent`) — NWS returns 403 without it.
- **KOKV (Winchester Regional) intermittently returns all null values.** Observed on June 8, 2026 — all fields (temperature, humidity, wind, etc.) came back as null with qualityControl "Z". This appears to be a station reporting issue, not an API problem. **Fallback pattern:** If KOKV returns nulls, try KMRB (Martinsburg, WV — ~25 mi north, similar conditions) or KIAD (Dulles — ~60 mi east). Always check the first response for nulls before assuming the data is good:
  ```bash
  # Quick null check — if temperature is null, fall back to KMRB
  curl -s -H "User-Agent: hermes-agent" "https://api.weather.gov/stations/KOKV/observations/latest" | python3 -c "
  import sys, json
  d = json.load(sys.stdin)['properties']
  if d.get('temperature',{}).get('value') is None:
      print('KOKV_NULL')
  else:
      print('KOKV_OK')
  "
  ```
  Nearby fallback stations: KMRB (Martinsburg, WV), KIAD (Dulles, VA), KSHD (Shenandoah Valley, VA).

- **NWS API for multi-day forecast (browser-free path, use when Chrome is unavailable):** Two-step chain that returns the same Today/Tonight/Tomorrow/Tomorrow Night period structure as the MapClick page:
  ```bash
  # Step 1: Resolve lat/lon to a gridpoint + get the forecast URL
  curl -s -H "User-Agent: hermes-agent" \
    "https://api.weather.gov/points/{lat},{lon}"
  # → properties.forecast is the URL to hit
  # → properties.forecastGridData has raw hourly data
  ```
  ```bash
  # Step 2: Hit the forecast URL
  curl -s -H "User-Agent: hermes-agent" "{forecast_url}"
  # → properties.periods[] has name, temperature, shortForecast,
  #   windSpeed, windDirection, probabilityOfPrecipitation, detailedForecast
  ```
  Useful coordinates to have on hand: Baltimore Inner Harbor 39.2904,-76.6122 · Fells Point 39.2893,-76.5878 · Federal Hill 39.2795,-76.6127 · DC National Mall 38.8893,-77.0260. The gridpoint resolves to the nearest NWS forecast office (e.g. LWX for Mid-Atlantic) and grid cell, so lat/lon doesn't need to be exact.
  Combine with `stations/K{ID}/observations/latest` for current conditions to round out the report — the full API path works without browser_navigate, browser_snapshot, or web_extract.
- **NWS pages are accessible** - no authentication needed for weather.gov.
- **Temperature in Fahrenheit** - US NWS uses °F; convert to °C for international if needed (not for US users).

## Historical / climate data

For past-weather statistics (season snow totals, per-storm averages), see `references/historical-climate-data.md` — pull daily archives from the IEM JSON API using the state's CO-OP network (ASOS/airport stations don't report snowfall).

## Validated With

Tested with Winchester, VA on 2026-03-25. Successfully retrieved current conditions (39°F, partly cloudy), extended forecast, and confirmed no active alerts. Updated 2026-04-27: converted output format to plain text (no markdown tables or codeblocks) for Telegram compatibility.

## Example

**Input:** "Get a weather report for Denver, CO"

**Expected output (plain text, no markdown tables, no codeblocks):**
🌤️ **Denver, CO Weather Report**
📅 Friday, April 03, 2026

📍 **Current Conditions (6:53 AM MDT)**
🌡️ Temperature: 42°F (6°C) — Partly Cloudy
💧 Humidity: 55%
💨 Wind: 8 mph NW
👁️ Visibility: 10 mi
📊 Barometer: 30.12 in

📅 **Today's Forecast**
☀️ Day: High 61°F — Sunny
🌙 Night: Low 34°F — Clear

🔮 **5-Day Outlook**
• Sat 4/4: 64°F / 36°F — Sunny ☀️ — 0%
• Sun 4/5: 58°F / 34°F — Partly Cloudy ⛅ — 10%
• Mon 4/6: 55°F / 33°F — Rain 🌧️ — 60%
• Tue 4/7: 50°F / 30°F — Snow 🌨️ — 80%
• Wed 4/8: 48°F / 29°F — Mostly Sunny ☀️ — 5%

⚠️ **Weather Alerts**
No active alerts.
📡 _Data: weather.gov (KBOU)_