---
name: obsidian-vault-formatting
description: >
  Use when formatting the vault, adding MOCs, or fixing broken wikilinks.
tags:
  - note-taking
  - obsidian
  - knowledge-base
metadata:
  author: hermes
  version: "1.0"
---

# Obsidian Vault Formatting & MOC Generation

## Weekly health job (cron)

`~/.hermes/scripts/obsidian_vault_health.sh` runs Sundays 07:00 ET as a
no_agent cron ("Obsidian Vault Health", id 0da8b79c7260, Telegram delivery).
It applies stages A + C (deterministic), commits + pushes to Gitea, and
reports: notes formatted, files changed, broken wikilinks (report only, never
auto-resolved). Silent when healthy — empty stdout means no message. It uses
the skill's scripts by path, so keep the scripts working and the job needs no
updates. Broken links reported there should be resolved manually with stage D
in a session.

Bulk vault standardization done once on Jason's vault (Aug 2026): 428 notes, 31 MOCs.
The vault is now standardized and future work must MATCH its conventions (below) and keep
scripts idempotent. Full worked detail, real bug list, and verification recipe:
`references/vault-formatting-moc-generation.md`.

## Vault conventions (match these when creating or editing notes)

- **Frontmatter:** `title: "Display Name"` first, then `tags:` as a YAML list.
  Folder-derived tags are lowercase, hyphenated folder names (`home-maintenance`,
  `hawaii`, `maui`). Root-level notes get hand-assigned topic tags (ROOT_TAGS dict).
  Preserve existing keys (`share_link`, `date`, `source`, `author`, `slug`, `sources`).
- **Every note has an H1** (`# Title`) — files starting with `##` still need one.
- **Every directory has `Name MOC.md`** with one-line descriptions per note; big subdirs
  get their own MOC, small ones fold into the parent with `_in <dir>_` annotations.
- **Secrets never appear in MOC descriptions** — redact API keys, tokens, license keys.

## Pipeline (four stages, each independently runnable + idempotent)

Scripts: `scripts/format_vault.py` (stages A/B/C) and `scripts/resolve_links.py`
(broken links). Vault path from `OBSIDIAN_VAULT_PATH` or `~/Documents/Obsidian Vault`.

1. **Stage A — frontmatter + H1:** merge `title` + `tags` into every note's frontmatter,
   add missing H1s. Preserve all pre-existing FM keys.
2. **Stage B — Related wikilinks:** add `## Related` only for high-confidence title
   mentions. Candidate rules that prevent noise: distinctive multi-word titles only,
   case-sensitive, exclude date-titled notes and `Part N` stems, skip files that already
   have a `## Related Notes` section.
3. **Stage C — MOCs:** Vault MOC at root + per-directory MOCs, one-line descriptions.
4. **Stage D — broken wikilinks:** scan + resolve in one pass, fence-aware (code blocks
   don't resolve in Obsidian, so `[[$VAR]]`/`[[providers]]` are false positives). Taxonomy:
   - `REMAP` dict: retarget to the closest real note, alias keeps display text
     (`[[2026-06-15-graphene-as-real-vibranium|Graphene Real-World Vibranium]]`).
     Covers title-style links that match an H1 but not a filename, and hub links
     (`Research Index` → `[[Research MOC|Research Index]]`). Verify candidate H1s
     manually — near-duplicate notes exist (two solid-state battery notes).
   - `WIKI` dict: `Wikipedia: [[X]]` refs → external markdown links.
   - `SPECIAL_PLAIN`: bracket artifacts (`[[144,12,12]]` → `[144,12,12]`), bare URLs.
   - default: unlink to plain text (topic mentions in Related sections,
     `— if exists` speculative links, skill names, defunct services). Text preserved.
   - skip: `![[image.jpeg]]` embeds (attachments may live on other devices) and fences.
   - self-remap guard: remap target == own stem → unlink.
   Rebuild the REMAP/WIKI tables per-vault before running; run it LAST (MOC generation
   adds new links).

## Pitfalls (each cost a debug cycle in the original run)

- **Test against the REAL vault, not a copy.** Scripts that hardcode
  `~/Documents/Obsidian Vault` via expanduser ignore test copies — the "dry run on the
  copy" actually modified the real vault. Parametrize the vault path, or confirm with
  `git status` which tree moved before trusting the test.
- **Idempotency is the acceptance test:** a re-run must produce zero diffs. Known bugs:
  preserved FM blocks gain leading blank lines each run (strip leading AND trailing
  empties); first-run output can order `tags` before `title` (one-time normalization);
  stale MOC stems from previous runs pollute the name pool (`Recipes MOC 2` instead of
  `Mead Recipes MOC`).
- **MOC regeneration order matters:** delete stale MOC files BEFORE computing stems/names,
  sort MOC dirs by depth (top-level claims its basename first), exclude ` MOC`-suffixed
  titles from the used-name pool.
- **Dict-key collapse undercounts:** grouping notes by bare basename overwrites siblings
  (all Hawaii notes key as `"Hawaii"` → count collapses). Key by unique path or pass the
  subdir name as prefix. This also breaks `_in <dir>_` annotations for single-level
  subdirs.
- **one_liner extraction:** strip `[[wikilinks]]` BEFORE truncation (unclosed `[[` breaks
  the link checker), skip table rows and bullets, drop the dash for empty descriptions,
  redact secrets.
- **obsidian-git auto-commits in the background** every few minutes. Your manual final
  commit only contains the last few files; verify with `git log` and push (remote URL has
  the token embedded — plain HTTPS hangs).

## Verification (do all before declaring done)

- **Stem uniqueness:** `len(set(stems)) == len(files)` catches MOC name collisions.
- **YAML validity + presence:** parse every frontmatter block; 0 invalid, 0 missing FM/H1/tags.
- **Broken-link check:** count `[[target]]` refs against the stem set, normalize
  path-prefixed links (`[[Research/foo]]`), use `(?<!\!)\[\[` so `![[image]]` embeds
  don't count.
- **"New broken links" = HEAD vs working tree with the SAME checker code** (git archive
  both trees). Different checker regexes between runs produce phantom deltas (242 vs 240
  in one session — both were actually zero new).
- Debug output truncating a file at 120 chars is display truncation, not corruption —
  read the real file before assuming data loss.

## Reference

- `references/vault-formatting-moc-generation.md` — full session detail: stage-by-stage
  behavior, all 8 bugs with fixes, redaction patterns (incl. license-key regex safe against
  date slugs), obsidian-git plugin behavior, final verification numbers.
- `scripts/format_vault.py` — stages A/B/C (frontmatter+H1, Related links, MOCs).
- `scripts/resolve_links.py` — stage D (broken-link inventory + resolution).
