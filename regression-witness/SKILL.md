---
name: regression-witness
description: "Use when protecting documented bug fixes from silent regression during refactors: cryptographic witness manifests (SHA-256 + marker substring + Ed25519) and monotone-decreasing baseline audit gates, ported from ruvnet/ruflo's verification stack."
version: 1.0.0
author: Jason Crabtree
metadata:
  hermes:
    tags: [verification, ci, regression, testing, quality]
    related_skills: [verification-before-completion, external-review-triage]
---

# Regression Witness

Protects fixes that would otherwise rot. The problem it solves: unit tests verify code paths, but a refactor that deletes a load-bearing line of a documented fix can pass every test and still break the fix. Two gates from ruflo's `verification/` directory, ported to Python:

1. **Witness manifest** — every documented fix records a SHA-256 file fingerprint plus a marker substring that must remain present. The manifest is Ed25519-signed with a key derived from the git commit, so anyone holding the commit can re-derive the pubkey and verify. A temporal history (append-only JSONL) bisects when a regression was introduced.
2. **Baseline audit gate** — for countable violation classes (lint suppressions, TODO density, missing test coverage markers, etc.), a monotone-decreasing baseline that fails CI if the count rises. Supports `--update-baseline` for deliberate increases.

## When to Use

- A project has documented, load-bearing fixes you want to survive refactors
- You want CI to block a release when a fix's load-bearing code is deleted
- You need to know *which commit window* reintroduced a regression, fast
- You want a ratchet on a violation count that should only ever go down

**Don't use for:** greenfield code with no history of silent regressions, or as a substitute for actually testing behavior. A witness proves presence of code, not correctness. The ruflo docs say it plainly: it attests that the fix's code is still there, not that it still works.

## Layout

```
scripts/
  witness.py           # init / regen / verify / history
  baseline_audit.py    # scan / compare against baseline
```

`baseline_audit.py` is stdlib-only. `witness.py` signs with `cryptography` (preferred) or `pynacl`. With neither installed, `verify` prints `signature valid: unchecked` and still enforces the SHA-256 manifest hash and every fix marker, so it never fakes a pass. There is deliberately no hand-rolled Ed25519: the seed is derived from a public commit hash, so the signature only adds tamper-evidence on top of the hash, and a homemade curve implementation is a liability for that little benefit (a first attempt here failed RFC 8032 vectors; clamped-key pubkeys matched while nonce-based signatures did not, which is exactly the subtle failure mode that makes DIY crypto a bad trade).

`verify` infers the repo root as three levels above the manifest (`<root>/verification/<os>/manifest.md.json`). Pass `--root` if your layout differs.

## Quick Start: Witness

```bash
cd <your-project>
python <skill-dir>/scripts/witness.py init --root .
# Edit verification/witness-fixes.json: one entry per documented fix
python <skill-dir>/scripts/witness.py regen --root .
python <skill-dir>/scripts/witness.py verify --manifest verification/<os>/manifest.md.json
```

### Registering a fix

```json
{
  "fixes": [
    {
      "id": "MY-001",
      "desc": "Race in token refresh — early-return on in-flight refresh",
      "file": "src/auth.py",
      "marker": "if self._refreshing: return self._refreshing"
    }
  ]
}
```

**Marker choice is the load-bearing skill** (their tutorial's phrase, and it's right):

| Bad marker | Why |
|---|---|
| `'function'` | Matches any file with functions |
| `'TODO'` | Flaps as TODOs come and go |
| `'fix'` | Too generic |

Good marker: the exact distinctive substring the fix introduces, e.g. the guard clause, the import swap, the fallback path. Pick from the diff, not from the neighborhood. A marker may span lines (`\n` in the JSON string; CRLF is normalized before matching), which helps when one line alone is generic.

**Fixes that are an absence** (a removed `USER` directive, a header value that must never return, a banned call) add an optional `forbid` regex, matched MULTILINE so `^USER\s` anchors to a line start. The fix holds only when the marker is present AND `forbid` does not match:

```json
{"id": "CONTAINER-NO-USER", "desc": "...", "file": "Dockerfile",
 "marker": "ENTRYPOINT [\"/app/docker-entrypoint.sh\"]", "forbid": "^USER\\s"}
```

Keep `forbid` out of comments' reach: a regex like `no-referrer` alone would match an explanatory comment saying "NOT no-referrer". Anchor it to the code shape (`"Referrer-Policy"\]\s*=\s*"no-referrer"`).

**Stale-manifest check.** `verify --fixes <witness-fixes.json>` also fails when a fix is listed but absent from the signed manifest, which catches "added an entry, forgot to regen". Always pass it in CI.

**Witness dir name.** `--dir` (on `init`/`regen`) sets the directory under root; default `verification`. Use something else when the repo already has a `verification.py` module (FeedEcho does, so it uses `--dir witness`): a same-named directory next to a module is a needless import-shadowing hazard.

### Drift vs regression

The toolkit distinguishes:

- **verified** — file hash unchanged, marker present
- **drift** — marker present but hash changed (legitimate edits around the fix; warning only, printed as one summary line so CI logs stay readable)
- **regressed** — marker gone, or `forbid` matched (the fix was deleted; hard failure, exit 1)
- **missing** — file gone

Only regression and missing fail the gate. Drift is a warning so normal development doesn't trip it. Hot files drift constantly (every `app.py` edit drifts every fix in it); that's expected and is why drift never fails.

**CI never writes.** CI runs `verify` against the committed manifest plus the current tree. Re-signing (`regen`) is a local step done when a fix entry is added or at release time, committed with `witness/` as one unit. A CI job that regens would either need write-back or would throw the history away.

### History and bisecting

```bash
python witness.py history --history verification/<os>/history.jsonl summary
python witness.py history --history verification/<os>/history.jsonl regressions
python witness.py history --history verification/<os>/history.jsonl timeline --id MY-001
```

`regressions` prints the last-pass and regressed-at commits. `git log lastpass..regressed` collapses bisect from "many commits" to "the few in this window."

### Signature model (what it does and doesn't prove)

The Ed25519 key is `sha256(gitCommit + ':witness/v1')`. Anyone with the commit hash can re-derive the pubkey and verify the signature, no committed secret required. This proves the manifest matches the tree and detects tampering after signing. **It does not defend against the committer** (who can always re-sign at a new commit). It's provenance and tamper-evidence, not a security boundary — same honesty as ruflo's design, minus their "cryptographically prove" marketing line.

## Quick Start: Baseline Audit

```bash
# First run — establish the floor
python baseline_audit.py scan . --pattern 'except Exception:\s*pass' --name 'swallow-except' --update-baseline

# Later runs — fail if the count rises
python baseline_audit.py scan . --pattern 'except Exception:\s*pass' --name 'swallow-except'
```

- `--name` keys multiple checks into one baseline file (`verification/baseline.json`).
- `--update-baseline` deliberately raises the floor when a new violation is approved — use in the same commit as the change, so review sees it. When a count DROPS, the check passes with a hint to re-lock; locking is what makes the ratchet monotone.
- `--max N` sets a hard ceiling without a baseline file.
- `--multiline` searches whole files so a pattern can span lines. Needed for the swallowed-exception class: `'except\s+Exception\s*:\s*\n\s*pass\b'` (a line-based regex never sees the `pass`).
- Baseline entries are `{"count": N, "files": {path: n}}`. On a regression the report blames only files whose own count rose and lists every match in them. It cannot tell WHICH line in a grown file is new, and it does not fire when a violation moves between files at the same total. An older bare-int entry still gates the total but prints every match; re-lock to upgrade it. (The first version blamed `matches[prev:]`, which named the wrong file whenever the new occurrence did not sort last.)

### One gate script per repo

Put the witness verify and every audit pattern in a single `scripts/regression_gates.sh` that CI and humans both run, so the patterns live in one place. Use `set -uo pipefail` WITHOUT `-e` and accumulate `rc`, so one failing gate does not hide the others; exit nonzero once at the end. Pass `--update-baseline` through to every audit. Worked example: FeedEcho, `references/feedecho-adoption.md`.

## CI Integration

```yaml
regression-gates:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - run: |
        python scripts/witness.py verify --manifest witness/linux/manifest.md.json \
          --fixes witness/witness-fixes.json
        python scripts/baseline_audit.py scan . --pattern '...' --name 'my-gate'
```

Verify only, never `regen` — see "CI never writes" above. Add `pip install cryptography` to the job if the runner image lacks it, or the signature line reports `unchecked`. When the gate must also block a release/publish workflow (not just PR tests), add the same step to that workflow rather than duplicating the patterns.

Invoke the scripts by absolute path from the skill dir (`~/.hermes/skills/software-development/regression-witness/scripts/`), or copy them into the target repo's `scripts/` when CI needs them; they have no repo-specific paths.

## Verification

- [ ] Every fix has a distinctive, non-generic marker (grep the diff to confirm)
- [ ] Every marker grepped in the LIVE tree before committing the fixes list
- [ ] Repo-wide scanning tests (e.g. banned-string scans over `git ls-files`) still pass with the new tracked files
- [ ] Each gate proven to FAIL on a real mutation of the target repo, then restored
- [ ] `verify` passes in the current tree
- [ ] History appends on every regen (JSONL grows by one line)
- [ ] Baseline audit passes on current tree with `--name` keys documented
- [ ] CI gate wired so regression or missing blocks merge/release

## Common Pitfalls

1. **Markers from the neighborhood, not the fix.** If `grep marker` matches code that predates the fix, the witness will pass when the fix is deleted. Pick a string the fix specifically creates.
2. **Hand-editing `manifest.md.json`.** Breaks the signature; always `regen`.
3. **Cross-OS manifest editing.** Manifests are per-OS (LF/CRLF, path separators). Don't copy one into another OS's folder.
4. **History without manifest, or manifest without history.** They belong in the same commit; one without the other loses the bisect layer.
5. **Using this as a security boundary.** It's tamper-evidence, not trust. See the signature model note above.
6. **Baseline audit patterns that count non-violations.** If the regex matches legitimate code (e.g. `except Exception: pass` in a test fixture), either exclude with `--exclude` or fix the pattern. A gate that fires on legitimate code gets disabled within a week.

7. **First regen after adding a fix reports `verified`, not `drift`.** With no prior history entry for that ID, the first snapshot establishes the fingerprint. Drift only appears when the file hash changes against a previous snapshot while the marker survives.
8. **`regen` exits 1 on regression.** In CI that's the gate; locally, don't chain `regen && git commit` expecting it to always pass.

## Credits and Provenance

Ported from `ruvnet/ruflo` `verification/README.md` and `docs/validation/README.md` (MIT). Their design: three-layer regression protection (behavioral smokes, witness manifest, temporal history). The witness layer is theirs in concept and command surface (`init`/`regen`/`verify`/`history`); the implementation here is an independent Python port using `cryptography`/`pynacl` for Ed25519.

Verified end-to-end (scratch git repo): clean regen → verified; unrelated edit → drift, exit 0; fix line deleted → regressed, exit 1; `history regressions` names the exact two-commit window; hand-edited manifest → hash and signature both fail; no crypto backend → `unchecked` warning with hash still enforced; baseline ratchet fails on +1 and names the file:line. The baseline audit is a generalization of their ADR-112 tool-description audit to arbitrary countable violation classes.
