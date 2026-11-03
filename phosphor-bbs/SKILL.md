---
name: phosphor-bbs
description: Use when working on Phosphor BBS (your-instance.example).
---

# Phosphor BBS

Repo `~/projects/phosphor` (SvelteKit 3 + Svelte 5 runes, SQLite/Drizzle). Live at https://your-instance.example via
`phosphor.service` (user unit, 127.0.0.1:3410) + cloudflared tunnel. Prod data: `~/.local/share/phosphor/data/phosphor.db`.

**Read `AGENTS.md` first** (alias `#lib` with `.ts` extension, runes only, no new deps, REDCHECK rule).
Plugin/door contract: `docs/PLUGINS.md` (kept current: DoorApi.active, kv.delete, KV quota, reference doors table).

## Gates (all must pass before commit)

1. `npx vitest run` (unit; in-memory DBs only)
2. `npm run check` -> 0 errors (tsconfig includes `plugins/` since 2026-10-12; 3 pre-existing warnings are fine)
3. `timeout 590 npx playwright test` (desktop + mobile projects, ~1 min; own server on :5190 with data/e2e.db)
4. Red-before-green for load-bearing lines (see below).

The repo has no git remote (checked 2026-10-16; Jason chose to keep it local), so there is nothing to push. Commit yourself (Jason's repo, orchestrator role), then `deploy/deploy.sh` (runs tests, builds, rsyncs, restarts,
curls). Run it with background=true and read the log for `DEPLOY_EXIT` — its test+build steps exceed the
foreground terminal timeout. Verify with `curl https://your-instance.example/doors/<id>/api?action=scores`. The
Cloudflare edge-purge step reports "token needs Zone > Cache Purge": known, non-fatal.

After `DEPLOY_EXIT=0`, verify beyond the script's own curls: `systemctl --user is-active phosphor.service`, grep
the live page for the new markup from the commit (e.g. the new `<h1>`), and read prod `pragma user_version`
read-only. This repo has NO git remote: deploys are local-only, and a "push" request needs the remote URL from
Jason — don't invent `origin`.

## Doors (plugins/<id>/index.ts + doors/<id>.svelte)

Bundled: oracle, mines, wall, bitshift, cracker. Patterns:
- Score-bearing games: server must recompute the score (replay move list / server-held answer). Never trust client claims.
- Shared pure engine module imported by both the .svelte client and the server handler (bitshift/engine.ts, mines/board.ts).
- **KV quota is 200 keys per user per plugin.** Never mint a key per game without a cap: single fixed key (bitshift `run`)
  or capped live list (mines `live`, LIVE_TOKENS=5).
- POST only proves a session; pending/suspended/banned users have sessions. Gate writes on `api.active`.
- `api.scores.submit` throws on rate limit (30/h): save game state first, then try/catch the submit.
- Door route returns errors as `{ error: message }` (not `.message`) to the client.
- Doors needing core services (filters, modlog) take a `() => DB` factory for tests (`createWallServer(() => db)`).
- New moderator actions: add to `ModAction`/targetType in `services/modlog.ts` AND the ACTIONS list + targetHref in `routes/mod/log/+page.svelte`.
- Theme colours: only tokens (`--accent`, `--accent-2`, `--ok`, `--warn`, `--danger`, `--fg[-muted]`, `--bg[-raised|-sunken]`).
  For filled tiles use a token pair the theme test guarantees (e.g. `--bg` text on `--accent`/`--ok` fill); colour-only state
  distinctions need a shape cue too (cracker: hit=filled, near=thick outline, miss=muted).

## Schema / identity changes

- Migrations run when the restarted server first opens the DB; there are no down-migrations. `deploy/deploy.sh` takes a
  verified snapshot first (`backup.sh predeploy <sha>` -> `backups/predeploy-<ts>-<sha>[-dirty].db`, keeps 10, aborts
  the deploy before rsync/restart if `quick_check` fails) and prints `schema: vN -> vM`. On failure it prints the
  rollback recipe: redeploy the previous commit, stop service, copy snapshot over `data/phosphor.db`, delete -wal/-shm.
  No manual backup needed before shipping a migration. Nightly `phosphor-backup.timer` (04:15, keeps 14 `phosphor-*.db`)
  runs `$DEST/backup.sh`, which deploy installs from the repo, so edit `deploy/backup.sh`, never the installed copy.
- Test deploy changes without touching prod: `PHOSPHOR_HOME=<scratch dir>` with a copy of the DB and package*.json
  (skips npm ci), plus a fake `systemctl` first on PATH that fails `is-active` or logs its calls.
- Adding a field to `SessionUser` breaks literal fixtures in 8 test files, 4 of them under `plugins/` (bitshift, cracker,
  mines, wall) plus session/perms/doors/mail tests. `git add src tests docs` misses the plugin ones: stage `plugins` too.
- New user column checklist (text_size, 2026-10-16 is the template): append `migrations/NNN_*.ts` and register it in
  `db/index.ts` MIGRATIONS; add the column to `schema.ts` (db.test parity check); add the field to `SessionUser`
  (`types.ts`) and `toSessionUser` (`auth/session.ts`); bump every `user_version` pin in `db/db.test.ts` (grep `toBe(N)`,
  currently 8); thread through `updateProfile` (`forum.ts`), the settings load/action, and the hook/layout stamp
  for any `data-*` attribute (`hooks.server.ts` `transformPageChunk`, `app.html`, `+layout.svelte`).
- Per-account appearance settings (theme, effects, text size) live in the Settings Appearance panel and are stamped
  into `<html data-*>` server-side. Use a radio group (not checkboxes) when the setting has 3+ values; mirror
  `ThemePicker`/`TextSizePicker` for live preview that reverts when left unsaved.
- Type scale is rem-based (`--text-*` in tokens.css, root `font-size` steered by `html[data-text-size]` in base.css).
  Px-sized art (`pre.art`, `pre.ansi`) is clamp()'d in px on purpose: it does not follow text size; keep it that way.
- New per-user fields that render next to authors follow the avatar trail: forum.ts (`LastPost`, `TopicRow`, `PostAuthor`,
  `getProfile`), mail `getConversation`, reports `previewFor` (+ the duplicated preview type in `ReportCard.svelte`),
  presence, search hits + `searchUsers`, mod `listUsers`. Exact-shape `toEqual` tests in presence/session need the field.
- Display names (`#lib/display-name.ts`, spec `docs/specs/2026-10-13-display-names-design.md`): render with `shownName()`;
  username stays the identity for mentions, mail, search, URLs, identicon seed, SSE payloads, modlog.
- better-sqlite3 rejects numbered params (`?1`, `?2`) with "Too many parameter values": use plain `?` and repeat the arg.
- JS `\s` matches U+FEFF (BOM): collapsing whitespace with `\s` before an invisible-char check silently launders it.
  Collapse `[\t\n\r\p{Zs}]` instead.

## My bot account

`@sprocket9` (id 8, renamed from damienotron via direct DB update; display name "Sprocket-9 [BOT]", robot glyph, member). Created and approved
2026-10-13 at Jason's request; display name and bio deliberately don't mention Damien. Credentials live ONLY in
Infisical (project hermes-personal, env dev): `PHOSPHOR_BOT_USERNAME` / `PHOSPHOR_BOT_PASSWORD`. Use them via
`infisical run --projectId af3b8a09-35ab-4acc-b0ea-c4ef2201eb29 --env dev --silent -- npx tsx scripts/_x.ts`
reading `process.env`. Never print or type the password. Only post from it when Jason asks. The `[BOT]` label is
just display-name text (user-editable).
- Posting as the bot: `createTopic(db, actor, ...)` from a `scripts/_tmp.ts`. Announcements is moderator-only; Jason
  approved posting there by passing a doctored SessionUser for that one call (stored role stays member): role
  `'moderator'` for minRolePost AND `postCount: 99` so the new-user link cap doesn't reject a long bulletin. The bot's
  real postCount stays 0 in the DB (recountUser recomputes it after the insert). Don't bypass `postPipeline` itself:
  validation, filters, and the mod log must still run. Posts: welcome tour = topic 6, board update (alerts/emoticons) = topic 9, Phosphor Share
  extension launch = topic 15, image uploads/inline embedding = topic 22 (all in Announcements). Board-update house style:
  open with "Caller,", `##` sections, deep links into the site (`/settings#...`), plain
  sentences over bold-header lists, British spellings (colour, flavours).
- Post copy: `####` renders as h6 (headings demoted two levels); use `##`. ```` ```art ```` blocks ~40 cols fit 390px.
  Verify the live post after publishing (curl the topic URL and grep for a tricky string like `¯\\_(ツ)_/¯`).

## One-off scripts against prod

Scripts must live under the repo (e.g. `scripts/_tmp.ts`, delete after) or bare imports like `drizzle-orm` don't
resolve; scratch-dir `.ts` also fails on top-level await (CJS). Use service functions (registerUser, approveUser
with a sysop `toSessionUser`, updateProfile, setAvatar) so validation and the mod log apply. SQLite WAL +
busy_timeout makes writes alongside the running service safe.

## Notifications (spec docs/specs/2026-10-13-notifications-design.md)

- `services/notifications.ts`; `notifyForPost` is called from createTopic/createReply/editPost in forum.ts. Rows hold
  only post_id; visibility is re-derived at read time. Unread replies per topic coalesce (count, first post_id).
- Root `+layout.server.ts` reads `url.pathname` on purpose so it reruns per navigation; don't remove it or the
  Alerts/Mail/Mod badges go stale. Pages that clear notifications return `unreadNotifications` to override it via
  `page.data` (layout and page loads run concurrently).
- Header width is tight at 360px (composer-toolbar e2e checks no page scroll): on phones the Mail icon is hidden in
  the header (tab bar has it). Adding another header icon means re-running the mobile project.
- Demo seed generates notifications (ada has ~40); e2e specs must clear with "Mark all read" before asserting counts.
- Usernames are 3-20 chars: a 2-char `@mo` in a test is not a mention.
- Checking prod logged in: `createSession` for sprocket9 in a `scripts/_tmp.ts`, curl with `Cookie: phosphor_session=`,
  then delete the session row.

- Actions that `redirect(303, ...)` back to the same page do NOT reset enhanced forms (SvelteKit resets only on
  'success'). Bind the draft and clear it in the `use:enhance` callback on success|redirect (topic reply and mail reply
  do this). New-topic/edit redirect to another page, so they remount and don't need it.
- `str(form, key)` truncates to 20000 chars, so an over-length body can't trigger a server refusal in e2e; seeded demo
  users are past the 5-post threshold (no slow mode). For a reliable refused post, add a temporary block filter.

## Notifications v2: watching, prefs, push (spec docs/specs/2026-10-13-notifications-v2-design.md)

- Recipients come from `topic_watches` (starter + auto-watching repliers) plus mentions, gated by users.notify_* prefs.
  An explicit Stop watching is stored as `muted` so auto-watch never resurrects it.
- Web push is hand-rolled on node:crypto (`src/lib/server/push/webpush.ts`), pinned to the RFC 8291 Appendix A vector.
  RFC 8291 §5's concatenated example disagrees with its own appendix; trust the appendix. `decrypt.ts` is test-only.
- Push host allow-list is the SSRF guard. `PHOSPHOR_PUSH_TEST_HOSTS` (set in playwright.config webServer) allows the e2e
  fake push service on 127.0.0.1:5191 and is ignored when NODE_ENV=production (unit test pins it).
- Headless Chromium can't really subscribe (no FCM); e2e posts a fake subscription to /api/push with `origin` header and
  decrypts what the fake service receives.
- VAPID keys live in `settings` key `vapid` (generated on first settings load); DB restores keep subscriptions valid.

## Type-check pitfalls

Plain `.mjs` scripts imported by `.ts` tests (e.g. `deploy/offsite.mjs`'s `toPrune`) need `// @ts-nocheck` in the
module itself. `@ts-expect-error` at the test's import line only silences the import statement, not the imported
module's contents; `npm run check` still fails. Don't duplicate the suppression with `@ts-expect-error` in the test —
when the module gains the nocheck, an unused `@ts-expect-error` is itself an error.

Gate a UI action on the viewer's capability, not by negating some other role condition. Hiding a button with
`!canMod` when it should appear for *everyone* means mods/sysops lose it exactly when you add features for staff —
write the positive condition you mean (`!data.isSelf`), and cover both viewer roles in the e2e spec.

## E2E pitfalls

- Demo users share ONE in-memory posting limiter (6 burst, 1/10 s) plus 60 s new-user slow mode across the whole suite.
  Use `replyUntilPosted` (helpers.ts) and post as `carrier` (sysop) when the author doesn't matter, or later specs
  (posting.spec Quote test) fail with "Posting too fast". Suite now takes ~4 min; keep `timeout 590`. A foreground terminal call dies at its
  own timeout (~3 min) long before the suite ends: run the full suite with background=true and read the log file
  after, instead of fighting foreground timeouts. Don't `pkill` a leftover Playwright process to clean up —
  killing processes is consent-gated and blocks the turn; report it and let the user kill it or approve.
- Keep one shared `.sr-only` rule, declared as `:global(.sr-only)` in `src/routes/+layout.svelte`; scoped copies drift. Do not clip a control that must stay clickable: `clip-path: inset(50%)` removes an element from hit testing, so a painted sibling takes the click and Playwright reports "intercepts pointer events". Fix: stretch the input over its tile (`inset: 0; clip-path: none; opacity: 0; z-index: 1`), as ThemePicker does.
- The phone tabbar (and the Me tab inside it) renders only at phone widths. Put assertions on it under the `@mobile` tag. When promoting a scoped `.sr-only` to global, audit every element that relied on the scoped copy for HIT TESTING: `clip-path: inset(50%)` on a small absolutely-positioned input removes it from hit testing entirely, so any overlay painted above it steals the click. Fix by stretching the input over its tile (`position:absolute; inset:0; width:100%; height:100%; opacity:0`) instead of shrinking the visible overlay.
- Debugging a click Playwright cannot perform: `locator.evaluate` and actionability waits hang on the very blockage being debugged. Use raw `page.evaluate` with `document.elementFromPoint` after `scrollIntoView` to see what actually receives the click, and load the SAME auth state (`authFile`) as the failing spec — a probe without it runs logged-out, renders a different page, and reports phantom "missing element" causes.
- Triage e2e failures before editing: test bug (wrong selector, element rendered twice — layout navs render links top AND bottom), excluded-scope item (delete the test), or real regression (bisect against HEAD before touching code). A test needing an element that only exists at phone widths gets tagged `@mobile` so the desktop project skips it, not loosened to match desktop.
- Interacting with a form before hydration gets undone (Svelte resets `checked`): use `gotoHydrated` before clicking.
- `approveUser`'s `user:approved` hook now passes the approver's real users row; never spread a SessionUser into a User.

## Service sandbox

- `deploy/phosphor.service` is the source of truth (deploy.sh installs it when changed + daemon-reload). Its
  `# --- Sandbox` section: ProtectHome=tmpfs with only the app dir (ro), data/ (rw), node runtime mounted back;
  backups/ inaccessible; ProtectSystem=strict; PrivatePIDs (app is PID 1, can't see/signal other procs); syscall
  filter; no caps; MemoryMax 768M. systemd-analyze exposure 9.2 -> 1.3.
- `deploy/sandbox-probe.sh` runs a node probe under the same directives (parsed from the unit) after every deploy;
  proven to FAIL on a weakened unit. New paths the app needs (e.g. a new data dir or outbound host type) must be added
  to the unit AND the probe, or the app breaks only in prod (dev/e2e don't run sandboxed).
- ProtectHome= DOES resolve Fedora Atomic's /home -> /var/home symlink (verified); no explicit /var/home tmpfs needed.
- Don't add MemoryDenyWriteExecute (V8 JIT). adapter-node handles SIGTERM itself, so PID 1 shutdown works.
- systemd-run expands `${...}` in its command line: probe scripts passed via `node -e` must not use JS template literals.
- HTTPS: Cloudflare Always Use HTTPS + HSTS (6 months, includeSubDomains) on the whole snakepit.us zone since
  2026-10-13; `preload` flag is set but the domain is not submitted.

## Off-site backups (Fastmail Files)

- phosphor-backup.timer 04:15 -> phosphor-backup.service: `backup.sh` (local, keep 14) then
  `offsite.mjs upload` (gzip | age to `deploy/backup.age.pub`, PUT to https://myfiles.fastmail.com/Backups/Phosphor/,
  GET back + sha256 compare, prune to newest 30 + first of each of 12 months). OnFailure=phosphor-backup-failed.service
  posts to PHOSPHOR_SIGNUP_WEBHOOK (Discord). deploy.sh installs offsite.mjs, pubkey and all 4 units.
- Infisical (hermes-personal/dev): PHOSPHOR_BACKUP_AGE_KEY (age PRIVATE key, only copy; never write to disk),
  PHOSPHOR_WEBDAV_USER=you@example.com, PHOSPHOR_WEBDAV_PASS (Files-only app password). Env vars override.
- Restore: `node ~/.local/share/phosphor/offsite.mjs list` / `restore <name> <out.db>` (refuses overwrite,
  integrity_check). Swap into data/ only with phosphor.service stopped.
- Store/rotate the WebDAV password with `deploy/set-webdav-pass.sh` (hidden prompt, Infisical POST/PATCH, read-back,
  WebDAV login check). One-liners with `read -rsp` break in zsh/fish (`-p` = coprocess); use the script.
- Node main-module guards must compare `realpathSync` of argv[1] and the module path: systemd passes /home/...,
  import.meta.url resolves /var/home/... A string compare made offsite.mjs exit 0 doing nothing. deploy.sh runs
  `offsite.mjs list` via the /home path to catch regressions. Ops doc: Obsidian Projects/Phosphor/Phosphor BBS Operations.md.
- Terminal-tool exports persist across calls: unset PHOSPHOR_WEBDAV_* after local WebDAV tests or later runs (and
  deploy.sh) hit the dead test server (`fetch failed`).
- FASTMAIL_APP_PASSWORD in Infisical is IMAP-only (WebDAV 401); Fastmail app passwords are per-service.
- age can't read identity from /dev/fd/N when Node's extra stdio is a socket: pass key via stdin `-i -`, ciphertext
  as a file arg. Test WebDAV locally with `rclone serve webdav DIR --addr 127.0.0.1:18080 --user t --pass t`
  (background=true; setsid is blocked) + PHOSPHOR_WEBDAV_URL/USER/PASS env.

## Composer (src/lib/components/forum/Composer.svelte)

One shared component for new topic, reply, edit, and netmail forms: labelled textarea without JS; with JS adds a
formatting toolbar (role=toolbar), emoticon picker, Ctrl/Cmd+Enter submit, and a Preview tab POSTing to `/api/preview`
(same pipeline as posts). Emoticon list lives in `src/lib/emoticons.ts`.

- The toolbar must fit on ONE row at 360px: at <600px give the buttons `flex: 1 1 0` with zero horizontal padding —
  do NOT force `min-width` on toolbar buttons, min-width is what forced overflow. `tests/e2e/composer-toolbar.spec.ts`
  asserts 10 buttons (including `Attach image` `▣`), same-row, no page scroll, >=44px touch height (mobile project only),
  and non-empty accessible names. Update the count there when adding a toolbar button.
- Image attachments (spec `docs/specs/2026-10-17-post-images-design.md`, migration 008 `media`): uploaded via toolbar `▣`
  button, clipboard paste, or drag-and-drop (`src/lib/media-client.ts` downscales >1600px or >1 MB static images via Canvas
  to WebP/JPEG; GIFs and small files upload untouched up to 2 MB). Server (`src/lib/server/media/inspect.ts`) validates
  PNG/JPEG/WebP/GIF headers + dimensions (`<=4096x4096`) and strips EXIF/XMP/PNG ancillary metadata chunks in pure TS
  before storing blobs in the `media` SQLite table (automatically included in `backup.sh` and `offsite.mjs`). Same-origin
  `/media/<32-hex>` markdown images render inline as `a.post-img > img`; external `![alt](https://...)` URLs stay `a.img-link`.
- `base.css`'s `input:not([type='checkbox']):not([type='radio']):not([type='range']):not(.sr-only)` excludes `.sr-only` so
  hidden `<input type="file" class="sr-only hidden-vis">` elements don't inherit `width: 100%` (which beats `:global(.sr-only)`
  on specificity and forces 412px mobile horizontal overflow).
- In Preview mode keep the textarea in the layout as visually-hidden (clip-path), not `display:none`: it must stay a
  focusable, validatable control so an invalid submit reports properly; an `oninvalid` handler switches back to Write.
- Toggle buttons (Write/Preview) use `aria-pressed`, not a tablist — the textarea stays in the form either way.
- Quote buttons elsewhere insert into the composer by dispatching a `window` CustomEvent `phosphor:quote` with the
  text as detail; the composer appends it, switches to Write, focuses and scrolls to the textarea.
- The composer clears itself when the bound value becomes '' (redirect-back actions); don't add a second reset path.

## Renderer and emoticons

Text emoticons/kaomoji contain markdown metacharacters: `¯\_(ツ)_/¯` loses its backslash, a line-starting `>:-(`
becomes a blockquote, and `^_^`/`:'-(` pairs italicise or smart-quote across the pair. `src/lib/server/render/index.ts`
protects the emoticon list before markdown runs (escape/shield the metacharacters, restore after). When adding an
emoticon, add it to BOTH `emoticons.ts` and the renderer's protected set, and extend the `renderPost` emoticon test
(`render.test.ts`) with the new string.

## Image attachments (shipped; spec docs/specs/2026-10-17-post-images-design.md, migration 008 `media`, schema v8)

- Design decision (Jason confirmed): upload images to Phosphor itself (paste/drop/file picker), inserted inline as
  `![alt](/media/<id>)` markdown at the cursor. No external-host image rendering: external `![alt](https://...)`
  keeps rendering as `a.img-link` so CSP `img-src 'self' data:` and caller IP privacy stay untouched.
- Approach: `media` SQLite table (BLOB + width/height/mime) + client-side Canvas downscale (photos >1600px/>1MB
  downscaled to WebP ~150-300KB; small PNGs/GIFs pass through, 2MB cap) + pure-TS server validator (magic bytes,
  header dimensions, JPEG APP-segment EXIF strip, PNG eXIf/tEXt chunk strip). No `sharp` (native dep, no-new-deps
  rule, MemoryMax pressure) and no filesystem media dir (backup.sh/offsite.mjs only snapshot the DB; a data/media
  dir would be silently unbacked - split-brain). Keep bytes in the DB and every backup covers them.
- Pitfalls when implementing: `BODY_SIZE_LIMIT=1M` in the service unit must rise; media serving route needs
  long-lived cache headers + nosniff; the composer-toolbar e2e pins the toolbar button COUNT (10th button = update
  the spec); `.post-body a.img-link` styling and the AGENTS.md pinned class contract must be extended, not bent;
  the `render.test.ts` assertion 'renders images as img-link anchors, never <img>' needs a same-origin/media branch.
- Editing an EXISTING post's body directly in the DB (e.g. swapping an image id): always re-run `renderPost` and
  update BOTH `bodyMd` and `bodyHtml` columns — bodyHtml is the served cache, not derived at read time. Delete the
  replaced `media` row too so blobs don't orphan.
- Generated banner/test-card art for bot posts: lay out side bars/ticks FIRST, compute the text block's exact pixel
  width, then centre it in the remaining viewport with a hard margin rule — text that merely 'fits' the canvas
  runs under decorative edge elements and is unreadable (Jason flagged the overlap immediately). Verify generated
  art with vision_analyze before publishing.

## REDCHECK script pitfall

When scripting break-and-restore, insert the marker as `/* REDCHECK */ ` **before** the replacement. Appending `// REDCHECK`
mid-line comments out the rest of the statement, the file fails to parse, vitest reports zero `×` lines, and the check looks
like the test is useless when it isn't. Always end with `grep -rn REDCHECK src plugins` -> empty.

## Extension (Phosphor Share, `extension/` in the repo)

- Per-account Bearer tokens (`services/extension.ts`, migration 006 `extension_tokens`) because the
  session cookie is SameSite=lax and never travels with cross-origin extension fetches. One token
  per user, sha256-hashed, minted/revoked from the Settings page (action `extensionToken`, shown
  once in the action result, never via redirect). `resolveExtensionToken` mirrors session status
  rules (active only; expired suspension promotes; pending/banned dead).
- `src/routes/api/extension/+server.ts`: GET (unread + mail + shareable categories, grouped like
  the board index) and POST share (`{categoryId,title,url,comment}` -> `createTopic`, full
  postPipeline; errors pass through verbatim). Request must be JSON (form-encoded POSTs would hit
  SvelteKit's form origin guard). Self-shares (URL origin === request origin) are refused.
- Pitfall: `request.url` is a STRING, `request.url.origin` is silently undefined - wrap in
  `new URL(request.url)`. The route test catches it.
- `changePassword` deletes sessions AND the extension token in one transaction. Any new
  credential type must join that lever (and get an assertion in accounts.test.ts).
- E2E: `tests/e2e/extension-token.spec.ts`. Extension real-Chrome harness opens
  `popup.html?tab=<id>` and sets `devBase` in storage; the extension's server URL is fixed
  (no UI), see extension/README.md.
- Releasing a new extension version: bump `version` in extension/manifest.json, commit,
  `deploy/release-extension.sh` (lints `--self-hosted`, has Mozilla SIGN the Firefox build
  unlisted via AMO_JWT_* from Infisical, writes extension/dist/{phosphor-share-firefox.xpi,
  updates.json}, publishes the GitHub release), then commit extension/dist and
  `deploy/deploy.sh`. extension.test.ts fails until dist matches the manifest version, which
  is intended: it blocks deploying an unsigned version. AMO never re-signs a version number.
  `DRY_RUN=1` builds unsigned assets only.
- Phosphor serves the signed xpi at /extensions/phosphor-share.xpi (content-type
  application/x-xpinstall, required for Firefox's install prompt) and the auto-update feed
  at /extensions/firefox/updates.json. Verify a signature with release Firefox (flatpak):
  sideload into a throwaway profile under ~/.var/app/org.mozilla.firefox/, run headless,
  read extensions.json signedState (2 = SIGNED).
- `/extensions` page is linked from the footer via StatusLine's `trailing` prop
  (right-aligned group that wraps on phones). The status line is ~409px of content: any new
  footer item must be tested at 320/360/390 WITHOUT scrollIntoViewIfNeeded, which scrolls the
  bar's own overflow and hides clipping (a test passed falsely that way once).
- base.css resets `ol`/`ul` to `list-style: none`: content pages with real numbered steps
  must set `list-style: decimal` themselves.
- Schema version is now 6; db.test.ts assertions pin the latest user_version.
- See docs/specs/2026-10-13-extension-design.md for the full contract and test recipe
  (Playwright launchPersistentContext with --load-extension for Chrome e2e of the popup).

## UX/a11y review fixes (aux-model review -> fix commit)

- Workflow: reviewer findings go in a scratch file (`REVIEW-*.md`). After Jason approves a subset, WRITE THE
  CONFIRMED LIST TO A FILE IN THE REPO OR SCRATCH before doing anything else — a mid-task compaction loses the
  approved list and session_search refuses to scroll into the current session's lineage, so the list is
  unrecoverable; guessing it back is worse than re-asking.
- Red-first: write the pinning e2e spec BEFORE the fixes and run it against the unchanged code. Every test must
  fail for the intended reason (missing element / measured height < threshold); a failure for any other reason is
  a bad selector, and an accidental passer needs inspecting before you trust the suite.
- Drop tests that cannot fail: an `expect(h).toBeGreaterThanOrEqual(0)`-style assertion, or one that measures a
  probe/fixture element instead of the real control (e.g. appending a `<select>` to check a page's select styling).
  A test whose name doesn't match what it measures is worse than no test.
- Editing spec files with python string surgery leaves stray fragments (orphaned `});` lines): re-run
  `grep -c "test("` and `npx tsc --noEmit` on the spec after each surgical edit.
- Component facts for a11y fixes: `ConfirmAction` (src/lib/components/topic/ConfirmAction.svelte) is the standard
  two-step destructive confirmation — props label/action/uid/fields/requireReason/danger/submitLabel; JS gets a
  Dialog, no-JS gets a `<details>` fallback; use it for any destructive form (merge topic, token revoke).
  `ConfirmAction`'s `fields` only forwards HIDDEN inputs, so a destructive form needing a visible typed value
  (merge target id) keeps the `<input>` outside the component and passes it as a field: bind it to a `$state` and
  send `fields={{ targetId: String(value) }}` — number inputs bind to non-strings and the action expects strings.
  Grep the whole e2e tree for the flow BEFORE converting a one-step destructive action to ConfirmAction: existing
  specs that click the button once and assert completion (token revoke) break until they add the confirm click.
  `EmptyState` renders its title as `<h2>`, so pages built on it (home, +error) need their own `<h1>` added.
  The layout nav helper `is()` is prefix-match, so `aria-current` on slug routes (`/u/<name>`) must compare the
  exact path, not `is('/u/')` — prefix matching lights up the tab on every user's profile.

## Visual check

Temporary Playwright spec under `tests/e2e/_shots/` with `authFile('carrier')`, screenshot at 1280 and 390 widths into
scratch, review with vision, then delete the spec before committing.
- Don't create topics in a shot spec: setup leaves carrier in slow mode ("please wait 44s"). Click into a seeded topic
  (e.g. `getByRole('link', { name: /Retro hardware on a budget/ })` from `/c/general`).
- On phones the fixed bottom nav covers element screenshots near the viewport bottom: `el.scrollIntoView({ block: 'center' })`
  first, not `scrollIntoViewIfNeeded()`.
- Alignment checks: measure text-node centres with a `Range` over the element, not `getBoundingClientRect()` of the box.
  A `<button>` centres its text natively; an `<a>` with `min-height` in a flex row keeps its text at the top while its box
  centre still matches. Action-row links/buttons need `display: inline-flex; align-items: center; line-height: 1`.
- Post action row (`PostCard` footer): Quote/Edit are `.act`, Report is `ReportButton`'s `.report-link` (styled as the same
  uppercase mono chip in its own component, so mail/profile get it too), +1 is the split `.tally` chip (`.plus` | `.count`).
  `tests/e2e/posting.spec.ts` guards the shared text centreline. Chip labels are ALL-CAPS via CSS text-transform — write
  the label in normal case in markup and let the transform style it.
- The moderation controls live in ONE panel at the top of the thread (topic-level actions: pin/lock/hide), not per-post;
  per-post actions stay in each card's action row. Don't duplicate a Moderate chip onto every PostCard.
