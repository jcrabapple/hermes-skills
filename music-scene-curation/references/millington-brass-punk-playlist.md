# Millington → "Pop Punk With Horns" (brass/ska-punk scene)

Worked example, Aug 31 2026. Seed: Millington (Albany NY pop-punk-with-horns).
Ask: "Deezer playlist of bands similar to Millington — basically pop punk with horns!"

## Result
- Playlist "Pop Punk With Horns": https://www.deezer.com/playlist/15703208921
- 50 tracks, 25 artists × 2, all matched at score 1.00, verified via public API.

## Discovery (Last.fm getsimilar, limit=30, autocorrect=1)
Real-scene match scores (parse `similarartists.artist[].match` as float):
- 1.00 Call Me Malcolm
- 0.78 Kill Lincoln · 0.71 Keep Flying · 0.68 Half Past Two · 0.57 We Are the Union
- 0.54 Bite Me Bambi · 0.46 HummusVacuum · 0.45 Mustard Plug
- 0.43 The Planet Smashers, Less Than Jake · 0.41 Catbite · 0.35 BAD OPERATION
- 0.33 Cliffdiver, Goldfinger, Big D And The Kids Table, The Holophonics
- 0.32 Flying Raccoon Suit · 0.29 jer (JER / Skatune Network)

## Instrumentation filter (the key step)
Hornless pop-punk also scored 0.30–0.42 and was ALL dropped: Youth Fountain,
Winona Fighter, Goalkeeper, State Champs, 408, Games We Play, Good Terms, Rufio,
New Found Glory, Sincere Engineer, Driveways, Good Hangs. The brief was "pop punk
with HORNS" — match score alone does not encode instrumentation; filter by the
scene's defining element.

## Deezer identity resolution (REST API)
`GET /search/artist?q=` → verify via `nb_fan` + `/artist/{id}/top` track titles.
Gotchas hit:
- **Joystick! (12535830)** = the New Orleans ska band ("Parallelograms", "Turd in a Punchbowl").
  Joystick (354891, 474 fans) returned an EMPTY top list → homonym. The "!" matters.
- **The Holophonics (5661533)** = ska cover band ("Buddy Holly", "Feel It Still").
  Holophonics (54437) returned EMPTY top list → homonym.
- **Bad Operation** → BAD OPERATION (108077612); search also surfaces brass-band noise.
- **JER** → "Skatune Network" (71484662) is Jeremy Hunter's Deezer entity; JER's
  music sits under that name, not "JER".
- **Goldfinger** → 2128 (51K fans), not the 5-fan homonyms.
- **The Aquabats** → "The Aquabats!" (11120).
- **Big D** → "Big D and The Kids Table" (7716); Deezer capitalizes "The" — match case-insensitively.

Resolved ID table (25 artists, useful for future ska-punk builds):
Keep Flying 10487237 · Kill Lincoln 655618 · We Are The Union 466727 ·
Call Me Malcolm 7249194 · Half Past Two 391375 · Bite Me Bambi 62674522 ·
BAD OPERATION 108077612 · Catbite 64126892 · The Holophonics 5661533 ·
Flying Raccoon Suit 5758871 · Joystick! 12535830 · Skatune Network 71484662 ·
Streetlight Manifesto 5295 · Less Than Jake 2120 · Reel Big Fish 2115 ·
The Mighty Mighty Bosstones 2577 · Big D and The Kids Table 7716 ·
Mustard Plug 76775 · The Planet Smashers 105407 · Goldfinger 2128 ·
Mad Caddies 955 · The Aquabats! 11120 · Save Ferris 3510 ·
Suburban Legends 484366 · Cliffdiver 51720052

## Track selection
`GET /artist/{id}/top?limit=20`, keep top-2 tracks whose `artist.name` equals the
resolved Deezer name (case-insensitive). Auto-skips features: caught "Carry On —
Always Grounded" on Keep Flying and "Walking On Sunshine — Ice Nine Kills" on
Reel Big Fish.

## Creation + verification
- Run in ONE shell: `eval "$(infisical-login)" && eval "$(infisical-env)" &&
  python3.14 scripts/deezer_create_playlist.py --input /tmp/spec.json`
- A bare `infisical secrets` in a fresh shell triggers an interactive login TUI
  that dies headless (`error: ^D / Unable to parse domain url`) — always
  login+env eval first in the same command as the script.
- Script prints NON-FATAL GraphQL warnings to stderr ("Album does not exist",
  "Track media not found", "User profile access is not allowed") — matches still
  complete; only per-track ❌ lines matter.
- Verify: `GET /playlist/{id}` (title, nb_tracks) + `/playlist/{id}/tracks`
  (count == expected, artist attribution audit: 25 artists × 2).
