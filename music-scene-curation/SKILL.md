---
name: music-scene-curation
description: >-
  Use when curating niche-scene playlists ('bands like X').
related_skills:
  - deezer
  - lastfm
  - deezer-playlist-creator
  - new-music-digest
metadata:
  hermes:
    tags: [music, playlist, curation, scene, discovery, lastfm, deezer]
prerequisites:
  secrets:
    - name: LASTFM_API_KEY
      stored_in: Infisical (project af3b8a09, env dev)
    - name: DEEZER_ARL
      stored_in: Infisical (project af3b8a09, env dev)
---

# Music Scene Curation

Curate playlists of bands in a niche scene ("new emo revival bands like Like Roses", "swancore like Emarosa & DGD") when the seed artist is small or the genre is community-driven. **Community-data-first**: Last.fm similarity ranks the real scene; Deezer's own related-artist lists drift to adjacent mainstream acts for small artists.

## When to use

- "Playlist of bands like <artist>" where the artist is small/niche (roughly < 5K Deezer fans) or the genre is a revival/scene (emo revival, swancore, 5th-wave, etc.)
- "New <genre> bands" asks where Deezer's related/genre data is thin
- The user already has one genre-scene playlist and wants a sibling (dedupe artists against prior playlists)
- A spoken/video source (TikTok, podcast, YouTube) lists scene bands to check out — "make a Deezer playlist of the bands mentioned in this TikTok" (see `references/spoken-source-band-extraction.md` for ASR name recovery)
- A concert bill — "a few songs from each band I'm seeing" (see `references/lineup-playlists.md`). Name resolution runs show-first rather than name-first, and some openers have no streaming presence at all.

## Why not Deezer-first

Real case: Like Roses (~980 Deezer fans). Deezer `/artist/{id}/related` returned pop-punk (The Story So Far, Neck Deep, Knuckle Puck) — adjacent mainstream, not the scene. Last.fm `artist.getsimilar` (scrobble-based collaborative filtering) returned the actual 5th-wave emo revival: Hot Mulligan (match 1.0), Ben Quad (0.92), Good Hangs (0.89), Arm's Length (0.82), saturdays at your place (0.79)...

## Methodology

1. **Last.fm getsimilar** — `artist.getsimilar&artist=<seed>&limit=30&autocorrect=1`. Sort by `match` score (1.0 = strongest); the top ~15 are the real scene. API details and helpers: `lastfm` skill.
2. **Web cross-reference** — one search like `best new <genre> bands 2024 2025 <seed>` to add canonical scene names the scrobble graph ranks low (in the Like Roses case that added Sweet Pill, Origami Angel, Carly Cosgrove).
3. **Resolve to Deezer** — `GET /search/artist?q=<name>` per artist. VERIFY identity first: homonym trap below. API details: `deezer` skill.
4. **Pull tracks** — `GET /artist/{id}/top?limit=20`; keep 2 primary tracks per artist, filtering to tracks whose `artist.name` equals the target's actual Deezer name (case-insensitive) — this auto-skips features/collabs. Tiny artists may return an empty top → track-search fallback below.
5. **Create** — feed the JSON tracklist to the `deezer-playlist-creator` skill's script (`scripts/deezer_create_playlist.py`, ARL auth via Infisical).
6. **Verify** — `GET /playlist/{id}/tracks` via public API and check every entry's `artist.name` AND which recording it is (album title, `Live`/`Remastered`/`Cover` suffix). Artist-name alone is not enough: a live or re-recorded version is credited to the correct artist, so it passes that check and only the album title reveals the substitution. See the wrong-recording pitfall below.

## Pitfalls

- **Wrong recording, right title (cover and live albums)** — resolving an iconic track to a *studio* copy by album-title search pulls tribute/cover albums and live records that share the exact album title, and the track comes back credited to the cover act (a tribute-orchestra "Piece of Mind" outranked nothing and matched to a different artist). Resolve through the verified artist's own discography instead: `GET /artist/{id}/albums?limit=100` → filter the album title → `GET /album/{id}` → confirm `album.artist.name` is the target artist → take the track ID from `album.tracks`. Never take a track ID from a title search, a title-search album hit, or a bare `search/album` result for an iconic song.
- **Homonym artists in `/search/artist`** — the top hit is often a tiny unrelated same-name act. `nb_fan` is the smell test (6 vs 2516 = wrong entity). Confirm identity via `/artist/{id}/top` and its track titles. Real case: "Microwave" → first hit was a 6-fan act with one song ("Say"); the real emo Microwave (id 3107351, 2516 fans) has "But Not Often,", "Whimper", "Lighterless".
- **On a show bill, resolve the SHOW before the names** — the right entity is fixed by region, scene, and tour routing, not by name. Search `<headliner> <venue or promoter> <month> <year>`, then read the promoter/Songkick/Bandsintown page, which lists the full support bill that a venue calendar usually truncates. One-word band names collide across countries and languages: a bill's "Rodeo" was a DC emo trio, while Deezer's "Rodeo" entries were a Basque metal band and a Finnish rock band. Tour routing settles the headliner too — a page advertising a first-ever US tour means it is the overseas act of that name, not the same-named domestic one.
- **A wrong-but-plausible namesake matches its own query at 1.00** — homonym damage from a bad search term is invisible to the scorer AND to the Jev gate: both compare the query against the result, and the query itself is what's wrong. There is no downstream safety net for this, so identity must be confirmed up front from `/artist/{id}/albums` (catalog titles, `release_date` span) rather than from the matched track name.
- **Openers with no Deezer presence at all** — local support acts are frequently Bandcamp- or Spotify-only. Prove absence with two probes (an exact track title, then the album name: `GET /search/track?q=artist:%22<name>%22%20%22<track>%22` and `?q=%22<album>%22`), web-search the band for real song titles, then report plainly that the act isn't on Deezer and where to hear them. Never substitute a same-named foreign act to make the track count look complete, and never drop the act from the summary — state per-act counts so the gap is visible.
- **Cover-heavy locals bury their originals** — for a small pop-punk/emo act whose releases are mostly covers (album and single titles carrying "(Pop Punk Cover)"), `/artist/{id}/top` and track search surface the covers first. Enumerate `/artist/{id}/albums`, then `GET /album/{id}` for each non-cover album, and take titles from those tracklists so the playlist previews what the band actually plays.
- **Stale resolved-ID cache** — after fixing an ID mid-pipeline, re-verify the FINAL tracklist JSON, not just the in-memory dict: a re-loaded pickle/JSON can resurrect the stale ID (this exact bug shipped one wrong track).
- **Empty `/artist/{id}/top` for tiny artists** — a few-dozen-fan act can return 0 tracks from the top endpoint despite having releases. Recover via `GET /search?q="<artist name>"` and keep tracks whose `artist.name` matches ("Tiny Voices" → "College Ave", "Minnesota? Wild.").
- **`/artist/{id}/top` can return OTHER artists' tracks entirely** — a worse failure than empty. For Norwegian Agnes (id 70667) the top endpoint returned Björn Skifs and Per Gessle recordings with `artist.name` set to someone else. Never trust `/top` as an identity or discography source: enumerate `GET /artist/{id}/albums` → `GET /album/{id}/tracks` instead, and keep only rows whose `artist.name` matches the intended act.
- **A genre request does not narrow the artist pool** — "sad girl pop" surfaced ~40 Norwegian acts of wildly different genres via Last.fm similarity. The similarity graph ranks scene adjacency, not genre fit. Filter by the brief's own criteria (pop, not folk/experimental) rather than keeping everything the graph returns.
- **Nationality must be verified per artist, not assumed from the brief** — for a "Norwegian X" request, confirm each act is actually Norwegian before including it. Three traps hit in one build: Sissal (Last.fm tags read `faroe islands, denmark, eurovision` — Faroese, Denmark's Eurovision entry), Agnes (Deezer's top artist of that name is Swedish Idol winner Agnes Carlsson, not a Norwegian), and Ber (Berit Dybing, American from Minnesota with Norwegian heritage). Ber additionally looked like a perfect genre fit via a music-press profile calling her a "sad-girl-pop princess" — good music, wrong country. Use Last.fm `artist.getinfo` tags for a nationality signal, then confirm the borderline cases against Wikipedia/Discogs bios.
- **Match score is not Deezer popularity** — low-fan Deezer acts are often exactly the scene you want. Filter by verified identity, never by fan count.
- **Feature-credited titles are fine** when the primary artist matches — "ft." / "feat." in the title is not a mismatch if `artist.name` is right (e.g. Free Throw "Hey Ken... ft. Tades Sanville").
- **Primary-artist filter** — when pulling `/artist/{id}/top`, only accept tracks whose artist name matches the target; the endpoint includes features/collabs otherwise.
- **Scene filter by instrumentation** — scrobble similarity ranks adjacent genre acts WITHOUT the scene's defining element. For "pop punk with horns" (Millington), the top-30 included hornless pop-punk (State Champs, New Found Glory, Youth Fountain, Winona Fighter, Goalkeeper, Sincere Engineer, Driveways...) at 0.30–0.42 match. All dropped — the brief was horns, not match score. Same principle applies to any instrumentation-driven scene (synths, brass, gang vocals).
- **Empty `/artist/{id}/top` as a homonym signal** — in the Millington build, both wrong-ID candidates (Joystick 354891, Holophonics 54437) returned an EMPTY top list while the correct acts returned full lists. Treat empty top on an act known to have releases as "wrong entity", not "no tracks".
- **Creation-script GraphQL warnings are non-fatal** — `deezer_create_playlist.py` prints "Album does not exist", "Track media not found", "User profile access is not allowed" to stderr for individual GraphQL edges; the run still matches everything (50/50 at score 1.00). Only the per-track ❌ lines matter.
- **Run Infisical + script in one shell** — `eval "$(infisical-login)" && eval "$(infisical-env)" && python3.14 scripts/deezer_create_playlist.py --input <spec.json>`. A bare `infisical secrets` in a fresh shell triggers an interactive login TUI that dies headless (`error: ^D / Unable to parse domain url`).

## References

- `references/like-roses-emo-revival.md` — worked example: full match-score table, final playlist, every gotcha hit on the build.
- `references/5th-wave-emo-bands.md` — verified fact sheet for the 5th-wave emo scene (nine bands: origins, lineups, key releases, YouTube links); feeds playlist builds, blog posts, and digests.
- `references/millington-brass-punk-playlist.md` — worked example: brass/ska-punk ("pop punk with horns") build from Millington; full Last.fm match table, instrumentation filter, resolved Deezer IDs, creation/verification numbers.
- `references/spoken-source-band-extraction.md` — worked example: recovering ASR-mangled band names from a TikTok transcript (Emo Kids Anonymous six-band list) and confirming each on Deezer before building the playlist.
- `references/lineup-playlists.md` — concert-bill recipe: show resolution, scene-based name disambiguation, proving an opener is unstreamable, cover-vs-original track selection, and post-creation verification.
