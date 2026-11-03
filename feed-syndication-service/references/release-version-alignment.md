# Release Version Alignment & PR Merge Notes

## The failure this exists to prevent

`gh release create vX.Y.Z` never touches repo version strings. In the v1.9.1
release the tag shipped while pyproject.toml, app.py's FastAPI `version=`, the
flake/package derivations, and nix/README all still said 1.9.0 — the tree
under the tag reported an older version. Fix was a follow-up alignment commit.

## Version-string inventory (FeedEcho, but applies to any FastAPI+pyproject+Nix repo)

Every release bump must touch ALL of these, or the tag lies about the version:

- `pyproject.toml` → `version = "X.Y.Z"`
- `app.py` → `FastAPI(title="FeedEcho", version="X.Y.Z")` — baked at import
  time, so the live service needs a restart after bumping; verify `/healthz`
- `flake.nix` → `version = "X.Y.Z"` (both the flake package and the module)
- `nix/package.nix` → `version = "X.Y.Z"` AND `fetchFromGitHub { rev = "vX.Y.Z" }`
- `nix/README.md` → `rev = "vX.Y.Z"` AND the `nix-prefetch-url .../tags/vX.Y.Z.tar.gz`
  example URL

## Sweep command

```bash
grep -rn "<old-version>" --include=*.py --include=*.toml --include=*.nix --include=*.md . \
  | grep -v ".venv\|dist/"
```

Run after every bump and after merging any PR that touches packaging — a
contributor merge can introduce or reset version strings.

## Order of operations

1. Bump version strings and commit BEFORE tagging (ideal), or immediately after
   tagging (acceptable — same release, no gap between tag and aligned tree).
2. Tag + push (token-embedded remote URL, restore clean URL after).
3. `gh release create` with notes from a file.
4. Verify release page via `gh release view`.

## Nix `mainProgram` gotcha

The wheel ships no console script, so `mainProgram = "uvicorn"` resolves to
nothing in the package's own `bin/`. The NixOS module execs uvicorn from the
`passthru.env` runtime environment instead. When touching Nix packaging, keep
`mainProgram` only if a comment explains this — or drop it and document that
the module manages its own runtime.

## External-contributor PRs (merge path)

- Verify the PR's claims against master before approving: fetch the diff, test
  the specific behaviors the PR says it fixes, check CI status on the head ref.
- Merge single-logical-change contributions with `gh pr merge <n> --squash`.
  Squash keeps master readable; fine for fork PRs (no local branch to delete).
- After merging anything touching packaging/derivations, re-run the version sweep.
