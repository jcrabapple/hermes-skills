# AI Alt Text feature (DMV.Community)

Class-level notes for implementing and maintaining the user-initiated AI alt-text generation feature, added on Mastodon v4.7.4. Full implementation plan: `~/.hermes/plans/2026-10-29_155917-dmv-ai-alt-text.md`. Test provenance: an uncommitted v4.6.5 diff at `~/projects/mastodon-test-src`.

## Architecture (what the feature is)

- Synchronous, user-clicked generation: `POST /api/v1/media/:id/generate_alt_text` (member action, `write:media` scope) calls `GenerateAltTextService`, returns `{ text }` to the alt-text modal. Text is NOT persisted until the user's normal Done action saves it.
- Admin settings keys are non-secret only: `alt_text_ai_enabled`, `alt_text_ai_model`, `alt_text_ai_base_url`. The API key lives ONLY in an env file (`~/dmv-community/config/alt-text.env`, mode 0600) bound to the web unit via an extra `--env-file`; never in Rails settings, never serialized to initial state.
- Throttle: dedicated Rack::Attack rule, 10 per account per 30 min, keyed by `authenticated_user_id`, matching only the generation POST path. Do NOT add Mastodon's `override_rate_limit_headers` for a custom family — `RateLimiter::FAMILIES` only has fixed families, so an unknown family raises NoMethodError in the header `ensure` block on every request; the default `Api::RateLimitHeaders` concern already surfaces Rack::Attack throttling.
- OpenRouter endpoint: request `provider: { order: ['Crusoe', 'Cloudflare'], allow_fallbacks: true }` (green-inference routing); omit `provider` for other OpenAI-compatible endpoints.

## Porting rules (test version -> production)

- Never trust the test instance's code shape on a newer tag. The test diff targeted v4.6.5; port the prompt/request shape, not the files, into a feature branch based on the exact target tag.
- Read attachments via Paperclip's `media.file.copy_to_local_file(:original, path)` inside a block-scoped Tempfile. The test code read `file.path`, which is only valid for filesystem storage; DMV uses DigitalOcean Spaces (S3), where that is a URL, not a local path. Reject `file.path`-based implementations in review.
- Build the outbound call with Mastodon's `Request` class (not raw HTTP) so private-address checks, bounded timeouts, and `body_with_limit` apply. Call `Request#perform` WITH a block and consume the bounded body inside it — a blockless call returns no usable response and closes the connection, so any later `body_with_limit` hits nil.
- Accept only `choices[0].message.content`; never use `reasoning_content` as output. Omit reasoning fields by default for ordinary vision models (some providers 400 on unsupported reasoning fields); send `reasoning: { effort: 'none', exclude: true }` only after the selected concrete model's metadata confirms support. Never send the legacy top-level `reasoning_effort: 'none'` or `reasoning.max_tokens: 0`. No automatic retry — the button click is the retry.
- Return generic errors only: 502 provider failure, 504 timeout, 503 unconfigured, 422 non-image/unfinished. `Cache-Control: no-store`. Log status/timing metadata only — never secrets, image bytes, generated text, or raw provider bodies.

## Asset/build rules

- AI frontend changes require a real Vite build from patched source. Do not patch feature logic into minified compose bundles with sed — that pattern only survives for tiny single-line overrides and breaks under upgrades.
- The Docker build applies the feature as a unified diff (`git apply --check` first) exported from the feature branch: `git diff --binary <tag>..HEAD > patches/ai-alt-text/<tag>.patch`. A stale patch failing `--check` must STOP the build, not be force-applied. Record tag, feature SHA, patch SHA-256 in `patches/ai-alt-text/README.md`.
- Apply the full patch independently in every Docker stage that needs it (builder and final runtime). The Mastodon base image contains neither git nor patch — each stage must install git in one layer (apt install, `git apply --check`, `git apply`, then `apt-get purge -y git && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*`) before further compilation.
- Keep upstream's default `config/themes.yml` during the Vite build; copy the custom `themes.yml` only AFTER `yarn build:production`, or Vite's theme plugin collides with `register_theme_manifest.rb`. Preserve the theme manifest registration and run it after copying new packs; verify with the byte-hash/SRI checks in SKILL.md.

## Deployment & upgrade

- Deploy web-only, disabled by default: new image tag `localhost/mastodon-dmv:vX.Y.Z-altN` alongside the retained previous tag; restart only dmv-web; enable in admin settings after verification and privacy-policy disclosure (the feature sends the selected image to the configured AI provider).
- Pre-deployment staging must be FULLY isolated from production: separate staging network, staging PostgreSQL database, staging Redis, a dedicated test Spaces bucket with nonproduction credentials, and Puma bound to a free loopback port via `podman run --rm -d --name dmv-alt-preflight -p 127.0.0.1:<port>:3000 --env-file config/<staging>.env`. Never load `.env.production` for mutating tests, never join `dmv-net`/`dmv-internal`, and clean up test media records, bucket objects, network, and env file afterward. Public/Cloudflare checks (byte-hash vs Vite manifest, browser with SRI, end-to-end posting) are POST-deployment Task-8 checks — before the production release the old image still serves the public domain, so public verification would test the wrong image. Verify pre-deploy assets only inside the built image and via loopback.
- Rollback = disable setting (stops new requests), retag/restore unit to previous image, restart web. No DB restore needed; the added settings rows are harmless to the old image.
- Upgrades: cherry-pick reviewed feature commits onto the new tag's branch, rerun all suites, re-export the patch, rebuild with `--check` as the gate. Never copy whole old files onto a newer tag.
