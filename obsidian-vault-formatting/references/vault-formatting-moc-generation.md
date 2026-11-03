# Vault-wide formatting & MOC generation (worked Aug 2026)

Session-proven pipeline for standardizing a whole vault: 428 notes, 31 MOCs.
Script lived at `/tmp/vault_format/format_vault.py` (idempotent, staged A/B/C).

## Scope before/after (real numbers)

- 428 notes total, 286 without frontmatter, 105 without an H1 (files starting with `##`
  counted as missing a title — only `# ` at line start counts as an H1).
- After: 459 files (428 + 31 MOCs), 459 unique stems (0 collisions), 0 invalid YAML,
  0 missing frontmatter/H1/tags, 816 wikilinks, 242 pre-existing broken links unchanged,
  zero NEW broken links.

## Pipeline stages

- **Stage A — frontmatter + H1:** every note gets YAML frontmatter `title` + `tags`
  (folder-derived, lowercase-hyphenated), merged into existing frontmatter so
  `share_link`, `date`, `source`, `author`, `slug`, `sources` keys survive. Missing H1s
  added. Root-level files get no folder tag, so hand-assigned topic tags via a ROOT_TAGS
  dict (e.g. `Vault MOC`, `Home`, `Money`).
- **Stage B — Related wikilinks:** add `## Related` section only where the body mentions
  another note's title. Candidate rules (critical to avoid noise):
  - distinctive multi-word titles only (single words like `Coffee`, `keys` match everywhere),
  - case-sensitive,
  - exclude date-titled notes (`2026-06-29`) and `Part N` stems,
  - skip files that already have a `## Related Notes` section.
- **Stage C — MOCs:** Vault MOC at root + one per top-level dir + large subdirs
  (Prompts 14, Powershell 12, Mead Recipes 17, Recovery keys 19, Hawaii 8+6, Japan 9).
  Small subdirs fold into parent MOCs with `_in <path>_` annotations.
  Each entry gets a one-line description from the note body.

## Bugs found & fixed (each cost a debug cycle — don't re-learn them)

1. **H1 detection:** only `# ` suffices; `## `-first files still need a title.
2. **Test copy ignored:** script hardcoded `~/Documents/Obsidian Vault` via expanduser,
   so the "test" run actually modified the REAL vault. Parametrize the vault path or verify
   with `git status` which tree moved before trusting a dry run.
3. **Stale MOC stems pollute regeneration:** MOC files from a previous run are notes too;
   delete stale MOCs BEFORE computing stems/names, or subdir MOCs get renamed with
   `" 2"`-suffix de-collision names. Names went `Recipes MOC 2` → `Mead Recipes MOC`.
4. **Name collisions across dirs:** `Recipes/` and `Mead/Recipes/` both want `Recipes MOC`.
   De-collide by parent dir name, sort MOC dirs by depth so top-level claims its basename
   first, and exclude ` MOC`-suffixed titles from the used-name pool.
5. **Dict-key collapse undercounts:** counting notes by bare basename overwrites siblings —
   all 8 Hawaii notes keyed as `"Hawaii"` collapsed to 5 keys and inline subdir listings
   dropped. Key by unique path or pass subdir name as prefix. (This also broke `_in X_`
   annotations for single-level subdirs — they keyed as bare stems.)
6. **one_liner truncation cut wikilinks:** truncated text left unclosed `[[Family Agent…`
   in the MOC, which the broken-link checker flagged. Strip `[[wikilinks]]` (or skip the
   line) BEFORE truncation; also skip table rows and bullets.
7. **Secrets leaked into MOCs:** full API keys, tokens, encryption keys appeared in
   one-liners. Redact before writing: `sk-…`-style prefixes, `ghp_` tokens, license keys
   (dash-separated segments of ≥4 chars — safe against date slugs whose segments are 2
   chars). Empty descriptions render as dangling `— `; drop the dash when empty.
8. **Non-idempotency on re-run:** (a) preserved FM blocks gained a leading blank line each
   run (strip leading AND trailing empties); (b) first-run output ordered `tags` before
   `title` for 4 files (one-time normalization, then idempotent); (c) Stage B re-added a
   bogus `[[Recipes MOC]]` link to Mead MOC. **Acceptance test: re-run must diff to zero.**

## Verification methodology

- Broken-link checker must count `[[target]]` refs against the stem set, resolve
  path-prefixed links (`[[Research/foo]]`) by normalizing the path, and use the embed
  regex `(?<!\!)\[\[([^\[\]|#]+)` so `![[image]]` embeds don't count.
- **"New broken links" = compare HEAD vs working tree with the SAME checker code** (git
  archive both trees, or commit then `git show` per file). Different checker regexes
  between runs produce phantom deltas (242 vs 240 in one session — both "zero new").
- Stem uniqueness (`len(set(stems)) == len(files)`) catches MOC name collisions.
- A file whose body is truncated at 120 chars in debug output is NOT corrupted — check the
  real file before assuming data loss.

## obsidian-git plugin behavior

The obsidian-git plugin auto-commits every few minutes (message `vault backup: <ts>`).
Mid-task, the bulk of changes land in a plugin commit; a manual commit at the end contains
only the last few files. This is fine — verify with `git log`, then `git push origin main`
(the remote URL already embeds the token; plain HTTPS hangs, token-embedded works).
Remote: pikapod Gitea, `jcrabapple/Obsidian-Vault`.

## MOC description style

One line per note: `- [[Note]] — <one-liner>` (or `_in <dir>_` annotation for folded
subdirs). Skip table rows. Redact secrets. Drop dangling `— ` for empty descriptions.
