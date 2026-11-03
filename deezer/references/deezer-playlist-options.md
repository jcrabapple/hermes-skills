# Deezer Playlist Creation: Options Landscape

Researched 2026-07-10. Deezer's OAuth developer program is closed to new app registrations, so programmatic playlist creation requires workarounds.

## The Winner: deezer-python-gql + ARL Cookie

**deezer-python-gql** (PyPI, v0.17.0) — Python async library by the Music Assistant project.
- GitHub: https://github.com/music-assistant/deezer-python-gql
- Auth: ARL cookie (192-char hex string from browser session)
- API: Deezer's internal GraphQL/Pipe API (not the public REST API)
- License: Apache 2.0, active development (3 contributors, last push Mar 2026)

**Playlist operations supported:**
- `create_playlist(title, description, public)` → creates on user's account
- `add_tracks_to_playlist(playlist_id, track_ids)` → batch add by Deezer track ID
- `update_playlist(playlist_id, title, description, public)`
- `delete_playlist(playlist_id)`
- `remove_tracks_from_playlist(playlist_id, track_ids)`
- `search(query, limit)` → finds tracks with Deezer IDs
- `get_me()`, `get_track()`, `get_album()`, `get_artist()`, `get_playlist()`

**ARL extraction:**
1. Log in to deezer.com in browser
2. DevTools → Application → Cookies → deezer.com
3. Copy the `arl` cookie value
4. Valid ~3 months before needing refresh

**Install:** `uv pip install deezer-python-gql`

## SongSeek

https://github.com/lunagus/SongSeek — Next.js + Express web app, 3 stars, 1 contributor.
- **What it is:** Playlist LINK converter. Paste a Spotify/YT/Deezer playlist URL, it mirrors to another platform.
- **Deezer write path:** Uses `@krishna2206/deezer-api` (npm, v1.0.0) with ARL cookie auth internally via `deezer-playlist-mapper.js`
- **Not useful for:** Generating playlists from scratch. No API endpoint for arbitrary tracklists.
- **OAuth path:** Also has `spotify-to-deezer-playlist-mapper.js` using Deezer OAuth tokens, but OAuth is blocked.
- **Hosted:** https://songseek.vercel.app

## @krishna2206/deezer-api (npm)

The npm package SongSeek uses internally. Deps: crypto-js, egoroof-blowfish.
- Methods: `new DeezerAPI({language, country})`, `deezer.initialize(arlToken)`, `deezer.createPlaylist(name, description)`, `deezer.addToPlaylist(trackId, playlistId)`, `deezer.search(query)`
- Would also work standalone for playlist creation, but deezer-python-gql is preferred (Python, active maintenance, richer API).

## Other Transfer Tools (Web UI, not programmatic)

- **TuneMyMusic** — Deezer's officially recommended. Free tier. Supports JSON/CSV/M3U import → Deezer. https://www.tunemymusic.com
- **FreeYourMusic** — Desktop app, one-time purchase. Cross-platform transfers.
- **PlaylistGo** — Web-based, supports JSON import. https://www.playlistgo.io
- **TunePat** — Paid desktop app, batch transfer.

## Self-Hosted Options

- **SonoSync** (https://github.com/promaaa/sonoSync) — Next.js 16, privacy-first. Deezer via ARL cookie. Caveat: playlist creation can fail on CSRF rejection.
- **crateport** (PyPI v1.0.3) — DJ-focused Python CLI. Uses public API for track search, exports to Soundiiz-compatible CSV with ISRC enrichment. No direct Deezer push (reserved for future).

## The Two-Pass Architecture (deezer-python-gql approach)

1. **Public API pass** — Use `api.deezer.com` endpoints (no auth) for search, discovery, track curation, getting Deezer track IDs
2. **GQL write pass** — Use `deezer-python-gql` + ARL for account writes: create playlist, add tracks, etc.

This avoids rate-limiting the authenticated GQL client on discovery work.
