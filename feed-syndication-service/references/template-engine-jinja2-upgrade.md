# FeedEcho Template Engine: Current State & Jinja2 Upgrade Design

## Current state (verified against v1.9.2, Aug 2026)

- Echo templates are **NOT Jinja2 today**. `template_engine.py` is a regex
  `{{ var }}` substituter with a hardcoded variable map (`render_template`,
  `available_variables`). Do not assume Jinja2 syntax works in a template
  until this upgrade ships.
- The `template` column exists on `echoes` and
  `render_template(echo["template"], item)` runs for **ALL destination types**
  in `scheduler.process_echo` (mastodon, email, bluesky). Email does NOT have
  separate templating; the UI form (`templates/echoes.html`) exposes the
  template textarea for every destination type. The template field is stored
  in row `data-template` attributes for inline editing.
- Supported variables: `title`, `link`, `summary`, `content`, `author`,
  `date`, `hashtags`, plus legacy colon forms `{{ date:iso }}` /
  `{{ date:short }}` (regex engine treats the colon as part of the var name).
- `{{ hashtags }}` strips non-alphanumerics and prefix-hashes ("C++ Programming"
  → `#CProgramming`); renders empty when no tags. Unknown vars render as empty
  string. Whitespace inside braces is tolerated.
- Item dict keys (from `feed_parser.py` `_parse_rss` / `_parse_json`):
  `id`, `title`, `link`, `summary`, `content`, `author`, `date`, `tags`,
  `image_url`, `raw`.
- Length limits are applied at dispatch, NOT in the engine:
  - Mastodon: `truncate(content, MASTODON_MAX_CHARS=500)` in `_send_mastodon`
    (hard cut + "…" via `feed_parser.truncate`, not word-aware).
  - Bluesky: 300 graphemes (`truncate_graphemes`).
  - Email instant: subject `truncate(title, 200)`; body is rendered content.
    Digest mode stores `rendered_content` in `digest_items`.
- Malformed template at render time → `_fail_post` "Template rendering failed"
  (gives up after retries). No syntax validation at form submit today.
- Tests: `tests/test_template_engine.py` (12 tests) — the upgrade must keep
  them green unchanged (empty-string unknown vars, colon dates, hashtags).
- `jinja2>=3.1.0` is already a dependency (app.py renders HTML pages with it),
  so the upgrade adds no new deps.

## Jinja2 upgrade design (presented Aug 2026, awaiting approval — NOT shipped)

- Swap the regex engine for a module-level `SandboxedEnvironment(autoescape=False)`
  (post text is plain text; sandbox blocks filesystem/import access).
  Keep the public API: `render_template(template, item)`, `available_variables()`.
- Context: existing flat vars + `date_iso`/`date_short` aliases + `feed_name`
  + the full `item` dict for power users (`{{ item.title }}`,
  `{{ item['tags'][0] }}`).
- **Backwards compat**: `:` is invalid in Jinja2 expressions — pre-normalize
  `{{ date:iso }}` → `{{ date_iso }}` and `{{ date:short }}` → `{{ date_short }}`
  with a regex pass before compilation. Without this, existing templates break.
- Scheduler: thread `feed_name` through `process_echo` as an optional kwarg
  (default `""`) so `{{ feed_name }}` works; check_feed already has it in scope.
- Form validation: compile the template in `add_echo`/`edit_echo`, return 400
  with Jinja2's error message on syntax errors — instant feedback instead of a
  gave_up row later.
- UI: extend the "Available template variables" details panel with Jinja2
  examples (conditionals, `truncate()`, `default()`) and the 500/300 limits note.
- Optional live preview: `POST /api/template/preview` (template + feed_id →
  render against the 3 most recent items, return rendered text). Recommended:
  without it, template editing is blind. JS Preview button under the textarea.
- Sandbox test to add: `{{ ''.__class__ }}` must be blocked.
- Version bump: 1.10.0 across the full inventory (pyproject.toml, app.py
  FastAPI version, flake.nix, nix/package.nix incl. fetchFromGitHub rev,
  nix/README.md) — see release-version-alignment.md for the sweep command.

## Pitfalls learned while scoping

- The brainstorm premise "email has templating, microblogs are auto-generated"
  was WRONG — all destinations share the same regex template. Verify code
  before pitching feature gaps.
- `truncate()` cuts mid-word and appends "…"; a template that renders a long
  URL at the end can lose the link after truncation. Worth a word-aware or
  link-preserving truncate if templates get long.
