# Concert-Bill Playlists

Recipe for "a few songs from each band I'm going to see". Same pipeline as any scene playlist (resolve artists -> pull tracks -> JSON -> `deezer_create_playlist.py`), but the two failure modes are specific: same-named artists, and openers with no streaming presence.

## 1. Resolve the show before searching for artists

Web-search `<headliner> <venue or promoter> <month> <year>`, then read the promoter or ticket-marketplace page (promoter site, Songkick, Bandsintown, AXS). Those list the full support bill; the venue's own calendar often shows only the headliner.

This yields the venue/city/date, which acts are local vs touring, the playlist title, and the description text.

## 2. Disambiguate each name against the bill's scene

- `/artist/{id}` for `nb_fan`; `/artist/{id}/albums` for catalog titles and the `release_date` span. A touring act has a plausible, recent release cadence.
- Tour routing is decisive for common names: "first ever US headline tour" on the ticket page means the overseas act of that name, not the domestic band.
- Genre and language are the tell. One-word names collide across unrelated countries and scenes, and none of those namesakes are on the local bill.

Do this before building any JSON. `/artist/{id}/top` and track search will happily return the wrong namesake with a perfect match score, and the Jev refusal gate only catches a mismatch between the query and the result, not a bad query.

## 3. Prove whether an opener exists on Deezer

Local support acts are often Bandcamp- or Spotify-only. Two probes:

```bash
# exact track title, scoped to the artist
curl -s "https://api.deezer.com/search/track?q=artist:%22Rodeo%22%20%22a%20promise%20to%20me%22"
# album name, in case the artist entry is titled differently
curl -s "https://api.deezer.com/search/track?q=%22Weird%20Animals%20on%20Leashes%22"
```

Empty results from both = not on Deezer. Web-search the band plus Bandcamp/Spotify to get real song titles for the reply, then say plainly that they aren't streamable on Deezer and where to find them. Do not fill the slot with a same-named act, and do not omit the act from the summary.

## 4. Track selection per role on the bill

- Touring headliner: `/artist/{id}/top?limit=N`, take 3-5 ranked tracks.
- Cover-heavy local: enumerate `/artist/{id}/albums`, fetch `GET /album/{id}` for each non-cover album, and take titles from those tracklists — top tracks and search lead with the covers.
- Live on the bill with no catalog: skip to step 3.
- 3-5 tracks per act, in lineup order, so it reads like the night.

## 5. Build, create, verify

```json
{
  "title": "<Headliner> at <Venue> - <Mon Day>",
  "description": "<Headliner> with A, B, and C at <Venue>, <City>. C's music isn't on Deezer - see their Bandcamp.",
  "tracks": [{"title": "...", "artist": "..."}]
}
```

Put the unstreamable-act caveat in the description so it travels with the playlist. Run the script once (each run makes a new playlist), then verify from the API rather than trusting the run's own summary:

```bash
curl -s "https://api.deezer.com/playlist/{id}" | python3 -c "
import json,sys
d=json.load(sys.stdin)
print(d['title'], d['nb_tracks'])
for t in d['tracks']['data']: print(' -', t['title'], '-', t['artist']['name'])
"
```

Check the count against the requested total and confirm every `artist.name` is an act on the bill. Report per-act counts in the reply, calling out any act with nothing streamable.
