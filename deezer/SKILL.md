---
name: deezer
description: Interact with the Deezer music service via their public REST API and create/manage playlists via ARL cookie auth. Search tracks/albums/artists, browse charts and new releases, explore discographies, get artist details, find radio stations, build and push playlists to the user's account — all with no Deezer developer app.
version: 1.1.0
author: hermes
license: MIT
metadata:
  hermes:
    tags: [music, deezer, streaming, search, charts, discovery, playlists]
    related_skills: [new-music-digest, songwriting-and-ai-music, last30days, soundiiz]
prerequisites:
  tools: [execute_code]
  secrets: [DEEZER_ARL]
  notes: >
    The public REST API (api.deezer.com) is used for search, discovery, and track
    lookup — no auth needed. For playlist creation and account writes, use
    deezer-python-gql with the user's ARL cookie (see Programmatic Playlist
    Creation section). Deezer's OAuth developer program is closed to new apps,
    so ARL is the only viable programmatic path.
---

# Deezer Music API

Search, browse, and discover music on Deezer using their public REST API. No API key or authentication needed for public endpoints.

## API Base

```
https://api.deezer.com
```

All endpoints return JSON. Rate limit: ~50 requests per 5 seconds (be respectful).

## Endpoints

### Search

| Endpoint | Description | Example |
|----------|-------------|---------|
| `/search?q=QUERY` | Search tracks | `?q=daft+punk&limit=10` |
| `/search/album?q=QUERY` | Search albums | `?q=discovery&limit=10` |
| `/search/artist?q=QUERY` | Search artists | `?q=radiohead&limit=10` |
| `/search/playlist?q=QUERY` | Search playlists | `?q=workout&limit=10` |

**Parameters:** `q` (required), `limit` (default 25, max 100), `index` (pagination offset), `order` (RANKING, TRACK_ASC, TRACK_DESC, ARTIST_ASC, ARTIST_DESC, ALBUM_ASC, ALBUM_DESC, RATING_ASC, RATING_DESC, DURATION_ASC, DURATION_DESC)

### Track

| Endpoint | Description |
|----------|-------------|
| `/track/{id}` | Get track details |
| `/chart/0/tracks` | Top tracks chart (country `0` = worldwide) |

Track fields: `id`, `title`, `title_short`, `title_version`, `duration` (seconds), `rank`, `preview` (30-sec MP3 URL), `link` (Deezer URL), `explicit_lyrics`, `bpm`, `artist` (object), `album` (object), `contributors` (array)

### Album

| Endpoint | Description |
|----------|-------------|
| `/album/{id}` | Get album details |
| `/album/{id}/tracks` | List tracks in album |
| `/chart/0/albums` | Top albums chart |

Album fields: `id`, `title`, `upc`, `link`, `cover` (and `_small/_medium/_big/_xl`), `genre_id`, `genres`, `label`, `nb_tracks`, `duration`, `fans`, `release_date`, `record_type`, `explicit_lyrics`, `artist` (object), `tracks` (data array)

### Artist

| Endpoint | Description |
|----------|-------------|
| `/artist/{id}` | Get artist details |
| `/artist/{id}/top` | Artist's top tracks (limit 50) |
| `/artist/{id}/albums` | Artist's discography |
| `/artist/{id}/related` | Similar artists |
| `/artist/{id}/radio` | Artist radio (similar tracks) |
| `/chart/0/artists` | Top artists chart |

Artist fields: `id`, `name`, `link`, `picture` (and sizes), `nb_album`, `nb_fan`, `radio` (bool), `tracklist`

### Playlist

| Endpoint | Description |
|----------|-------------|
| `/playlist/{id}` | Get playlist details |
| `/playlist/{id}/tracks` | List tracks in playlist |
| `/chart/0/playlists` | Top playlists chart |

### Genre

| Endpoint | Description |
|----------|-------------|
| `/genre` | List all genres |
| `/genre/{id}` | Get genre details |
| `/genre/{id}/artists` | Artists in genre |

Common genre IDs: `0` = All, `132` = Pop, `116` = Rap/Hip Hop, `152` = Rock, `113` = Dance, `129` = Jazz, `98` = Classical, `85` = Alternative, `106` = Electro, `466` = Funk

### Editorial / New Releases

| Endpoint | Description |
|----------|-------------|
| `/editorial` | List editorials |
| `/editorial/0/releases` | New album releases |
| `/editorial/0/charts` | Editor's chart picks |
| `/editorial/0/selection` | Editor's selections |

### Radio

| Endpoint | Description |
|----------|-------------|
| `/radio/genres` | Radio genre list |
| `/radio/lists` | Top radios by genre |
| `/radio/{id}/tracks` | Tracks in a radio station |

## Usage in Execute Code

```python
import requests, json

# Search for tracks
r = requests.get("https://api.deezer.com/search", params={"q": "daft punk", "limit": 5})
results = r.json().get("data", [])
for track in results:
    print(f"{track['title']} — {track['artist']['name']} ({track['album']['title']})")

# Get artist details + top tracks
r = requests.get("https://api.deezer.com/artist/27")
artist = r.json()
r2 = requests.get("https://api.deezer.com/artist/27/top", params={"limit": 10})
top = r2.json().get("data", [])

# Get current charts
r = requests.get("https://api.deezer.com/chart/0/tracks", params={"limit": 10})
chart = r.json().get("data", [])

# Get new releases
r = requests.get("https://api.deezer.com/editorial/0/releases", params={"limit": 10})
releases = r.json().get("data", [])

# Get album details + track listing
r = requests.get("https://api.deezer.com/album/302127")
album = r.json()
r2 = requests.get("https://api.deezer.com/album/302127/tracks")
tracks = r2.json().get("data", [])
```

## Output Formats

### Search Results
```
🎵 **Deezer Search: "daft punk"** (5 tracks)

1. **Harder, Better, Faster, Stronger** — Daft Punk
   _Discovery_ · 3:46 · 🔗 [Listen](https://www.deezer.com/track/3135556)

2. **Around the World** — Daft Punk
   _Homework_ · 7:09 · 🔗 [Listen](https://www.deezer.com/track/...)
```

### Artist Profile
```
🎤 **Daft Punk**
👥 5,137,543 fans · 38 albums
🔗 [deezer.com/artist/27](https://www.deezer.com/artist/27)

**Top Tracks:**
1. Get Lucky (ft. Pharrell Williams) — 6:09
2. One More Time — 5:20
3. Around the World — 7:09

**Similar Artists:** Justice, Kavinsky, Digitalism
```

### Charts
```
📈 **Deezer Worldwide Top 10** (tracks)

1. 🥇 Song Title — Artist · Album
2. 🥈 Song Title — Artist · Album
3. 🥉 Song Title — Artist · Album
4. ...
```

### New Releases
```
🆕 **New Releases on Deezer**

• **Album Title** — Artist (2026-04-11) · 12 tracks
• **Album Title** — Artist (2026-04-11) · 8 tracks
```

## Preview URLs

Track objects include a `preview` field — a direct MP3 URL for a 30-second clip. These are temporary URLs with expiry tokens. For audio playback/cron delivery, use:

```python
# Download preview for TTS attachment
preview_url = track["preview"]
```

## Programmatic Playlist Creation (deezer-python-gql + ARL)

Deezer's OAuth developer program is closed to new app registrations. The workaround: **ARL cookie auth** via `deezer-python-gql`, a Python library by the Music Assistant project that talks to Deezer's internal GraphQL/Pipe API.

### Setup

```bash
uv pip install deezer-python-gql
```

The user must extract their ARL cookie once (~3-month validity):
1. Open **deezer.com** in browser, log in
2. DevTools → Application → Cookies → `deezer.com`
3. Copy the value of the `arl` cookie (192-char hex string)
4. Store as `DEEZER_ARL` secret

### Playlist Operations

```python
import asyncio
from deezer_python_gql import DeezerGQLClient

async def main():
    client = DeezerGQLClient(arl="YOUR_ARL_COOKIE")

    # Create playlist
    playlist = await client.create_playlist(
        title="My Playlist",
        description="Created by Hermes",
        public=False
    )

    # Add tracks (Deezer track IDs as strings)
    await client.add_tracks_to_playlist(
        playlist_id=playlist.id,
        track_ids=["3135556", "3135557"]  # track IDs from public API
    )

    # Search for tracks
    results = await client.search(query="daft punk get lucky", limit=5)
    for edge in results.tracks.edges:
        print(f"{edge.node.title} — id: {edge.node.id}")

    # Update playlist
    await client.update_playlist(
        playlist_id=playlist.id,
        title="New Title",
        description="Updated description"
    )

    # Delete playlist
    await client.delete_playlist(playlist_id=playlist.id)

asyncio.run(main())
```

### End-to-End Playlist Generation Flow

1. **Curate tracks** using the public REST API — search, charts, artist top tracks, genres
2. **Get Deezer track IDs** from the public API responses (`track["id"]`)
3. **Create and populate** the playlist with `deezer-python-gql` using the track IDs

Full research on alternative approaches (SongSeek, Soundiiz, TuneMyMusic, etc.) in: `references/deezer-playlist-options.md`

### Third-Party Web UI Options

For one-off imports without code, these all support JSON/CSV → Deezer:
- **TuneMyMusic** — Deezer's officially recommended transfer tool, free tier
- **Soundiiz** — JSON-URL sync (see `soundiiz` skill), Premium required for syncs
- **FreeYourMusic** — Desktop app, one-time purchase

## Pitfalls

- **Rate limiting** — ~50 req/5 sec. Add small delays for bulk operations.
- **Preview URLs expire** — the `preview` URL has a time-limited token. Don't cache them long-term.
- **Search uses `q` param** — not `query`. User search endpoint uses `query` instead.
- **Pagination** — default limit is 25, max is 100. Use `index` param for offset.
- **Playlist IDs** — public playlists only. Private playlists require OAuth.
- **Country-specific content** — some tracks/albums may be geo-restricted. The API shows what's available worldwide.
- **`/radio/top` endpoint** — returns errors intermittently. Use `/radio/genres` + `/radio/lists` instead.
- **Deezer OAuth is closed** — no new developer app registrations. Use ARL cookie + `deezer-python-gql` for writes.
- **ARL expires ~3 months** — the cookie needs manual refresh. If playlist creation fails with auth errors, re-extract from browser.

## Tested With

All 28+ endpoints validated on 2026-04-12. No API key required.
