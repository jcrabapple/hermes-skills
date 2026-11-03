# Customizing the your-instance.example Mastodon image (themes, source patches)

Site customizations are BAKED into the custom image (`localhost/mastodon-dmv:<version>`),
never mounted or hand-edited in a running container. Bump the version tag on every change.

## Installing a third-party theme (order matters)

1. Clone the theme repo; copy its SCSS packs into
   `app/javascript/styles/<theme-name>.scss` (plus partials/directories it expects)
   inside the image build context.
2. Register every theme name in `config/themes.yml`. **Pitfall:** themes.yml is the
   source of truth for what Mastodon will try to render — listing a name whose SCSS
   source does not exist in the image (e.g. stock `mastodon-dark`, which has no source
   file; the stock image only compiles `application.scss`) makes the LAYOUT RENDER FAIL
   for every user whose stored preference matches that name. Users migrated from an old
   server carry old theme names in their settings; either ship the source for every
   name you list, or omit the name so the setting silently falls back to `default`.
3. Compile: `yarn build:production` in the container (or the image build step), then
   verify `public/packs/themes/*.css` exist.
4. **Register the compiled packs in `public/packs/.vite/manifest.json`.** Mastodon
   resolves a user theme through `vite_stylesheet_tag("themes/<name>", type: :virtual),
   which looks the name up in the Vite manifest — a CSS file on disk WITHOUT a manifest
   entry still throws `MissingEntryError` and 500s the page for that user. Inject an
   entry (`themes/<name>` → file + `integrity` sha384) for each theme in the Dockerfile
   after copying the packs; the stock image's manifest only contains `default`.
5. Rebuild the image, recreate the web container, clear Rails cache.

## Testing a theme change

- Verify a real signed-in render per theme with an integration session inside the web
  container — a plain `curl` of the CSS file proves nothing about the layout render.
- **Pitfall:** `user.settings` is a `UserSettings` wrapper, not a plain hash. Read and
  write through the wrapper (`u.settings["theme"] = ...; u.save!`), and never assign a
  raw JSON string to the `settings` attribute — a double-encoded string breaks every
  `UserSettings#[]` lookup with `no implicit conversion of Symbol into Integer`.
- Cycle themes by temporarily setting the admin user's preference, clearing Rails cache
  between each, and restoring it at the end. Expect transient 500s during the cycle —
  distinguish them from real breakage by timestamping.
- After changing ANY user's theme preference, `Rails.cache.clear` — the render caches
  the resolved stylesheet path.

## Baking source patches (established pattern)

Source exact files verbatim from the live install (via the dmv peer, not by hand),
copy into the build context, and document the patch in the Dockerfile. Known patches:
status-length validator override, compose maxChars, chewy ES-8 fix, production
`config/sidekiq.yml`. New theme manifest injection follows the same pattern
(`register_theme_manifest.rb` build step).
