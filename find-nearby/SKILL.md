---
name: find-nearby
description: Find nearby places (restaurants, cafes, bars, pharmacies) from Telegram location pins or inline place mentions — the weekend-planner cron entry point. Overpass with a Nominatim fallback; exit 2 means the map engines are down, not that nothing is nearby.
version: 1.0.0
metadata:
  hermes:
    tags: [location, maps, nearby, places, restaurants, local]
    related_skills: []
---

# Find Nearby — Local Place Discovery

Find restaurants, cafes, bars, pharmacies, and other places near any location. Uses OpenStreetMap (free, no API keys). Works with:

- **Coordinates** from Telegram location pins (latitude/longitude in conversation)
- **Addresses** ("near 123 Main St, Springfield")
- **Cities** ("restaurants in downtown Austin")
- **Zip codes** ("pharmacies near 90210")
- **Landmarks** ("cafes near Times Square")

## Quick Reference

```bash
# By coordinates (from Telegram location pin or user-provided)
python3 SKILL_DIR/scripts/find_nearby.py --lat <LAT> --lon <LON> --type restaurant --radius 1500

# By address, city, or landmark (auto-geocoded)
python3 SKILL_DIR/scripts/find_nearby.py --near "Times Square, New York" --type cafe

# Multiple place types
python3 SKILL_DIR/scripts/find_nearby.py --near "downtown austin" --type restaurant --type bar --limit 10

# JSON output
python3 SKILL_DIR/scripts/find_nearby.py --near "90210" --type pharmacy --json
```

### Parameters

| Flag | Description | Default |
|------|-------------|---------|
| `--lat`, `--lon` | Exact coordinates | — |
| `--near` | Address, city, zip, or landmark (geocoded) | — |
| `--type` | Place type (repeatable for multiple) | restaurant |
| `--radius` | Search radius in meters | 1500 |
| `--limit` | Max results | 15 |
| `--json` | Machine-readable JSON output | off |

### Common Place Types

`restaurant`, `cafe`, `bar`, `pub`, `fast_food`, `pharmacy`, `hospital`, `bank`, `atm`, `fuel`, `parking`, `supermarket`, `convenience`, `hotel`

## Workflow

1. **Get the location.** Look for coordinates (`latitude: ... / longitude: ...`) from a Telegram pin, or ask the user for an address/city/zip.

2. **Ask for preferences** (only if not already stated): place type, how far they're willing to go, any specifics (cuisine, "open now", etc.).

3. **Run the script** with appropriate flags. Use `--json` if you need to process results programmatically. **Check the exit code**: `2` means every map engine failed (an outage), which is a different answer from an empty result set and must be reported as such.

4. **Present results** with names, distances, and Google Maps links. Convert distances to US customary units (feet for < 1 mile, miles for >= 1 mile) since user is in the US. If the user asked about hours or "open now," check the `hours` field in results — if missing or unclear, verify with `web_search`.

5. **For directions**, use the `directions_url` from results, or construct: `https://www.google.com/maps/dir/?api=1&origin=<LAT>,<LON>&destination=<LAT>,<LON>`

## Distance Conversion

The script outputs distances in meters. Convert to US units for display:
- < 1609m: show in feet (1m = 3.28 ft)
- >= 1609m: show in miles (1609m = 1 mile)

Example: 78m → 256 ft, 1.3km → 0.8 miles

## Overpass saturation: never report an outage as "nothing nearby"

Overpass is capacity-limited, not dependable. Measured 2026-11-01: `overpass-api.de`
returned HTTP 502 (and, from the VPS, its documented "request queue is full" page) while
`overpass.kumi.systems` completed TLS and then never sent a byte (20-25s hangs).
`private.coffee` and `openstreetmap.ru` hung too, `osm.jp` failed fast, `osm.ch` answers
but carries Swiss data only. Re-measured 2026-11-02: the same two mirrors gave 502 and a
12s timeout while Nominatim answered in 0.43s with 9 real cafes.

Before the fix the script turned that into `No cafe found within 3000m` after 30s of
silence — a false negative that reads as a fact. The script now encodes the lesson:

- each Overpass mirror gets `OVERPASS_ATTEMPT_TIMEOUT` (8s), so a dead pair costs ~16s;
- when both fail it falls back to a bounded Nominatim search (`nominatim_nearby`), which
  answers category words ("cafe", "pharmacy", "fuel") directly in well under a second
  and is clipped to the true radius because a viewbox is square;
- output names the engine: `Found 4 places within 3000m (via nominatim):`;
- if BOTH engines fail it exits 2 with "this is an outage, NOT a valid 'nothing nearby'
  answer". Say the map service is unreachable, retry later, and never write "no
  restaurants nearby" from an exit-2 run.

`~/.hermes/profiles/voice/scripts/places.py` is the other working implementation
(Nominatim-first, cuisine-aware, cached, stale-cache fallback). Use it when this script
is unavailable or when the keyword is not a plain OSM amenity ("coffee shop", "burrito").

## Tips

- If results are sparse, widen the radius (1500 → 3000m)
- For "open now" requests: check the `hours` field in results, cross-reference with `web_search` for accuracy since OSM hours aren't always complete
- Zip codes alone can be ambiguous globally — prompt the user for country/state if results look wrong
- The script uses OpenStreetMap data which is community-maintained; coverage varies by region
