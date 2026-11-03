# Leak-Audit Debugging: the Display-Masking Saga (2026-08-28)

The full debugging path behind the "masked display ≠ file bytes" pitfall, from the 2026-08-28 hermes-skills sync. Skim this when a leak-audit fix "isn't taking" — it's the playbook for the exact failure modes.

## Symptom sequence (what actually happened)

1. Audit flagged phone numbers in `signal-gateway-guide`: showed as `+1-555-555-5555` (looks partial-redacted).
2. `patch` with the masked literal as old_string → "not found".
3. A python `replace()` built with the same literal → silently no-ops (no error).
4. `grep -n` shows the line; a python literal search across the file finds nothing. Contradictory evidence.
5. `od -c` / `xxd` on the line → the file contains **full phone numbers** (`+1` + 10 digits). The `****` was the TERMINAL DISPLAY layer masking secret-shaped output.

Conclusion: masking is display-only. The mask you see in tool output is NOT what's in the file. Every literal-based fix against a masked form is doomed; the "fix" must target the real bytes.

## Diagnosis recipe (use when grep shows a hit but a literal search fails)

```bash
# 1. Confirm the grep hit and the line number
grep -n 'pattern' file.md

# 2. Dump ACTUAL bytes of the line (display masking never touches these)
sed -n 'Np' file.md | od -c | head -20
# or
python3 -c "print(repr(open('file.md').readlines()[N-1]))"
```

If the bytes show real digits/keys where the display showed `****`, you're in mask territory. Fix with regex, never literals:

```bash
# regex matching the REAL shape, e.g. a full US phone:
python3 - <<'EOF'
import re
p = 'path/to/file'
c = open(p).read()
c = re.sub(r'\+1\d{10}', '+1-XXX-XXX-XXXX', c)
open(p, 'w').write(c)
EOF
```

## Why literal matching fails even when you "constructed the literal programmatically"

Shell quoting adds layers: `\\$HOME` in a double-quoted script line expands to the real home dir at runtime; a python string built with `'\\d'` may differ from the file's raw bytes. The robust forms:

- `[$]HOME` (char class) — immune to every quoting layer (bash, eval, tool wrappers).
- `\+\d{11}` style regexes instead of literal strings for anything secret-shaped.
- Verify with `od -c` BEFORE writing the fix, and grep the file again AFTER to confirm zero hits.

## Related audit-tooling bugs fixed the same session

- **v1 `check()` filter bug**: exclusions (`grep -vE`) were piped after the check function, so they filtered the check's *displayed output*, not the grep *hits*. Placeholder-only content always failed; real hits hid behind `grep -q` SIGPIPE flakiness. Fix: apply the exclusion inside the check to the hit stream.
- **Sweep summary unreliability**: `sweep-all-local-skills.sh` reported 0 passes / nonzero exit on clean runs (set -e + pipefail, and the audit script itself had a missing +x bit). Individual `audit-skill-for-publish.sh <dir>` runs are ground truth.
- **Pre-commit hook false positives**: `git@github.com` (email pattern) and hex DDNS hostnames like `+1-555-555-5555.dynv6.net` (phone pattern). Whitelist the hostname shape `[0-9*]{6,}\.[a-z]{2,4}` — no `$` anchor, because diff lines start with `+` so line-end anchors never match.
- **Patch both copies**: `scripts/pre-commit` (committed source) AND `.git/hooks/pre-commit` (live) — the hook is copied at install time, editing one leaves the other stale.
