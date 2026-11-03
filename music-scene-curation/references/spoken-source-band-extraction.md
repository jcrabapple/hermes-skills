# Recovering band names from spoken sources (TikTok / podcast / video transcripts)

Worked case: Jason shared a TikTok (Robb Laffoon / Emo Kids Anonymous, "six smaller emo bands") and asked for a Deezer playlist of the bands mentioned. Build: 18/18 tracks matched, playlist live, zero false attributions.

## Why names come out mangled

Auto-captions garble artist names. In one transcript the six recommended bands rendered as:

- "A while after Ohio emo band" → **A While After** (Ohio band, playing Ohio Is For Lovers fest)
- "10 months summer" → **tenmonthsummer** (lowercase artist name; EP "your name is my ocean")
- "Potion seller / P selling, yee emo" → **Potionseller** ("yeehaw emo"; album *Buzzard*)
- "Greenhouse Ophelia" → **Greenhouse Oubliette** (Topiary Creatures' album title, not the band)
- "Enzo features some people from other bands in our world. Tiny voices" → **Enzo** is a DIY band whose members come from **Tiny Voices** (a separate band worth adding)
- "Dan Campbell ... The Wonder Years ... produced" → producer name-drop, NOT a playlist band

## Workflow

1. Pull the transcript (tiktok skill family) and list every candidate name verbatim.
2. Search web + Deezer together for each name. The strongest identifier is the **album/track the speaker described** — match that description to real release titles, then re-search Deezer with the confirmed spelling (reconstructed names fuzzy-match poorly or not at all).
3. Confirm on the public REST API before adding:
   - `GET /search/artist?q=NAME` → artist id + `nb_fan` (fan count disambiguates homonyms, e.g. a 2-fan artist vs a 2,000-fan one)
   - `GET /artist/{id}/albums` → discography (find the described record)
   - `GET /album/{id}/tracks` → exact track IDs for the chosen record
4. Curation judgment on "mentioned": include bands that are part of the recommendation thread (Tiny Voices was named as a band alongside Enzo); skip producer/context name-drops (The Wonder Years) unless the user says all mentioned bands.
5. Bands missing from Deezer are common at DIY-scene level (Enzo was Bandcamp-only). Don't block on them: add every findable band, note the missing one and its Bandcamp status, offer to fetch the link.
6. After creation, verify attributions: `GET /playlist/{id}/tracks` (public API) and eyeball artist names.

## Script matching behavior observed (18/18 matched at 0.5 threshold)

- Feature-credit titles match fine: query "Nameless Darkness" → "Nameless Darkness (feat. Anatole Muster)" (score 0.72).
- Non-Latin titles match correctly: Bengali "tomar hashi, tomar naam (তোমার হাসী, তোমার নাম)" (0.76).
- Stderr lines like "Track media not found" / "Album does not exist" during search are noise; the run still succeeds.
- Exact-title queries hit 1.00; short query vs featurized title lands 0.6-0.8 — all above threshold.

## Playlist naming

Keep the source's own series title when it has one ("Smaller Emo Bands to Check Out (pt3)") and put missing-band notes in the description so the playlist stays self-documenting.
