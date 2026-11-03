# Worked example — Like Roses / 5th-wave emo revival (2026-08-31)

Ask: "new emo revival bands similar to Like Roses" → playlist **"Emo Revival: Like Like Roses"** (48 tracks, 24 artists)
https://www.deezer.com/playlist/15701767481 · 48/48 matched, 0 missed

## Why Last.fm-first

Deezer `/artist/{id}/related` for Like Roses (~980 fans) leaned pop-punk (The Story So Far, Neck Deep, Knuckle Puck). `artist.getsimilar&artist=Like Roses&limit=30&autocorrect=1` returned the actual scene.

## Match-score ranking (abbreviated)

| score | artist | | score | artist |
|---|---|---|---|---|
| 1.00 | Hot Mulligan | | 0.61 | Youth Fountain |
| 0.92 | Ben Quad | | 0.61 | Jail Socks |
| 0.89 | Good Hangs | | 0.60 | Have Mercy |
| 0.82 | Arm's Length | | 0.58 | Heart Attack Man |
| 0.81 | Movements | | 0.57 | Moose Blood |
| 0.80 | savings | | 0.56 | Good Terms |
| 0.79 | Knuckle Puck | | 0.51 | tiny voices |
| 0.79 | saturdays at your place | | 0.49 | Sincere Engineer |
| 0.75 | Free Throw | | 0.46 | Cliffdiver |
| 0.73 | Microwave | | 0.45 | Kerosene Heights |
| 0.73 | Real Friends | | 0.44 | rationale. |
| 0.70 | Can't Swim | | 0.42 | Leisure Hour |
| 0.70 | Grayscale | | 0.42 | Bilmuri |
| 0.64 | Riley! | | 0.41 | Harrison Gordon |
| 0.41 | Pool Kids |

Web cross-reference ("best new emo revival bands 2024 2025") added canonical names the scrobble graph ranked low: **Sweet Pill, Origami Angel, Carly Cosgrove**.

## Gotchas hit on this build

- **Homonym**: "Microwave" first `/search/artist` hit = id 359930162, 6 fans, single track "Say" (wrong act). Real emo Microwave = id 3107351, 2516 fans ("But Not Often,", "Whimper", "Lighterless").
- **Empty top endpoint**: Tiny Voices (29 fans) → `/artist/204018227/top` returned 0 tracks; recovered via `/search?q="Tiny Voices"` → "College Ave", "Minnesota? Wild.".
- **Stale ID cache**: resolved-ID pickle saved before fixing the Microwave ID; a later cell re-loaded the stale pickle and shipped "Microwave — Say". Re-verify the final tracklist JSON.
- **Feature-credit titles fine when primary artist matches**: Free Throw "Hey Ken... (Re-recorded) ft. Tades Sanville", Riley! "Another Round... (feat. Tades Sanville // Hot Mulligan)".
- **Primary-artist filter**: only accept `/artist/{id}/top` tracks whose `artist.name` equals the target's Deezer name (case-insensitive).

## Reusable recipe

```
1. Last.fm artist.getsimilar&artist=<seed>&limit=30&autocorrect=1 → sort by match
2. Web search for canonical scene names missing from the graph
3. Deezer /search/artist per name → verify nb_fan + top tracks
4. /artist/{id}/top?limit=20 → 2 primary tracks each (primary-artist filter)
5. Tiny-artist empty top → /search track fallback
6. deezer_create_playlist.py --input playlist.json (via infisical-env)
7. Verify via GET /playlist/{id}/tracks (public API) — eyeball artist attributions
```
