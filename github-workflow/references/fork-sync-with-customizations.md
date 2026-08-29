# Fork Sync with Customizations — Real Example

## Example: CSS Theme Fork (mastodon-bird-ui-catppuccin-mocha)

Source: https://github.com/jcrabapple/mastodon-bird-ui-catppuccin-mocha
Upstream: https://github.com/rollecode/mastodon-bird-ui

The fork carries Catppuccin Mocha color overrides on top of the BirdUI CSS framework.

### Divergence Assessment

Before merging:

```bash
# Set up upstream remote
git remote add upstream https://github.com/rollecode/mastodon-bird-ui.git
git fetch upstream

# Fork's custom commits (24 commits): CSS color changes, README rewrite
git log --oneline upstream/main..HEAD

# Upstream new commits (50+): Mastodon 4.5.0 support, Quote Posts, accessibility fixes
git log --oneline HEAD..upstream/main

# Full diff: 9 files changed, 3288 insertions(+), 1022 deletions(-)
git diff upstream/main --stat
```

### Merge Result

| File | Conflict | Resolution |
|------|----------|------------|
| `layout-single-column.css` | **Auto-merged silently** (no conflict markers) but Catppuccin colors DROPPED | Manually re-applied Catppuccin palette from multi-column reference |
| `layout-multiple-columns.css` | 4 conflicts | Kept Catppuccin colors (ours), took upstream structural additions (high contrast theme, star animation) |
| `README.md` | 3 conflicts | Kept fork intro + install instructions (ours), took upstream's updating instructions section (theirs) |
| `.gitignore`, `.stylelintrc`, `package.json`, `CHANGELOG.md` | Auto-merged clean | Accepted upstream's versions |

### The Auto-Merge Trap

The file `layout-single-column.css` auto-merged with zero conflict markers. Git saw both sides changed the same CSS `:root` block and resolved by taking upstream's values for the color variables. The Catppuccin palette was entirely replaced with upstream's default Twitter-inspired colors. There was no warning.

**Fix**: The Catppuccin color variables needed to be re-applied. The approach was to copy the color variable block from `layout-multiple-columns.css` (where a merge conflict forced manual resolution, ensuring the correct values were kept) and paste it into the single-column file.

### Conflict Pattern: CSS Theme Colors

When resolving CSS themes with custom colors:

- **Brand colors** (`--color-brand-twitter-*`, `--color-brand-mastodon-*`): Always keep yours
- **Color variables** (`--color-bg`, `--color-fg`, `--color-accent`, etc.): Always keep yours  
- **Special colors** (`--color-verified`, `--color-destructive`, `--peach`): Always keep yours
- **Upstream structural additions** (new theme sections, new animation classes): Always take theirs — these are new features you want
- **Formatting changes** (multi-line to single-line CSS, stylelint comments): Preference-sensitive; ours was fine

---

## Example 2: Forked Open-Source Web App with Node Build Pipeline (searxng-ai)

Source: https://github.com/jcrabapple/searxng-ai  
Upstream: https://github.com/searxng/searxng

This fork adds an AI "Quick Summary" feature on top of SearXNG: backend Python module, frontend TypeScript plugin, Jinja2 templates, and translation strings. The upstream is a fast-moving metasearch engine with frequent Dependabot and translation updates that regenerate built static assets.

### Divergence Assessment

```bash
# Add and fetch upstream
git remote get-url upstream 2>/dev/null || git remote add upstream https://github.com/searxng/searxng.git
git fetch upstream

# What we added vs upstream
git log --oneline upstream/master..HEAD          # our custom commits
git log --oneline HEAD..upstream/master          # upstream new commits
git diff upstream/master...master --name-only    # files we changed
```

### Merge Execution

```bash
# Create backup branch before merge
git branch backup-master-pre-upstream-merge

# Merge upstream
git merge upstream/master --no-edit
```

### Conflicts and Resolution

| File | Conflict | Resolution |
|------|----------|------------|
| `searx/static/themes/simple/sxng-core.min.js` | Binary/minified conflict | `git checkout --theirs` (accept upstream built file) |
| `searx/static/themes/simple/sxng-core.min.js.map` | Binary/minified conflict | `git checkout --theirs` |
| `searx/static/themes/simple/sxng-ltr.min.css` | Binary/minified conflict | `git checkout --theirs` |
| `searx/static/themes/simple/sxng-rtl.min.css` | Binary/minified conflict | `git checkout --theirs` |
| `searx/translations/en/LC_MESSAGES/messages.po` | Upstream added new strings; fork added Quick Summary translation entries | Kept **both** sets of `msgid`/`msgstr` blocks — translation files accumulate rather than replace |
| `searx/templates/simple/base.html` | Upstream added `<link rel="manifest">`; fork added an inline `<script>` for custom prompt localStorage | Kept **both** — manifest link + custom script (order: manifest first, then script) |
| `searx/templates/simple/preferences.html` | Auto-merged clean (fork added include line) | Accepted default merge |

After resolving, built static assets were **rebuilt from source** rather than preserving the conflict-resolved minified files:

```bash
cd client/simple
npm install
npm run build        # Vite build → updates searx/static/themes/simple/...
```

### Pitfalls

1. **Never manually merge minified JS/CSS.** Treat built artifacts as disposable: resolve with `--theirs`, then rebuild. Committing half-merged minified files will break the app in production.

2. **Translation files (.po) are additive.** Both sides can safely add new `msgid` blocks. Remove only the Git conflict markers; keep both sides' strings.

3. **Project-specific build scripts may auto-install toolchains.** SearXNG's `./manage themes.simple` internally installs NVM and node. If a system node is already available, `cd client/simple && npm install && npm run build` directly often works and is faster.

4. **Pushing 250+ commits over HTTPS may timeout.** If `git push origin master` hangs after a large upstream merge, switch to SSH:
   ```bash
   git remote set-url origin git@github.com:OWNER/REPO.git
   git push origin master
   ```
   (Ensure `ssh -T git@github.com` works first.)

### What Divergence Survived the Merge

All AI Quick Summary additions survived:
- Python backend (`searx/quick_summary.py`)
- Template includes (`searx/templates/simple/elements/quick_summary.html`, `preferences/quick_summary.html`)
- Router/TS client plugin (`client/simple/src/js/plugin/QuickSummary.ts`)
- Preferences wiring (`searx/preferences.py`, `searx/settings_defaults.py`)
- Web endpoint (`searx/webapp.py`)
- Custom CSS rules (`client/simple/src/less/search.less` → rebuilt into minified CSS)

### Post-Merge Fix Applied

The AI summary originally required an API key unconditionally. After merge, this was relaxed so local self-hosted models (Ollama on `localhost`) work without an API key:

```python
# Before
if not api_config.get('api_key'):
    return {'error': 'API key not configured', ...}

# After
if not api_config.get('api_key') and not api_config.get('api_base_url', '').startswith(('http://localhost', 'http://127.0.0.1')):
    return {'error': 'API key not configured', ...}
```

Also skip the `Authorization` header entirely when no key is provided, matching OpenAI-compatible local servers that reject bearer tokens.

---

## General Rules for Fork Sync with Customizations

| Situation | Rule |
|-----------|------|
| **Minified/built assets** (`.min.js`, `.min.css`, source maps) | Resolve with `--theirs`, then rebuild from source. Never manually edit minified files. |
| **Translation files** (`.po`, `.pot`) | Keep both sides' strings. Remove conflict markers only. |
| **Config/settings schemas** | Keep upstream's base schema + re-add custom keys so new upstream settings are preserved. |
| **Template includes** (`{% include %}` files) | If both sides changed the parent template, keep both include statements or merge the include blocks. |
| **Backend routes/endpoints** | Merge cleanly by placing custom routes after upstream routes unless order matters. |
| **Auto-merged "silent" conflicts** (same block changed by both, git picks one without markers) | Always audit auto-merged files in the diff before committing. Run tests or build to verify. |

## Fork-and-Extend: Adding a Feature on Top of a Forked Codebase


### Workflow

1. **Clone the source with the branch you want to extend.** Use a non-shallow clone if you plan to push to a fresh remote (see pitfall below).
   ```bash
   git clone --branch rewrite https://github.com/upstream/project.git myfork
   cd myfork
   ```

2. **Create the empty fork repo on GitHub first**, then add it as `origin` and rename the existing remote to `upstream`:
   ```bash
   gh repo create OWNER/myfork --public --description "..."
   git remote rename origin upstream
   git remote add origin git@github.com:OWNER/myfork.git
   ```

3. **Push the initial main branch.** If the clone was `--depth 1`, see the unshallow pitfall below — the first push will fail with `fatal: did not receive expected object`.

4. **Do the rebrand as ONE atomic commit.** A clean rebrand commit makes it trivial to audit the change set, easy to revert if something breaks, and easy to rebase later. Don't sprinkle rebrand edits across multiple commits.

5. **Verify the rebrand builds and the app runs** against a real instance of the upstream system (for a server app, a real Mastodon/Nextcloud/etc. instance; for a library, its test suite). Only after this passes, start the feature work.

6. **Now add the feature** as a separate series of commits on top of the rebrand. Each feature commit ideally builds independently.

### What Goes in a Rebrand Commit (Android Client Example)


| Surface | What changes | Why it matters |
|---|---|---|
| `app/build.gradle` | `applicationId`, `archivesBaseName`, `versionCode`, `versionName`, all `manifestPlaceholders` (OAuth scheme prefixes), per-buildType OAuth schemes (debug/nightly) | The unique install identifier; OAuth callback must not collide with upstream if installed alongside |
| OAuth client metadata (`CreateOAuthApp` or equivalent) | `clientName`, `website` URL | The name servers see when the app authenticates; the link in profile → connected apps |
| User-agent / library identification string (`AccountSessionManager` or equivalent) | The library identifier sent in API requests | Helps server admins identify your fork in logs |
| Self-updater (e.g. `GithubSelfUpdaterImpl`) | Update-check URL, expected APK filename | **CRITICAL — see pitfall below** |
| All `values*/strings_<repo>.xml` (one per locale) | Repo URL, username, translation URLs | Bulk-editable with `sed`, don't manually edit 50+ files |
| `README.md` | Branding, badges, store links, credits | New users will see this first |


### Pitfalls

1. **Self-updater footgun — most critical rebrand miss.** A fork that includes a self-updater (auto-update check, GitHub release polling, etc.) MUST be re-pointed to the fork's own releases endpoint during rebrand. If missed, users of the fork get offered the upstream project's releases — a serious wrong-update-channel bug that can install the upstream app on top of your fork and silently break your customizations. Search for strings like `repos/upstream-org/upstream-repo/releases` and the expected APK filename (`upstream-repo.apk` → `myfork.apk`). Don't ship a rebrand without fixing the updater.

2. **`--depth 1` clones fail to push to a fresh GitHub repo.** GitHub initializes the repo with hooks that index-pack against objects the shallow clone's pack doesn't include. The error is `fatal: did not receive expected object <sha>` even though the local repo looks fine. Fix once at the start:
   ```bash
   git fetch --unshallow upstream
   ```
   Then push works. Alternatively, do the initial clone without `--depth 1` (slower, but avoids the trap).


4. **Locale-string resources are bulk-editable.** Forks with 50+ `values*/strings_<prefix>.xml` files look intimidating, but during the rebrand phase a single `sed` over the whole `res/` tree handles the URL/name replacements:
   ```bash
   find app/src/main/res -name 'strings_<prefix>.xml' -exec sed -i \
     's|https://github.com/upstream-org/upstream-repo|https://github.com/OWNER/myfork|g;
      s|@upstream-handle|@myfork-handle|g;
      s|translate.codeberg.org/widgets/upstream|translate.codeberg.org/widgets/myfork|g' {} +
   ```
   For strings added *by your fork* in feature work, create a new `strings_myfork.xml` per locale so translators can target fork additions separately from upstream.
