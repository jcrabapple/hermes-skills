# Publishing a private project as public open source

Procedure for turning an existing private repo (or a repo with no remote at all) into a
public GitHub repo. The push is the irreversible step: audit first, publish last.

## Order of operations

1. **Ask Jason the two decisions that change the work**: repo structure (does the web
   client stay in the gateway repo or split out?) and anything he wants kept private
   beyond code (docs, plans). Do not guess the boundary between feature and private.
2. **Audit every commit, not just the working tree.** `git log -p --all | grep -iE
   '(api[_-]?key|token|secret|password|BEGIN.*PRIVATE)'` plus targeted greps for known
   secret filenames (`key.properties`, `keystore*`, `google-services.json`, `.env`,
   `*.pem`). Working-tree cleanliness proves nothing about history.
3. **Scrub host-specific identity from code and docs**: personal paths, tunnel
   hostnames, usernames, contact emails baked in as defaults (e.g. a VAPID subject
   email). The rule: any value a stranger should not learn must come from gitignored
   env/config with a placeholder default in code. Move Jason's real values into the
   gitignored file and restart the affected service so the live process uses it.
4. **Add what a stranger needs**: dependency declaration (`requirements.txt`,
   `pubspec.lock` is fine to commit), `LICENSE` (MIT per Jason's preference), a
   public-audience README (setup, env vars, run commands — not project history), and
   `NOTICE.md` when the name overlaps an upstream project ("not affiliated with").
5. **Attribute vendored third-party files** under a `vendor/`-style path with the
   upstream license in a neighboring file or notice block. This applies to vendored
   runtime assets, not just libraries.
6. **Add CI before pushing public**: python test loop, JS typecheck+tests+build,
   language-appropriate build job for mobile. See pitfall below before trusting it.
7. **Publish**: create the repo, add the SSH remote (`git@github.com:jcrabapple/<name>.git`), push, confirm both jobs green with a fresh `gh run list`. `gh repo edit --visibility public` requires `--accept-visibility-change-consequences`; including it avoids a failed command at the irreversible step.
8. **Verify from the outside**: `curl -s -o /dev/null -w '%{http_code}'
   https://raw.githubusercontent.com/<owner>/<repo>/main/<sensitive-path>` must be
   404 for every gitignored secret path, the public README must render, AND an old
   pre-scrub commit's sensitive path must 404 too — force-pushes can leave old
   commits reachable, so verify the sensitive content is gone by commit, not just
   from HEAD. Also curl-sweep every external URL in README/notices before publishing.
9. **If internal docs or screenshots are baked into history, publish scrubbed
   history to a fresh repo and keep the original private.** Rewriting the live repo's
   history is error-prone and GitHub may retain old commits anyway. Build the scrubbed
   branch (e.g. `git worktree` from the pre-feature base, re-apply only public files),
   run a full clean-clone test with no local config before pushing, and preserve the
   original as a private archive repo plus a local backup branch.

## Pitfalls

- **README screenshots leak through the data, not the code.** Generate them from a
  fake-data fixture shipped in the repo (e.g. `tools/demo_home.py`), stored under a
  neutral path like `/tmp/<project>-demo`: UIs that print file paths will otherwise
  show `/home/<user>/...`. Vision-check each image for paths, names and hostnames
  before committing, and `magick mogrify -strip` them.
- **Fresh single-commit history is the cheap scrub for small projects.** Keep the old
  history on a local `private-history` branch, `git checkout --orphan public`, commit
  the scrubbed tree, rename it to `main`, push. Verify an old commit hash 404s on
  raw.githubusercontent.com after the push.
- **Restructuring for packaging (moving `static/`, renaming the entry point) breaks a
  live service that runs from the same working tree.** It serves files from disk, so
  update its unit and restart in the same step as the move.

- **Audit tracked review/plan/agent docs at history level, not just working tree.
  Internal docs and screenshots committed early are in every later commit that
  touched them; the working tree can be clean while history is not.** A `gitleaks`
  scan plus targeted greps of `git log --all --diff-filter=A --name-only` for doc and
  image paths catches what secret-scanning misses.
- **Simulate a fresh runner locally before trusting CI.** Run the full test loop with
  the conditions CI will have: no `PYTHONPATH`, no personal runtime state (point
  runtime dirs at nonexistent paths), plain `python tests/x.py` per file. A suite that
  only passes on the dev machine fails public CI on the first run — and the failure is
  visible to everyone. Prefer fixing the test (self-contained `sys.path` insert, temp
  fixture for runtime state) over adding env vars to CI; the crutch hides the same
  bug locally forever.
- **A test that reads host state (a registry dir, a socket, a config file) must point
  the dependency at a temp fixture it creates itself.** A round that legitimately
  skips absent state does not exercise the counter/assertion — build the fixture so
  the code path under test actually runs on any machine.
- **Update the gitignore in the same commit as the feature that creates the file** —
  applies doubly once the repo is public: the secret is exposed from the first push.
- **A failing run stays in public history.** Fix-forward is fine, but verify the fix
  run is green before declaring the repo healthy.
- **Android CI on current GitHub runners:** `android-actions/setup-android@v3`
  defaults to installing `tools platform-tools`; the obsolete `tools` package
  now fails. Set `packages` explicitly to `platform-tools` plus the required
  platform/build-tools versions. Do not assume a bare `sdkmanager` is already
  on PATH. If Gradle's post-job cache save stalls, set `cache-disabled: true`
  on `gradle/actions/setup-gradle@v4` so a successful build can finish cleanly.
