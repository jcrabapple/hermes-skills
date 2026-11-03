# Emoji / Insertion Picker

Data source, dataset vendoring, search semantics, and the bundle/rendering budget for a
composer emoji picker (or any similarly large insertion picker).

## Two sources, one picker

| Source | Endpoint | Insert as | Notes |
|--------|----------|-----------|-------|
| Server custom emoji | `GET /api/v1/custom_emojis` | `:shortcode:` | Requires auth on GTS; legitimately returns `[]` on an instance with none uploaded. Own section, never the only section. |
| Built-in unicode set | vendored dataset (below) | the literal character | Ships with the app; works on every instance. |

## Vendoring the unicode set

Hand-written emoji lists fail on search, not on coverage: a single keyword per emoji means
one plausible hit for a common word. Use the Unicode CLDR data (labels, keyword tags,
shortcodes) via the emojibase data packages.

1. Fetch the CLDR-derived data (`emojibase-data` JSON) once and emit a **trimmed** vendor
   file: the character, its label, its tokens (label words + CLDR tags + shortcode with
   `_`/`:` stripped, lowercased), and its group.
2. Trim hard — drop component/skin-tone variants that only bloat the file.
3. Keep the transform as a checked-in build script exposed as an npm script (e.g.
   `pnpm emojis`) that writes `src/state/emoji-data.json`, and commit the generated file.
   Regenerating must not require network access at build time.
4. A ~1,900-entry result covers 9 groups (Smileys & Emotion, People & Body, Animals &
   Nature, Food & Drink, Travel & Places, Activities, Objects, Symbols, Flags).

Grep groups out of CLDR group order rather than inventing names, so labels and category
headers stay the official ones.

## Search semantics

- Lowercased substring (`includes`) match across the token array, all groups searched at
  once; show the count per group while filtering.
- Test with a word that should have many hits (`water`: watermelon, droplet, water wave,
  shower, sweat droplets, water pistol, bubbles, potable water) **and** one click to verify
  insertion lands at the caret.
- Accept the collateral substring matches (`rain` → train, Bahrain). They are the same
  mechanism that makes the good matches work; whole-word matching is the wrong fix.
- Share one filter/group function between the picker UI and any search field so both stay
  consistent.

## Bundle and render budget

A full set is ~230KB of JSON (~52KB gzipped). Untreated it roughly doubles a small SPA's
main bundle for a surface that only exists inside the composer.

- `resolveJsonModule: true` in tsconfig is required to import JSON at all (project configs
  with `moduleResolution: bundler` do not imply it).
- Load it with a dynamic `import()` from a state module (`loadEmojiSet()`), guarded by a
  signal so the fetch happens once; the picker triggers it on open and the list function
  reads the signal so the view re-renders when the chunk lands.
- Rendered result: main bundle back to its pre-dataset size, dataset as its own chunk
  fetched on first picker open (measured 47.9KB vs 51.6KB gzipped ≈ main vs chunk).
- ~1,900 buttons in the DOM is fine with `content-visibility: auto` +
  `contain-intrinsic-size: auto 260px` on each group section.

## Pitfalls

- Fix a bad entry in the generated data (or the generator), never with a guard in the
  rendering code — shipped data is not an edge case to defend against.
- Do not gate the picker's render on the server's custom emoji: an instance with none is a
  normal answer, and awaiting it must not blank the unicode set.
- The icon for the affordance is part of the feature: check the shared icon sheet has a
  smiley for "insert emoji" before dispatching/committing, and never substitute a heart.
