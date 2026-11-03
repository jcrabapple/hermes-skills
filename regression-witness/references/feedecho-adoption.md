# Worked example: FeedEcho adoption (2026-10-11)

First real adoption, on `~/projects/feedecho` (OSS repo, branch `ci/regression-witness`).

## Layout

```
scripts/witness.py, scripts/baseline_audit.py   # copied from this skill (CI needs them in-repo)
scripts/regression_gates.sh                     # single entry point: CI + local
witness/witness-fixes.json                      # 15 documented fixes
witness/linux/manifest.md.json                  # signed snapshot
witness/linux/history.jsonl                     # one line per regen
witness/baseline.json                           # ratchet floors, per-file counts
```

`witness/`, not `verification/`: the repo already has a top-level `verification.py`
(email verification), and a same-named directory beside it is an import-shadowing hazard.

## Fixes chosen

Picked from the feedecho skill's documented incidents, preferring fixes whose
failure is silent or user-visible-only (login lockout, readonly sqlite after
upgrade, SSRF range drift) over ones a unit test already pins tightly. Each
marker was grepped in the live tree before committing. Two use `forbid`:
`CONTAINER-NO-USER` (`^USER\s` in Dockerfile) and `SSRF-CGNAT-EXPLICIT-CHECKS`
(`return\s+not\s+ip\.is_global`). `READER-PLAN-FAIL-CLOSED` uses a 4-line
marker because `limits = settings.PLAN_LIMITS.get(plan)` alone is generic.

Repo-specific trap: `tests/test_env_prefix.py` fails on ANY tracked file
containing the legacy misspelled env prefix (FEEDECHO without its second E),
so markers/descs must not quote it. `ENV-LEGACY-PREFIX` uses
`legacy = LEGACY_ENV_PREFIX + name` instead.

## Ratchets (initial floors)

noqa 12, type-ignore 2, bare-except 0, swallowed-exception 3 (multiline).
Excluded: `tests/ scripts/ dist/ docs/ nix/ static/`.

## CI wiring

- `tests.yml`: standalone `regression-gates` job (installs only `cryptography`).
- `docker.yml`: step in the `test` job that `docker` `needs:`, so a regressed
  fix blocks the GHCR publish, not just the push check.

## Proven failures (real tree, then restored)

| Mutation | Gate output |
|---|---|
| CSRF `sec-fetch-site` guard replaced with `if False:` | REGRESSED CSRF-NULL-ORIGIN; 4 other app.py fixes drift (summary line) |
| `USER 10001` added to Dockerfile | REGRESSED CONTAINER-NO-USER via `forbid` |
| `# noqa` appended to utils.py | noqa 13 > 12, blamed `utils.py:220` |
| swallowed `except Exception: pass` in images.py | 4 > 3, lists both images.py matches |
| fix entry added without regen | STALE: NEW-001 |
| two failures at once | both reported (no `set -e`), exit 1 |

## Maintenance

- New documented fix → add entry → `python scripts/witness.py regen --root . --dir witness` → commit `witness/` with the fix.
- Release time: optional regen so history gains a snapshot per tag (bisect granularity = regen frequency).
- Deliberate new noqa etc. → `scripts/regression_gates.sh --update-baseline` in the same commit.
