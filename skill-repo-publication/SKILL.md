---
name: skill-repo-publication
description: "Use when syncing hermes-skills repo: audit, sanitize, push."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [skills, publishing, github, leak-audit, sanitization]
    related_skills: [hermes-agent-skill-authoring, writing-skills]
---

# Publishing a Public Skills Repo

## Overview

Jason maintains a curated public repo of Hermes skills at `github.com/jcrabapple/hermes-skills`. The local `~/.hermes/skills/` library is the source of truth; the repo mirrors the FLAT skills plus a small curated categorized set (devops/, career/, dogfood/, smart-home/, social-media/). Syncs recur on a ~weekly basis (2026-08-10, 2026-08-26, 2026-08-28), so this is a standing workflow, not a one-off.

Repo layout facts:
- **Live local clone: `~/hermes-skills`.** `~/src/hermes-skills` is a stale clone — never touch it.
- Remote is **SSH** (`git@github.com:jcrabapple/hermes-skills.git`); HTTPS push hangs with ksshaskpass on this machine.
- The repo ships its own tooling: `scripts/audit-skill-for-publish.sh` (per-skill leak audit), `scripts/sweep-all-local-skills.sh` (batch), `scripts/pre-commit` hook. These are ALSO installed at `.git/hooks/pre-commit`.

For single-skill authoring internals (frontmatter, generalization checklist, README template), see the bundled `hermes-agent-skill-authoring`. This skill covers the repo-level batch sync: scope discovery, exclusion policy, auditing, sanitization, README, and push.

## When to Use

- "Update the repo with our current skills" / "sync hermes-skills"
- Any export of local skills to a public surface (GitHub, gist, blog)
- After a leak is found anywhere: sweep the whole library, fix repo + local copies

Don't use for: creating a brand-new skill (writing-skills), authoring SKILL.md structure (hermes-agent-skill-authoring).

## Workflow

### 1. Scope discovery

- Check for MULTIPLE local clones: `~/hermes-skills` (live) vs others (stale). Compare `git log` dates; sync only the live one.
- `git status` first: the repo may be AHEAD of origin (unpushed fixes). Those commits must not be reverted by older local copies — diff before overwriting.
- Local skills live in BOTH flat dirs AND category subdirs (`research/`, `social-media/`, ...). A flat `ls ~/.hermes/skills/` misses categorized ones — recurse one level.
- For each repo skill, compare every local copy (flat + categorized). **mtime alone is misleading**: reorganizations move files into category subdirs without content change. Content-diff the SKILL.md.

### 2. Policy triage (what never goes in)

| Class | Handling |
|---|---|
| Third-party skills (LICENSE, foreign `author:`/`homepage:`, foreign `git remote`) | README "Recommended External Skills" table, never copied — attribution laundering. EXCEPTION: a bundled/optional skill from the upstream hermes-agent repo (MIT, named upstream author) MAY be forked in on explicit request — keep the original `author:`, add a "Fork note" right under the H1 naming the upstream repo + author + license, mark every local addition with `(fork)` inline, and bump `version:` |
| Upstream-fork additions built from a personal incident (names, phones, addresses, ticket/case IDs) | Re-scan the whole skill for those INCIDENT TOKENS (all names, phone digits, cities, ticket numbers, redaction-adjacent substrings) before pushing — the generic leak audit does not know them. Require zero hits; ignore only tool-output wording collisions |
| Personal runtime files (real `config.yaml`, `.herenow/state.json`, publish slugs, monitoring findings) | Exclude |
| Family-personal content (names of family members in worked examples) | Exclude or genericize |
| Local-only scripts hardcoding personal paths (`~...`, `hermez.prose.sh`) | Exclude even when the SKILL.md itself is generic |
| Personal inbox IDs, service instance URLs (`*.snakepit.us`, `*.pikapod.net`), AgentMail addresses | Sanitize to placeholders |

### 3. Copy + sanitize

- Copy repo READMEs over local ones (repo owns human-facing docs).
- Sanitize with **regex-based** edits only — never literals for secret-shaped strings (see the display-masking pitfall).
- The audit tool's own false-positive exemptions get tuned during these runs; both `scripts/pre-commit` AND `.git/hooks/pre-commit` must be patched.

### 4. Audit

- **Per-skill output is ground truth**: `bash scripts/audit-skill-for-publish.sh <dir>`. The aggregate sweep summary can report 0 passes / exit nonzero spuriously (set -e + pipefail, missing +x on the audit script) — when summary and individual runs disagree, trust the individual runs.
- The audit script is a FILTER, not a judge: read every hit before "fixing". Placeholder exemptions must be tuned as new false positives appear.

### 5. README

- Regenerate one-line descriptions from each new skill's frontmatter `description`.
- Verify with a checker script: every added skill has a row, each row is ONE line, no duplicate `###` headers, no rows for skills never added, no missing rows for added skills. Subskills covered by a parent row are acceptable to skip.

### 6. Commit + push

- One well-described commit for the whole batch (amend junk retry messages like `retry3`).
- `git push origin main` (SSH remote already set).
- After pushing, sync the sanitized files BACK into `~/.hermes/skills/` so local and public stay identical.

## Common Pitfalls

1. **Masked display ≠ file bytes (the display-layer trap).** Tool/terminal output masks secret-shaped strings (phones, keys, tokens) as e.g. `+1-555-555-5555`. A grep hit that looks "partial redacted" usually means the file contains the FULL value. Literal `replace`/patch with the masked form silently no-ops. Diagnosis recipe: grep shows a hit → python literal search fails → dump bytes (`xxd`, `od -c`, python `repr`) → the file has real data, the mask is display-only. Fix with regex matching the real shape (`\+\d{11}`) or construct literals programmatically. This cost 4+ debug rounds on 2026-08-28.

2. **Audit-script filter semantics.** Exclusion filters (`grep -vE`) must apply to the grep HITS, not the check's displayed output — the v1 script piped the exclusion after `check()` returned, so placeholder-only content always failed AND real hits hid behind flaky SIGPIPE. Fix: apply exclusions inside the check, to the hits.

3. **Bash quoting layers.** `\\$HOME` inside a double-quoted script line expands to the real home dir at runtime (and tool wrappers add more layers). Use the `[$]HOME` char-class form — immune to every quoting layer.

4. **Pre-commit hook false positives.** Email patterns trip on `git@github.com`; phone patterns trip on hex DDNS hostnames (`+1-555-555-5555.dynv6.net`). Exclude the hostname shape `[0-9*]{6,}\.[a-z]{2,4}` WITHOUT a `$` anchor — diff lines start with `+`, so line-end anchors never match.

5. **Terminal masking corrupts write round-trips.** `patch`/`write_file` round-trips mangle secret-like strings (a "masked" literal is interpreted as a secret and rewritten). For anything secret-shaped, write a `.py` with write_file and run it with python3.

6. **Leaks cluster.** Finding one leak means sweeping every skill in the library, not just the one being published.

7. **Domain-vocabulary false positives: review, then bypass with a documented reason.** Niche-domain skills trip the email and phone patterns on the domain's own published addresses (privacy@…, support@…, dpo@…) and on legal citation numbers (Cal. Civ. Code 1798.120 / 1798.135 reads as a phone). Verify EVERY hit is genuinely public/innocuous, then `SKIP_AUDIT=1 git commit` and list the reviewed hits in the commit message. Never bypass with unreviewed hits, and never silently hand-edit the hook to whitelist per-domain content.

8. **Audit bypass ≠ unchecked.** After any bypass, verify externally what the hook can't: list the exact files on GitHub (`gh api repos/…/contents/<skill>/<dir> --jq '.[].name'`) so the pushed tree is confirmed, not assumed.

## Verification Checklist

- [ ] All 75+ skill dirs pass `audit-skill-for-publish.sh` individually
- [ ] No personal emails, phones, paths, inbox IDs, or instance URLs in the tree
- [ ] Third-party skills only in the README external table
- [ ] README: one row per skill, one line per row, no duplicate headers
- [ ] Single commit, descriptive message, pushed to origin/main via SSH
- [ ] Sanitized files synced back to `~/.hermes/skills/` (rsync `--delete --exclude __pycache__`; remove any `__pycache__` the compile check created before committing)
 - [ ] For forks: zero hits grepping the tree for every incident token (names, phones, addresses, ticket/case IDs); bypass commits document each reviewed hit in the message

See `references/leak-audit-debugging.md` for the byte-level debugging saga and exact regexes used in the 2026-08-28 sync.
