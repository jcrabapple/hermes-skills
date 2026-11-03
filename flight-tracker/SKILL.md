---
name: flight-tracker
description: Track flights using AviationStack API — real-time status, gate changes, delays, terminal info. Parse airline booking emails to auto-discover flights. Cron monitoring on travel days.
author: hermes
category: travel
---

# Flight Tracker Skill

Track flights in real-time: status, gates, terminals, delays, baggage claims.
Automatically discovers flights by parsing airline confirmation emails.
Monitors upcoming flights on travel days via cron.

## Prerequisites

1. AviationStack API key (free tier: 500 req/month)
2. AgentMail inbox for receiving airline emails
3. `curl` installed

## Configuration

**API Key**: Set `AVIATIONSTACK_API_KEY` in `~/.hermes/.env` or pass directly.

The API key is: `<aviationstack-api-key>`

**AgentMail Inbox**: `you@example.com` — users forward booking confirmations here.

## AviationStack API Endpoints

### Base URL
```
https://api.aviationstack.com/v1/flights
```

### Query Parameters

| Parameter | Description | Example |
|-----------|-------------|---------|
| `access_key` | API key (required) | `68ae65ac...` |
| `flight_iata` | Flight number (IATA) | `UA123` |
| `flight_icao` | Flight number (ICAO) | `UAL123` |
| `dep_iata` | Departure airport | `SFO` |
| `arr_iata` | Arrival airport | `OGG` |
| `dep_icao` | Departure airport (ICAO) | `KSFO` |
| `arr_icao` | Arrival airport (ICAO) | `PHOG` |
| `airline_iata` | Airline code | `UA` |
| `flight_status` | Filter by status | `active`, `landed`, `scheduled`, `cancelled` |
| `date` | Flight date | `2026-04-05` |

### Example Calls

```bash
# Track specific flight
curl -s "https://api.aviationstack.com/v1/flights?access_key=KEY&flight_iata=UA123"

# All flights SFO → OGG today
curl -s "https://api.aviationstack.com/v1/flights?access_key=KEY&dep_iata=SFO&arr_iata=OGG"

# All United flights today
curl -s "https://api.aviationstack.com/v1/flights?access_key=KEY&airline_iata=UA&date=2026-04-05"

# Active flights only
curl -s "https://api.aviationstack.com/v1/flights?access_key=KEY&flight_iata=UA123&flight_status=active"
```

### Response Structure

Key fields in the response:
- `flight_status`: `scheduled`, `active`, `landed`, `cancelled`, `diverted`, `incident`
- `departure.gate`, `departure.terminal`, `departure.delay` (minutes)
- `arrival.gate`, `arrival.terminal`, `arrival.baggage`, `arrival.delay`
- `aircraft.registration` — tail number
- `flight.codeshared` — if this is a codeshare, the actual operating flight
- `departure.scheduled`, `departure.estimated`, `departure.actual` — ISO timestamps

### Free Tier Limitations
- 500 requests per month
- HTTP only (no HTTPS) — use `http://` not `https://` for the API
- No live position data (use OpenSky Network for that)
- Limited to current day + near-future schedules

## Email Parsing

When a United Airlines (or other airline) confirmation email arrives at `you@example.com`:

1. Use AgentMail tools to list threads/messages in the inbox
2. Look for emails with subjects like:
   - "Your itinerary" / "Flight confirmation" / "Booking confirmed"
   - "Change to your trip" / "Gate change" / "Flight schedule update"
3. Extract:
   - **Flight numbers** (e.g., UA 1234, UA 5678)
   - **Dates** (departure and return)
   - **Airports** (origin and destination, IATA codes)
   - **Confirmation code / PNR** (6-character alphanumeric)
   - **Times** (scheduled departure/arrival)

## Typical Workflow

### On-Demand Flight Check

```bash
curl -s "https://api.aviationstack.com/v1/flights?access_key=KEY&flight_iata=UA123" | \
python3 -c "
import json, sys
data = json.load(sys.stdin)
for f in data.get('data', []):
    dep = f['departure']
    arr = f['arrival']
    status = f['flight_status']
    print(f\"{f['flight']['iata']} — {status}\")
    print(f\"  Departure: {dep['airport']} ({dep['iata']})\")
    print(f\"    Terminal: {dep.get('terminal', 'N/A')}, Gate: {dep.get('gate', 'N/A')}\")
    print(f\"    Scheduled: {dep['scheduled']}\")
    if dep.get('delay'): print(f\"    Delay: {dep['delay']} min\")
    print(f\"  Arrival: {arr['airport']} ({arr['iata']})\")
    print(f\"    Terminal: {arr.get('terminal', 'N/A')}, Gate: {arr.get('gate', 'N/A')}\")
    print(f\"    Scheduled: {arr['scheduled']}\")
    if arr.get('baggage'): print(f\"    Baggage: {arr['baggage']}\")
    if arr.get('delay'): print(f\"    Delay: {arr['delay']} min\")
    # Handle codeshare info
    cs = f.get('flight', {}).get('codeshared')
    if cs:
        print(f\"  Operated as: {cs['airline_iata']}{cs['flight_number']} ({cs['airline_name']})\")
    print()
"
```

### Cron Monitoring on Travel Day

Create a cron job that:
1. Checks all upcoming flights for the user (stored list or from recent emails)
2. Compares current gate/delay status to last known state
3. Alerts only on **changes** (gate change, new delay, status change)

Polling frequency: every 30 minutes from 4 hours before departure until wheels up.

### Key Hawaii Routes

Common routes to/from Maui (OGG):
- **SFO → OGG**: UA 1749, UA 287, HA 51, AS 879, WN 1234
- **LAX → OGG**: UA 1175, HA 11, AS 895, WN 2300
- **SEA → OGG**: AS 857, DL 475, HA 27
- **DEN → OGG**: UA 1647, WN 3456
- **OGG → SFO** (return): UA 1746, UA 286, HA 50, AS 878

## Common IATA Airport Codes

| Code | Airport | City |
|------|---------|------|
| SFO | San Francisco International | San Francisco, CA |
| LAX | Los Angeles International | Los Angeles, CA |
| SEA | Seattle-Tacoma International | Seattle, WA |
| DEN | Denver International | Denver, CO |
| OGG | Kahului Airport | Maui, HI |
| HNL | Daniel K. Inouye Intl | Honolulu, Oahu, HI |
| KOA | Kona International | Big Island, HI |
| LIH | Lihue Airport | Kauai, HI |
| IAD | Dulles International | Washington DC area |
| EWR | Newark Liberty | New Jersey |
| ORD | O'Hare International | Chicago, IL |

## Common Airline IATA Codes

| Code | Airline |
|------|---------|
| UA | United Airlines |
| HA | Hawaiian Airlines |
| AS | Alaska Airlines |
| WN | Southwest Airlines |
| DL | Delta Air Lines |
| AA | American Airlines |
| B6 | JetBlue |
| NK | Spirit Airlines |

## Pitfalls

1. **HTTP only** — AviationStack free tier requires `http://`, not `https://`. Using HTTPS returns auth errors.
2. **Codeshares** — The API returns both the marketed flight and the actual operating flight. Always check `flight.codeshared` for the real flight number.
3. **Rate limits** — 500 req/month on free tier. Don't poll more than every 30 min on travel days.
4. **Time zones** — All timestamps are UTC. Convert to local (ET for user, HST for Hawaii = UTC-10).
5. **Gate null values** — Gates may be null until 2-3 hours before departure. This is normal.
6. **Historical data** — Free tier doesn't support historical flight lookups beyond scheduled data.
