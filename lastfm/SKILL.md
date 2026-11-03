---
name: lastfm
description: >-
  Interact with the Last.fm music data API: lookup user listening history,
  get artist/album/track metadata, discover similar music via collaborative
  filtering, explore global and per-country charts, browse by tag, search by
  artist/album/track, manage tags, and scrobble or love tracks. Use when
  the user asks about music data, listening statistics, music recommendations,
  similar artists, charts, scrobbling, or loving tracks.
metadata:
  tags: [music, lastfm, scrobbling, api-client, music-discovery]
  source: https://www.last.fm/api
related_skills:
  - new-music-digest
  - deezer-playlist-creator
  - deezer
prerequisites:
  secrets:
    - name: LASTFM_API_KEY
      stored_in: Infisical (project af3b8a09, env dev)
      description: Last.fm API key for all read operations
      how_to_get: |
        1. Go to https://www.last.fm/api/account/create
        2. Create an API account (free, requires Last.fm account)
        3. Copy the API key
    - name: LASTFM_USERNAME
      stored_in: Infisical (project af3b8a09, env dev)
      description: Default Last.fm username for user queries
    - name: LASTFM_API_SECRET
      stored_in: Infisical (project af3b8a09, env dev) — OPTIONAL
      description: API secret (shared secret). Only needed for write operations (scrobble, love, now-playing).
    - name: LASTFM_SESSION_KEY
      stored_in: Infisical (project af3b8a09, env dev) — OPTIONAL
      description: Session key for authenticated write operations. See references/auth-flow.md.
---

# Last.fm

Last.fm music data API. All calls are HTTP GET (read) or POST (write) to `https://ws.audioscrobbler.com/2.0/`.

## Setup

```python
import os, requests, hashlib, time

# Load from Infisical (preferred)
# eval "$(infisical-login)" && eval "$(infisical-env)"
# Or in a script run via: infisical run --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev -- python3.14 script.py

LASTFM_KEY = os.environ["LASTFM_API_KEY"]
LASTFM_USER = os.environ.get("LASTFM_USERNAME", "<your-lastfm-username>")
BASE_URL = "https://ws.audioscrobbler.com/2.0/"

def lastfm_get(method, **params):
    params["method"] = method
    params["api_key"] = LASTFM_KEY
    params["format"] = "json"
    headers = {"User-Agent": "hermes-agent/1.0 (personal assistant; +https://github.com/jcrabapple)"}
    r = requests.get(BASE_URL, params=params, headers=headers, timeout=10)
    r.raise_for_status()
    return r.json()
```

Get an API key at https://www.last.fm/api/account/create (free, requires a Last.fm account).

## Read Operations — Python Examples

### User queries — "what am I listening to"

```python
# Profile + stats
info = lastfm_get("user.getinfo", user=LASTFM_USER)

# Recent listening
recent = lastfm_get("user.getrecenttracks", user=LASTFM_USER, limit=10)

# Top artists by period (overall, 7day, 1month, 3month, 6month, 12month)
top_artists = lastfm_get("user.gettopartists", user=LASTFM_USER, period="7day", limit=10)

# All-time top tracks
top_tracks = lastfm_get("user.gettoptracks", user=LASTFM_USER, period="overall", limit=10)

# Top albums
top_albums = lastfm_get("user.gettopalbums", user=LASTFM_USER, period="1month", limit=10)

# Loved tracks
loved = lastfm_get("user.getlovedtracks", user=LASTFM_USER)

# Friends (social graph). recenttracks=1 includes each friend's now-playing.
friends = lastfm_get("user.getfriends", user=LASTFM_USER, recenttracks=1)

# Available weekly chart periods
weekly = lastfm_get("user.getweeklychartlist", user=LASTFM_USER)

# Recent tracks in a date range (ISO 8601 dates → UNIX timestamps)
from datetime import datetime
ts_from = int(datetime(2026, 6, 1).timestamp())
ts_to = int(datetime(2026, 6, 30).timestamp())
june_tracks = lastfm_get("user.getrecenttracks", user=LASTFM_USER,
                          from_=ts_from, to=ts_to, limit=200)
```

### Music discovery — "what's similar to X"

```python
# Similar artists (collaborative filtering)
similar = lastfm_get("artist.getsimilar", artist="Sleep Token", limit=10)

# Artist info (bio, stats, tags)
artist_info = lastfm_get("artist.getinfo", artist="Bilmuri", autocorrect=1)

# Artist top tracks (by scrobble count)
artist_top = lastfm_get("artist.gettoptracks", artist="Jimmy Eat World", limit=10)

# Track-level similarity
track_similar = lastfm_get("track.getsimilar", artist="Spiritbox", track="Holy Roller")

# Album info (tracklist, metadata)
album = lastfm_get("album.getinfo", artist="Ankor", album="Beyond the Wall of Time")

# Artist top tags
tags = lastfm_get("artist.gettoptags", artist="Sleep Token")
```

### Charts — "what's popular"

```python
# Global top artists
global_artists = lastfm_get("chart.gettopartists", limit=20)

# Global top tracks
global_tracks = lastfm_get("chart.gettoptracks", limit=20)

# Per-country top artists
japan_artists = lastfm_get("geo.gettopartists", country="Japan", limit=20)

# Per-country top tracks
germany_tracks = lastfm_get("geo.gettoptracks", country="Germany", limit=20)

# Hyped/up-and-coming tracks
hyped = lastfm_get("chart.gethypedtracks", limit=20)
```

### Tag browsing — "explore by genre"

```python
# Top artists for a tag
tag_artists = lastfm_get("tag.gettopartists", tag="metalcore", limit=20)

# Top tracks for a tag
tag_tracks = lastfm_get("tag.gettoptracks", tag="post-hardcore", limit=20)

# Top albums for a tag
tag_albums = lastfm_get("tag.gettopalbums", tag="progressive metal", limit=20)

# Top tags overall
top_tags = lastfm_get("tag.gettoptags")
```

### Search — "find that thing"

```python
# Search artists
results = lastfm_get("artist.search", artist="Radiohead", limit=5)

# Search albums
albums = lastfm_get("album.search", album="OK Computer", limit=5)

# Search tracks
tracks = lastfm_get("track.search", track="Karma Police", limit=5)
```

## Write Operations (require session auth)

Write operations need `LASTFM_API_SECRET` and `LASTFM_SESSION_KEY`. See `references/auth-flow.md` for the one-time setup walkthrough.

### Signature

All write requests must be signed with an MD5 hash of sorted params + the API secret:

```python
def lastfm_sign(params, api_secret):
    """Last.fm signature: sorted key=value pairs concatenated + secret, MD5 hashed."""
    sorted_items = sorted(params.items())
    sig_string = "".join(f"{k}{v}" for k, v in sorted_items) + api_secret
    return hashlib.md5(sig_string.encode("utf-8")).hexdigest()

def lastfm_post(method, **params):
    api_secret = os.environ["LASTFM_API_SECRET"]
    session_key = os.environ["LASTFM_SESSION_KEY"]
    params["method"] = method
    params["api_key"] = LASTFM_KEY
    params["sk"] = session_key
    params["api_sig"] = lastfm_sign(params, api_secret)
    params["format"] = "json"
    headers = {"User-Agent": "hermes-agent/1.0 (personal assistant; +https://github.com/jcrabapple)"}
    r = requests.post(BASE_URL, data=params, headers=headers, timeout=10)
    r.raise_for_status()
    return r.json()
```

### Scrobble

```python
import time

# Scrobble a track (timestamp defaults to now if omitted)
result = lastfm_post("track.scrobble",
    artist="Sleep Token",
    track="The Summoning",
    album="Take Me Back to Eden",
    timestamp=str(int(time.time()))
)
```

### Now playing

```python
result = lastfm_post("track.updatenowplaying",
    artist="Bilmuri",
    track="EMPTY HOLE",
    album="AMERICAN MOTOR SPORTS"
)
```

### Love a track

```python
result = lastfm_post("track.love",
    artist="Jimmy Eat World",
    track="Sweetness"
)
```

## Music Discovery Pipeline — "find me new stuff I'll like"

The core flow for turning listening history into recommendations:

1. **Get the user's top artists/tracks** from Last.fm:
   ```python
   top_artists = lastfm_get("user.gettopartists", user=LASTFM_USER, period="1month", limit=5)
   top_tracks = lastfm_get("user.gettoptracks", user=LASTFM_USER, period="1month", limit=10)
   loved = lastfm_get("user.getlovedtracks", user=LASTFM_USER)
   ```

2. **For each artist, find similar artists** via Last.fm's collaborative filtering:
   ```python
   for a in top_artists.get("topartists", {}).get("artist", []):
       similar = lastfm_get("artist.getsimilar", artist=a["name"], limit=5)
       time.sleep(0.25)  # rate limit
   ```

3. **For each track, find similar tracks** for more granular recommendations:
   ```python
   for t in top_tracks.get("toptracks", {}).get("track", []):
       sim = lastfm_get("track.getsimilar", artist=t["artist"]["name"], track=t["name"], limit=5)
       time.sleep(0.25)
   ```

4. **Cross-reference** against recent tracks to filter out already-heard material:
   ```python
   recent = lastfm_get("user.getrecenttracks", user=LASTFM_USER, limit=200)
   heard = {(t["artist"]["#text"], t["name"]) for t in recent.get("recenttracks", {}).get("track", [])}
   ```

5. **Check against the user's own collection** (Deezer, vinyl catalog, etc.) to see what's already owned vs genuinely new discovery. Load the `deezer` or `deezer-playlist-creator` skill for this step.

## Known Gotchas

- **API key required for EVERY request.** The key is free — get one at the Last.fm API account page.
- **Send an identifiable User-Agent header.** Last.fm's API docs explicitly ask for one (e.g., `hermes-agent/1.0 (...)`). The default `python-requests/x.y.z` UA is anonymous and more likely to get throttled or flagged.
- **Rate limit: ~3-5 req/sec sustained.** Add 0.25s delays in loops. If you're making several calls per second continuously, your account may be suspended.
- **XML is the default response format.** Always pass `format=json` — without it, responses come back as XML.
- **Artist names can be misspelled.** Pass `autocorrect=1` on artist commands to let Last.fm correct misspellings.
- **Write operations need auth setup.** Scrobble, love, and now-playing require a full auth flow (token → session key). Read-only endpoints don't. See `references/auth-flow.md`.
- **The collaborative filtering graph is NOT social.** `artist.getsimilar` returns algorithmic similarity based on aggregate listening patterns, not human-curated recommendations.
- **Timestamps for scrobbles** are UNIX epoch seconds. If omitted, uses current time.
- **`from` and `to` on recent-tracks** accept UNIX timestamps (not ISO 8601). Convert dates with `int(datetime(...).timestamp())`.
- **Period values**: `overall`, `7day`, `1month`, `3month`, `6month`, `12month`.
- **`user.getnewreleases` does NOT work reliably.** Use MusicBrainz API for release dates. See `new-music-digest` skill.
- **Country names must match Last.fm's list.** Use full English country names (e.g., "United Kingdom", not "UK").
- **`#text` fields in responses.** Some response fields use `#text` as a key (e.g., `artist["#text"]` in track objects). This is an artifact of the XML→JSON conversion.

## When to Reach for This Skill

- User asks "what's [person] listening to lately?"
- User wants music discovery: "find me artists similar to..."
- User wants listening statistics: top artists, tracks, albums by period
- User wants geographic music trends: "what's popular in [country]"
- User wants genre exploration via tags
- User wants to scrobble or love tracks programmatically
- Any question about music metadata, artist info, album tracklists
- Other skills (new-music-digest, deezer-playlist-creator) need Last.fm data

## Automated Playlists

### Weekly Discovery Radio

A cron job (`db16593e2c2c`, Friday 8am ET) runs `~/.hermes/scripts/weekly_discovery_radio.py` which:

1. Pulls your top 8 artists from Last.fm (1month period)
2. Fetches 500 recent scrobbles to build an "already heard" filter
3. Finds 5 similar artists per top artist via `artist.getsimilar`
4. Filters out anything you've already scrobbled
5. Gets top 3 tracks per discovery artist via `artist.gettoptracks`
6. Matches tracks on Deezer and creates a playlist
7. Delivers the playlist URL + summary to Telegram

The script is launched through `weekly_discovery_radio.sh`, which runs it with Python 3.14 under `infisical run`. This is required because Hermes cron's default interpreter may be Python 3.11, while `deezer-python-gql` requires Python >=3.12. The wrapper injects `LASTFM_API_KEY`, `LASTFM_USERNAME`, and `DEEZER_ARL` from Infisical. Do not point the cron job directly at `weekly_discovery_radio.py` unless its interpreter is known to be Python 3.12+ and the required secrets are already present in its environment.

### Monthly Time Capsule Playlist

A cron job (`ebbf6cf8b38b`, 1st of each month at 9am ET) runs `~/.hermes/scripts/time_capsule_playlist.py` which:

1. Fetches all scrobbles from the same month one year ago using `user.getrecenttracks` with `from`/`to` UNIX timestamps
2. Aggregates by (artist, track) play count using `collections.Counter`
3. Takes the top 50 most-played tracks from that month
4. Matches each track on Deezer and creates a "Time Capsule — [Month Year]" playlist
5. Delivers the playlist URL + top tracks summary to Telegram

Can also run ad-hoc with custom date ranges:
```bash
python3.14 time_capsule_playlist.py --date 2025-07     # Specific month
python3.14 time_capsule_playlist.py --months 3          # Last 3 months, 1 year ago
python3.14 time_capsule_playlist.py --top 25            # Fewer tracks
```

**Silent add failure (Nov 2026, patched):** `add_tracks_to_playlist` once failed
silently on a fresh playlist (call returned a normal output object, playlist stayed
at 0 tracks) while the script reported success. The script now verifies the track
count via `get_user_playlists` after adding, retries once when the add landed zero
tracks, and raises on partial adds (a wholesale retry of a partial add duplicates
tracks). If a run still reports an empty/short playlist, repair the EXISTING
playlist by ID (never rerun the script, it always creates a duplicate playlist):
re-resolve track IDs from the summary's top-track list via the Deezer public API,
watch for wrong-artist hits on ambiguous titles (this batch: "Creature In the
Black Night" matched a Dayseeker "Bloodlust" ID, two Beartooth songs matched
live-only cuts, and a Bilmuri feat. Knox collab is credited to Knox on Deezer),
then `add_tracks_to_playlist` and verify the count equals `nb_tracks`.

## References

- `references/endpoints.md` — Full API endpoint reference with all methods and parameters
- `references/auth-flow.md` — Full walkthrough for setting up write operation auth (scrobble, love, now-playing)
