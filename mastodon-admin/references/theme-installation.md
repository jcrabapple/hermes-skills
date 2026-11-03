# Installing Custom Mastodon Themes (Bird UI, Tangerine Neue, etc.)

The your-instance.example stack runs a custom image `localhost/mastodon-dmv:<version>` built from
`~dmv-community/` (Dockerfile + build steps). Bake themes into that image with
a rebuild; never mount edits into the running container.

## Workflow

1. **Read the theme repo's install instructions** for the exact source paths: Bird UI
   and Tangerine Neue each ship as `app/javascript/styles/themes/<name>.scss` plus shared
   variable files (e.g. `mastodon-bird-ui.variables.scss`) that must be copied too.
2. **Copy sources into the build context** (`app/javascript/styles/`), preserving the
   repo's variable-file layout — missing variable files fail the build, not the runtime.
3. **Add entries to `config/themes.yml`** (the file that controls what users can pick under
   Preferences → Appearance → Site theme).
4. **Compile the theme CSS** with the Vite build in the container image.
5. **Inject the compiled packs into the Vite manifest** (see pitfall 1 below).
6. **Restart the web container** and verify (see below).

## Pitfalls

1. **Compiled CSS alone is not enough — the manifest entry is mandatory.** Mastodon
   resolves a user's theme via `vite_stylesheet_tag("themes/<name>", type: :virtual)`,
   which looks the name up in `public/packs/.vite/manifest.json`. Serving
   `/packs/themes/*.css` directly does not prove the theme works; a missing manifest
   entry raises `MissingEntryError` and every page render 500s for any user holding that
   theme setting. Bake a build step (e.g. `register_theme_manifest.rb` run after copying
   the compiled theme packs) that injects a manifest entry per theme: file name + sha384
   integrity hash.
2. **List only themes in `themes.yml` that exist as source files.** The stock image only
   compiles the default (`application.scss`) — listing `mastodon-dark`, `mastodon-light`,
   or `contrast` in themes.yml without their source files 500s every page for every user
   whose stored preference names them, even though nobody selected the theme recently.
   (Users who migrated their old setting keep it until they change it; the fallback to
   `default` is silent, so also verify that no theme name in themes.yml is phantom.)
   The your-instance.example themes.yml is trimmed to the 10 themes that exist: `default` + 5
   Tangerine Neue + 4 Bird UI.
3. **Verify by a real signed-in page render per theme, not a CSS fetch.** Integration-test
   a logged-in session with each theme's stored setting and assert the page returns 200;
   a 500 during the test cycle also appears in the user-facing site, so batch the tests
   and watch `podman logs dmv-web` for 500s afterwards. The manager's own account is the
   natural test subject — restore its `theme` setting afterwards.
4. **Mastodon stores per-user theme in `users.settings` JSON.** When editing it directly
   via SQL, beware JSON double-encoding: write once, re-read the parsed value to confirm
   the structure is intact, and revert immediately if the write mangled the JSON.
5. **After a rebuild with new pack hashes, purge the CDN cache — SRI makes stale copies fatal.**
   Every theme/manifest entry carries a `sha384` integrity hash; if Cloudflare (or a browser)
   still serves the previous build's `packs/*.js`/CSS, the SRI check fails in the user's
   browser and the page renders blank — while browsers with a cold cache (mobile, private
   windows) work fine, so it looks like a per-device bug. Verify the served file actually
   matches the manifest (`curl -s https://<domain>/packs/<file>.js | openssl dgst -sha384
   -binary | openssl base64 -A` vs the integrity attribute) before blaming the build; if
   they match server-side, the mismatch is cache and the fix is a Cloudflare cache purge
   (zone API, purge everything) plus telling affected users to hard-reload. Order the
   rebuild workflow: bake image → restart web → verify manifest/served hashes → purge CDN
   cache → smoke-test a real page render.
