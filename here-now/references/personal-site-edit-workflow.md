# Personal-site iterative edit workflow (here.now hosted)

For a standing personal site (source-controlled HTML in a local project dir, permanently
published under one here.now slug and mounted to a custom domain), edits follow a fixed
cycle — never build a new slug or republish from scratch for a copy change.

## The edit cycle

1. Read the relevant section of the source `index.html` before patching — hand-written
   multi-line HTML in third-person copy means a search pattern rarely matches the first time;
   grep with context lines, then patch.
2. Apply edits to the source repo with `patch` (and mirror user-voice/copy changes into the
   repo's PRODUCT.md or spec doc if one exists, so the doc doesn't drift from the page).
3. Validate locally: run the repo's `scripts/validate.py` if present (parses HTML, checks
   unique ids, anchors, external links, required sections). Add a quick Python assertion pass
   for text-specific changes: the removed string absent, each new list item present, no
   third-person placeholders left.
4. Commit: `git add -A && git commit -m "..."` — one commit per user edit request, so any
   deployed state maps to a known commit.
5. Stage a clean deploy dir in scratch (`cp index.html` + `cp -a css js fonts assets`) and
   publish to the SAME slug:
   `~/.hermes/skills/here-now/scripts/publish.sh "$DIST" --slug <existing-slug> --client hermes`
   The slug lives across sessions (it is the permanent site), so get it from state/memory,
   never by creating a new site.
6. Verify LIVE, not locally: fresh browser navigation of the CUSTOM DOMAIN (not the
   here.now slug URL — DNS/edge caches differ) with a cache-busting query (`?v=N`, increment
   per check), extracting the exact edited strings and `scrollWidth > clientWidth` for
   overflow. Report only after this readback matches the request.

## Copy preferences for this user's public pages

- Descriptions of his own services/projects are written in HIS voice, first person
  ("I built…", "My…", "I run…") — never "Jason's" or "his"; he reads it as his own page.
- Use his exact wording when he provides replacement text — patch it verbatim, no polish,
  no reformatting.
- Inventory/interests lists are plain nouns ("Music", "Travel"), not genre- or
  mood-specific phrasing, unless he supplies the phrasing.
- Fun/lore captions (taglines, flavor text) must match his actual identity — if he corrects
  one, treat the correction as the canonical text and keep it verbatim.

## Adding a list entry (Active Systems / projects row)

A new row in a counted, numbered list is NOT one edit — it touches every counter synced to
the list. When adding one, update ALL of these in the same pass or validation/deploy fails:

- The row itself in `index.html` (id chip, name, first-person description, LIVE link,
  status) and the section heading chip (`SYS 08` → `SYS 09`) plus the count phrase in the
  section subtitle ("Eight systems…" → "Nine systems…").
- `EXPECTED_PROJECTS` in `scripts/validate.py` (the board-row count assertion).
- The `board-row.flap:nth-child(N)` staggered-animation delay in `css/style.css` — add the
  next nth-child so the new row animates in sequence.
- Mirror entries in the repo docs (PRODUCT.md project list, DESIGN.md chip examples).
- Before writing the description copy, fetch the target site once (web_extract) so the
  one-line blurb describes what the service actually is, in his first-person voice.

## Pitfalls

- A counted list has hidden sync points (validate.py expected counts, CSS nth-child
  animation delays, section-heading chips, doc mirrors). Grep the repo for the current count
  string and the last row's id before adding or removing an entry — a mismatch fails the
  validator after deploy or leaves the new row unanimated.
- Verify text changes by DOM readback on the live domain, not by trusting the publish
  result — the publish succeeds even if you patched the wrong element or left a stale
  copy in a sibling section.
- Increment the cache-busting query param on every verification pass; a repeated `?v=1`
  serves the stale edge copy and wastes a debugging round.
- Keep the source repo as the single source of truth: a hot-fix applied only to the staging
  dir dies on the next edit. If the live page and repo ever diverge, diff them before the
  next edit, not after the deploy.
