---
name: spotify-playlist-building
description: Use when a Spotify playlist is requested.
related_skills:
  - deezer-playlist-creator
  - music-scene-curation
  - youtube-playlist-builder
  - blocked-page-recovery
metadata:
  hermes:
    tags: [spotify, playlist, music, curation]
---

# Spotify Playlist Building

## When to use

- "Make a Spotify playlist of <songs/artists/mood>" — including for someone else (a family member who uses Spotify when the user does not).
- Any request whose deliverable is Spotify track links.
- A bare playlist request from Jason (no platform named) is a Deezer request: he streams on Deezer, not Spotify. Load this skill only when Spotify is explicitly named (his account or someone else's).

Different pipelines: Deezer playlist creation runs through ARL auth and the GQL pipe API (`deezer-playlist-creator`); YouTube through `youtube-playlist-builder`. This skill is the Spotify path, where no account API access exists.

## Decide the deliverable before building anything

There are no stored Spotify credentials, and the Spotify Web API needs OAuth even to search. Creating a playlist inside an account requires that account's interactive login.

**Default deliverable: an ordered, numbered list of canonical Spotify track links** the account holder pastes into a new playlist in one go. Spotify's client accepts a multi-link paste and inserts tracks in paste order, so building the list in final order is the whole job. (Paste behavior is Spotify UI capability, not exercised in this session — confirm the first time.)

**Login is bot-walled.** `accounts.spotify.com` uses invisible reCAPTCHA Enterprise and rejects automated browser sessions at the *email* step with "Oops! Something went wrong", before a password field ever renders. Synthetic event clicks, Enter-key submits, and real coordinate clicks via `click_at_xy` all fail identically because the wall scores the session fingerprint, not the input. Budget ONE attempt; if it errors, switch to the paste-ready list and say so plainly rather than retrying variations.

Credentials never enter chat: if the user pastes a password, do not type it anywhere — point them at `browser_vault_save_login` on the login page and suggest rotating the exposed password.

## Procedure

1. **Build the tracklist.** From the user's list, your own knowledge, or research. For niche-scene or "bands like X" asks, get the list from `music-scene-curation` first, then return here to resolve Spotify links.
2. **Harvest canonical links via anonymous search.** `open.spotify.com/search/<query>/tracks` renders without login and exposes track rows in the DOM. Navigate with `new_tab(...)` / `goto_url(...)`, `wait_for_load()`, then sleep ~3.5s — the list is client-rendered and early reads come back empty. Query shape: `<song> <artist>`, then accept the first row whose artist field matches exactly. Snippets and the row-extraction JS: `references/browser-search-recipes.md`.
3. **Pick the studio album version.** One query returns the same title many times over: studio album, 20th-anniversary/deluxe editions, boxed compilations ("The Studio Album Collection"), remixes, acoustic or remastered B-sides. Choose the row whose album is the record the song was originally released on. Shipping a remix or a compilation entry is the failure mode of this step.
4. **Order for the listener.** A playlist built for someone new to the genre opens with the softest, most accessible tracks and builds; a playlist for a fan is release-ordered. Order is a deliberate choice, not search-result order.
5. **Deliver** the numbered `URL — Title` list plus the two-line how-to (new empty playlist, paste links, done in under two minutes). Offer the login-driven route only if they actually ask for the playlist to be created for them.

## Pitfalls

- **Never hand-write or guess a track ID.** Spotify IDs are opaque base62 strings; a plausible-looking one is a fabricated link. Harvest every ID from a live search or omit the track.
- **The same song appears under several album rows** — dedupe by track ID after collecting, and keep only the canonical-album row.
- **Don't burn calls retrying the login.** Failed attempts look like credential problems but are fingerprint scoring; a fresh page load, slower pacing, and real coordinate clicks all reproduce the same error.
- **Anonymous search ignores field filters.** `track:` / `artist:` operators do not constrain the anonymous web search results — put song and artist as plain text and verify the artist field per row.
- **Verify the artist field, not the title.** Cover versions and tribute recordings share exact titles; match on artist + album before accepting a row.
- **Existing curator skills already own track selection for scenes** — do not re-derive a band list here; pull it from `music-scene-curation` and use this skill only for link resolution and delivery.

## References

- `references/browser-search-recipes.md` — the exact search URL pattern, row-extraction JS, and batch-harvest loop for pulling many canonical track IDs in one browser call.
