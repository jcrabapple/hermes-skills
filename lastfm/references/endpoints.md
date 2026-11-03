# Last.fm API Endpoint Reference

All requests: `GET https://ws.audioscrobbler.com/2.0/?method=METHOD&api_key=KEY&format=json`
Write requests: `POST https://ws.audioscrobbler.com/2.0/` with `api_sig` and `sk` params.

## User Methods

| Method | Description | Required Params | Optional Params |
|--------|-------------|-----------------|-----------------|
| `user.getinfo` | Get user profile info | user, api_key | - |
| `user.getrecenttracks` | Get recent scrobbles | user, api_key | limit, page, from, to, extended (0/1) |
| `user.gettopartists` | Get top artists | user, api_key | period, limit, page |
| `user.gettopalbums` | Get top albums | user, api_key | period, limit, page |
| `user.gettoptracks` | Get top tracks | user, api_key | period, limit, page |
| `user.gettoptags` | Get top tags for user | user, api_key | limit |
| `user.getlovedtracks` | Get loved tracks | user, api_key | limit, page |
| `user.getfriends` | Get user's friends | user, api_key | limit, page, recenttracks (0/1) |
| `user.getweeklychartlist` | Get weekly chart date ranges | user, api_key | - |
| `user.getweeklyartistchart` | Get weekly artist chart | user, api_key, from, to | - |
| `user.getweeklyalbumchart` | Get weekly album chart | user, api_key, from, to | - |
| `user.getweeklytrackchart` | Get weekly track chart | user, api_key, from, to | - |
| `user.getnewreleases` | Get new releases for user | user, api_key | **NOTE:** Does not work reliably. Use MusicBrainz API instead (see `new-music-digest` skill). |

## Artist Methods

| Method | Description | Required Params | Optional Params |
|--------|-------------|-----------------|-----------------|
| `artist.getinfo` | Get artist info (bio, stats) | artist, api_key | mbid, lang, autocorrect (0/1) |
| `artist.getsimilar` | Get similar artists | artist, api_key | limit, autocorrect (0/1), mbid |
| `artist.gettopalbums` | Get top albums by artist | artist, api_key | limit, page, autocorrect (0/1), mbid |
| `artist.gettoptracks` | Get top tracks by artist | artist, api_key | limit, page, autocorrect (0/1), mbid |
| `artist.gettoptags` | Get top tags for artist | artist, api_key | autocorrect (0/1), mbid |
| `artist.search` | Search artists | artist, api_key | limit, page |
| `artist.getcorrection` | Get corrected spelling | artist, api_key | - |
| `artist.getimages` | Get artist images | artist, api_key | limit, page, autocorrect (0/1) |

## Album Methods

| Method | Description | Required Params | Optional Params |
|--------|-------------|-----------------|-----------------|
| `album.getinfo` | Get album info (tracklist, metadata) | artist, album, api_key | mbid, autocorrect (0/1), lang, username |
| `album.gettoptags` | Get top tags for album | artist, album, api_key | mbid, autocorrect (0/1) |
| `album.search` | Search albums | album, api_key | artist, limit, page |

## Track Methods

| Method | Description | Required Params | Optional Params |
|--------|-------------|-----------------|-----------------|
| `track.getinfo` | Get track info | artist, track, api_key | mbid, autocorrect (0/1), username |
| `track.getsimilar` | Get similar tracks | artist, track, api_key | limit, autocorrect (0/1), mbid |
| `track.gettoptags` | Get top tags for track | artist, track, api_key | mbid, autocorrect (0/1) |
| `track.search` | Search tracks | track, api_key | artist, limit, page |
| `track.scrobble` | Scrobble a track | artist, track, api_key, api_sig, sk | album, albumArtist, context, trackNumber, timestamp, mbid |
| `track.love` | Love a track | artist, track, api_key, api_sig, sk | - |
| `track.unlove` | Remove love from track | artist, track, api_key, api_sig, sk | - |
| `track.updatenowplaying` | Set now-playing | artist, track, api_key, api_sig, sk | album, albumArtist, trackNumber, context, duration |
| `track.getcorrection` | Get corrected track name | artist, track, api_key | - |

## Chart Methods

| Method | Description | Required Params | Optional Params |
|--------|-------------|-----------------|-----------------|
| `chart.gettopartists` | Get site-wide top artists | api_key | limit, page |
| `chart.gettoptracks` | Get site-wide top tracks | api_key | limit, page |
| `chart.gethypedtracks` | Get hyped/up-and-coming tracks | api_key | limit, page |
| `chart.getlovedtracks` | Get site-wide loved tracks | api_key | limit, page |
| `chart.gettoptags` | Get top tags on the site | api_key | limit, page |

## Geo Methods

| Method | Description | Required Params | Optional Params |
|--------|-------------|-----------------|-----------------|
| `geo.gettopartists` | Get top artists in a country | country, api_key | limit, page |
| `geo.gettoptracks` | Get top tracks in a country | country, api_key | limit, page, location |

## Tag Methods

| Method | Description | Required Params | Optional Params |
|--------|-------------|-----------------|-----------------|
| `tag.gettopartists` | Get top artists for a tag | tag, api_key | limit, page |
| `tag.gettopalbums` | Get top albums for a tag | tag, api_key | limit, page |
| `tag.gettoptracks` | Get top tracks for a tag | tag, api_key | limit, page |
| `tag.gettoptags` | Get top tags on the site | api_key | - |
| `tag.getinfo` | Get info about a tag | tag, api_key | lang |

## Auth Methods (Write Operations)

| Method | Description | Required Params | Notes |
|--------|-------------|-----------------|-------|
| `auth.gettoken` | Get an auth token | api_key | Token is valid for 60 minutes |
| `auth.getsession` | Exchange token for session key | token, api_key, api_sig | Session key is non-expiring, store it |
| `auth.getmobilesession` | Auth via username+password | username, password, api_key, api_sig | Alternative to token flow |

## Period Values

| Value | Meaning |
|-------|---------|
| `overall` | All-time |
| `7day` | Last 7 days |
| `1month` | Last 30 days |
| `3month` | Last 90 days |
| `6month` | Last 180 days |
| `12month` | Last 365 days |

## Common Error Codes

| Code | Meaning |
|------|---------|
| 2 | Invalid service — service doesn't exist |
| 3 | Invalid method — method doesn't exist |
| 4 | Authentication failed — bad API key or signature |
| 5 | Invalid format — service doesn't support that format |
| 6 | Invalid parameters — missing required param |
| 7 | Invalid resource specified |
| 8 | Operation failed — something went wrong server-side |
| 9 | Invalid session key (for authenticated methods) |
| 10 | Invalid API key |
| 11 | Service offline |
| 12 | User not found |
| 13 | Rate limit exceeded |
| 14 | Token unauthorized — token not authorized by user |
| 15 | Token expired |
| 16 | Token has not been authorized |
| 26 | Suspended API key |
| 27 | Deprecated — method no longer exists |
| 29 | Rate limit exceeded (global) |

## Rate Limits

- ~3-5 requests/second per API key sustained
- No daily quota documented
- "Be reasonable" — if you make several calls per second continuously, your account may be suspended
- Add 0.25s delays in batch loops

## Response Quirks

- **`#text` fields** — XML→JSON conversion creates `#text` keys for element text content (e.g., `artist["#text"]` in track objects). Access with `["#text"]` not `.get("text")`.
- **`image` arrays** — Images come as a list of `{"#text": url, "size": "small"}` objects. Filter by size: `[img for img in images if img.get("size") == "large"]`.
- **Empty results** — Some endpoints return empty arrays instead of null for no results.
- **Pagination** — Use `page` and `limit` params. Response includes `totalPages` and `total` attributes.
