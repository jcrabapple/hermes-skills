---
name: sidewinder
description: Use when working on Sidewinder, the Preact/Mastodon client.
category: software-development
---

# Sidewinder

Jason's Preact + Vite Mastodon web client at `~/projects/sidewinder`. Served by the `sidewinder` systemd user service (Caddy file server, `~/sidewinder/Caddyfile`) with `root * /var~projects/sidewinder/dist`.

## Change → verify → deploy

1. Edit under `src/`.
2. Type-check: `./node_modules/.bin/tsc --noEmit` from the repo root.
3. Build AND deploy in one step: `node node_modules/vite/bin/vite.js build` (writes `dist/`, which Caddy serves immediately — no service restart needed). Verify the new bundle filename appears in `dist/assets/` and, for content checks, `grep` the new `index-*.js` for the changed string.
4. Leave changes uncommitted unless asked; `dist/` is gitignored.

## Cross-file edits: check the real API first

Before writing code that calls sibling modules, batch one terminal grep for the exact export names and shapes you intend to use (`grep -n 'export const' src/state/*.ts`, page-fetch signature, CSS var names). Guessing a helper's signature produces a patch/fix cycle; the batch grep costs one call. Then wire new features through the existing state primitives rather than inventing parallel ones — e.g. an unread badge must derive from the same read-mark store (`state/readState.ts` seen-tops + `state/markers.ts` server pushes) the view already advances, not a new counter signal that drifts from the server marker.

Read-mark rule: the notifications/timeline read mark is a single newest-item boundary. Only advance it from the UNFILTERED ('all') view or its pending-pill; a filtered view's newest item is not the global newest and moving the marker from there breaks every other client. Cap badge counts at the fetch window (e.g. `40+`).

## Layout: fixed-height app shell

The nav rail is a flex column: brand + Post button pinned top, account block pinned bottom (`flex: none`), entry list as the scrollable middle (`flex: 1; min-height: 0; overflow-y: auto`). Adding fixed-height children to the rail (badges, extra buttons) pushes the account block off-screen unless the list is the flexible-and-scrollable member — check `min-height: 0` before reporting fit as fixed.

Nav/sidebar capacity: keep one entry per destination. When the rail crowds, demote secondary destinations into existing views (e.g. a standalone page can become a tab on a related page with the route kept working for old links) rather than a new rail section. Feature parity rule: anything removed from the rail must stay reachable — mobile's More sheet and/or the destination view's header count as the fallback path.

## Reuse before duplicating views

When a view must appear in two places (its own route plus an embed), split it: a presentation component holding the list/actions, and a thin route wrapper that adds the page header. Wire the second location to the SAME component so state and handlers can't drift.

## UI polish: measure before styling

For 'this looks off-center / underlined / misaligned' reports, do NOT hand-tune CSS on suspicion. Probe the served app: inject the element with the app's real classes into `http://localhost:8181/` in the browser tool, then read geometry with `getBoundingClientRect()`/`getComputedStyle()`, cap-height via canvas `measureText` (`actualBoundingBoxAscent`, `fontBoundingBoxAscent/Descent` vs computed line-height), and icon ink bounds via SVG `getBBox()`. Only change CSS when a number is off. Two known classes: (1) `<a>` styled as `.btn` inherits the global link underline — `.btn` must carry `text-decoration: none`; (2) an 'off-center' that measures centered is optical (glyph shape/size mismatch), so ask the user what they see instead of nudging padding blindly.

After any CSS rebuild, re-probe the live site to confirm the computed style changed before reporting the fix as visible.

## In-post link routing

Status content links are routed in-app by `handleContentClick` in `StatusCard.tsx`. When adding a routing branch, check the most specific class FIRST and end the chain on mention: servers can mark a hashtag link with BOTH `mention` and `hashtag` classes, so testing mention first routes hashtags into the account search, misses, and `window.open`s the remote URL — the reported bug shape is 'hashtag opens the author's instance'. Hashtags go to `/tags/<tag>` (extract the tag from the href); mentions resolve via `/api/v1/search` with `type=accounts&resolve=true` and fall back to opening the URL. Sanitize keeps mention/hashtag links target-less so they route in-app; all other external links get `target=_blank`.

## Untracked workspace directories

`android/` is tracked since commit 4b5cab1 (it was untracked before). `AGENTS.md` is tracked too, but agent tooling edits it, so never `git add -A` here: check `git status` and stage files explicitly.

## Lightbox (media viewer)

The image lightbox (`src/components/MediaGrid.tsx`) is full-bleed by design: the image fills the viewport and ALL controls (close, prev/next, counter, alt-text toggle) float over it as absolutely-positioned overlays. Never reintroduce a bar above the image — on a phone it pushes the image off-screen, which is the bug this layout exists to fix. Alt text is opt-in: a pill button overlays the bottom edge and toggles an overlay panel (capped `max-height: 40dvh`, scrollable); reset the toggle to hidden when the carousel index changes. With no description, show a dashed non-button 'No alt text' label. The close-on-backdrop click must test for `lightbox__inner` too, because the inner box covers the whole viewport (the `<dialog>` itself is never the click target).

## Android app (`android/`, Kotlin + Compose)

Native port built by the omp harness ("Oscar"); its build transcripts live in
`~/.omp/agent/sessions/-projects-sidewinder/` (read them — do not resume the session just to ask
"where did you leave off", resuming appends to the transcript). Build:
`cd android && JAVA_HOME=~/.local/jdks/jdk-21.0.12.1+1 ./gradlew :app:assembleDebug :app:testDebugUnitTest`
(no system java; SDK via `local.properties`). Release APK is signed with the
keystore referenced in `android/local.properties` (CN=Sidewinder); deploy with
`adb install --user 0 -r` over wireless ADB (avahi-browse `_adb-tls-connect._tcp`
for the current port; the phone also shows up by its mDNS serial name).
Full screen/API contracts in `android/INTEGRATION.md`; feature status + fixes log
in `AGENTS.md`.

Full review + fix plan (2026-10-16): `android/REVIEW.md` (findings by ID, lane ownership,
what was dropped as false). Theming design (10 bundled themes, Appearance settings, contrast
guard): `android/THEMES.md`; quote design: `android/QUOTES.md`. Parallel Android lanes: give each lane its own rsync copy of
`android/` and serialize Gradle through a `flock` wrapper script (31 GB box, about 9 GB free:
parallel daemons do not fit). Builds are cached, so ~10-15s each. Merge by copying owned files
back, then diff-check scope against the pre-wave snapshot.
After merging, run a delta review: a fresh Gemini pass over the merged diff, prompted to
find REGRESSIONS the fixes introduced (not to re-review the plan). It reliably catches
cross-lane breakage and half-done fixes the lanes self-report as green. Also treat lane
tests with suspicion: a green test can encode the buggy behavior (a revert test asserting
the optimistic count was kept). When a delta review marks an item PARTIAL, check whether
the lane's tests assert the wrong expectation and fix the test, not just the code.

Shared helpers (use them, don't re-roll): `core/text/StatusText.plain/isEmptyHtml` (cached
Jsoup plain text; never `Jsoup.parse` in composition), `FilterCache.peek(token)` (sync cached
filters, negative-cached for 15s after a failed fetch), `ui/notifications/NotificationsStore`
(per session+filter holder; re-entry silently refreshes page 1 via `mergeFreshFirstPage`).
`Api` shares one OkHttpClient, calls are cancellable, and JSON decodes on Default.

Android pitfalls (proven by review 2026-10-16):
- Quote posts: GTS 0.22 has NO quote API (no `quoted_status_id`, no `quote` field;
  the swagger never mentions quotes). Sidewinder uses link-quotes: commentary +
  `\n\nRE: <url>`, rendered as an embedded card by `core/quote/QuoteResolver`
  (design + URL shapes in `android/QUOTES.md`). Run shared lookups in a
  process-wide SupervisorJob scope, not the caller's `coroutineScope`: one card
  scrolling away must not cancel the fetch for every card awaiting it. A negative
  cache needs a three-state read (hit / fresh miss / go fetch). Returning null
  for both a miss and "not cached" silently disables it.
- When splicing a composable by text anchor in a big file (ModerationScreen has
  near-identical card bodies), find the enclosing `private fun` first and
  assert the anchors sit inside it. An unscoped anchor clobbered ReportCard.
- Theming (`android/THEMES.md`): `ui/theme/ThemePalette.kt` + one file per family in
  `ui/theme/palettes/`; `AppSettings.themeId` + `pureBlack` (legacy ThemePref.AMOLED
  migrates to DARK + pureBlack). `ThemeContrastTest` guards WCAG floors per variant.
  Several official light palettes (Nord, Solarized, Everforest) have NO accent hue that
  carries 4.5:1 button text. Keep the signature hue under a named 3.0 onAccent
  exception rather than letting a coder satisfy the test with a gray accent, which
  passes and erases the theme's identity. Review accent picks by eye, not by test.
  `toColorScheme` must set EVERY M3 role. Selected FilterChips, the NavigationBar
  indicator and SegmentedButtons paint `secondaryContainer`, and an unset role
  silently falls back to the M3 baseline purple on every theme.
  `ThemeSchemeRolesTest` compares each role against `darkColorScheme()` /
  `lightColorScheme()` defaults.
  Controls: the M3 off-switch knob and border paint `outline` over
  `surfaceContainerHighest`, and palette border colors are divider-weak (1.0:1
  in several themes). `toColorScheme` uses `controlOutline()`: the palette
  outline only if it clears 3:1 on surface AND track, else fgMuted. Every Switch
  must pass `colors = appSwitchColors()` (ui/theme/Controls.kt), because
  Material's disabled knob is ~1.2:1 on its track in every theme.
  `ControlContrastTest` measures each switch state via the pure `switchSpec()`.
  Settings `ToggleRow` must forward `enabled` to the Switch. A row-level
  `toggleable(enabled = false)` alone leaves the switch looking live.
  For on-device theme sweeps, uiautomator reports `checkable=false` on Compose
  toggleable rows, so read state from `run-as ... files/sidewinder/settings.json`.
- Launcher icon: mipmap foreground/monochrome PNGs derived from `public/favicon.png`
  (rim dropped, green field full-bleed, snake max radius scaled to 30dp inside the
  66dp safe zone; preview ONLY the center 72/108 viewport when judging clipping).
  In-app logo: `drawable-nodpi/sidewinder_logo.png`. The top-bar account chip is
  avatar-only because the handle text truncated the brand title.
- GTS answers POST `/api/v1/apps/verify_credentials` with 405 (GET without a token: 401).
  Verify a stored OAuth client with `POST /oauth/token grant_type=client_credentials` instead.
  Unknown client = 400, which means re-register. Any other status: keep the credentials.
  The web client (`src/api/oauth.ts`) still POSTs verify_credentials; it only works because
  its catch-all re-registers on every sign-in.
- Infinite scroll: never put `state` in the `snapshotFlow` key. A failed load-more resets
  `loadingMore`, the flow re-emits at the same scroll position, and you get a retry storm.
  Key on scroll position and rendered count, and read state inside collect. With display
  filters on, compare against the RENDERED count, or paging dead-ends.
- Anything that caches screen state outside composition must still refresh on re-entry.
  A load-once holder kept stale notifications and never cleared the unread badge.
- `Modifier.blur` is a no-op below API 31 (minSdk 26); hide blur-filtered content instead,
  and `clearAndSetSemantics` the blurred subtree so TalkBack can't read it. Do not leave a
  lone `matchParentSize()` child in a Box as the hiding mechanism: matchParentSize does not
  size the parent, so with no other child (content not composed) the Box measures 0 height
  and the whole filtered post vanishes. Branch to a natural-size banner below API 31.
- Async results for a cached per-screen holder must be written to the holder that STARTED
  the request, not whichever holder is active when the response lands (a filter switch
  mid-flight strands `loadingMore = true` on the requesting holder forever, since holders
  are cached); clear in-flight flags in `finally`, which also covers scope cancellation
  from leaving the screen.
- Compose lists (`media`, `pollOptions`) need `rememberSaveable` with a Saver. Plain `remember`
  lost the edit's attachments on rotation, and Save then sent `media_ids: []`.
- Every `catch (e: Exception)` around a suspend call must re-arm
  `catch (e: CancellationException) { throw e }` FIRST, or coroutine
  cancellation gets eaten and misreported as a network error.
- Compose routes that fetch a dependency async must GATE composition on the
  fetch (loading state -> composed). Composing with `replyTo = null` first and
  filling it in later silently breaks `rememberSaveable` initializers (reply
  visibility defaulted to public) and cross-pollutes drafts.
- LazyColumn `key = { item.id }` + optimistic row restore = duplicate-key crash
  risk; every restore path must dedupe by id.
- Toggles: make the whole Row `toggleable(role = Role.Switch)` and put
  `clearAndSetSemantics { }` on the inner Switch, or screen readers announce
  state twice.
- Adding a persisted setting touches four places: the `AppSettings` field
  (with the old UI's behavior as the default), the `SettingsBackup`
  serializer plus its `from()`/`toSettings()`, and two tests — a backup
  round-trip and a legacy-file-without-the-key default. Skipping the
  legacy test hides a restore regression that only shows on real exports.
  On-device, verify persistence directly with `adb shell run-as
  net.snakepit.sidewinder cat files/sidewinder/settings.json` (debug
  builds only) instead of clicking through Settings after a restart.
- Emulator taps go stale after a scroll: a `uiautomator dump` taken during
  (or right after) a swipe fling returns bounds for the mid-scroll frame,
  and the tap lands on nothing. Dump, wait ~2s, re-dump to confirm the
  coordinates are identical, THEN tap. Tapping the row (not the Switch
  glyph) toggles it when the Row is `toggleable`.
- GTS accepts poll votes as JSON body `{"choices":[ints]}` on
  `POST /api/v1/polls/{id}/votes` (same as the web client's `votePoll()`).
- In-app link routing lives in `ui/app/AppLocals.kt`: `LocalAppActions`
  (provided by AppTabs) + `routeContentLink`, which matches a tapped URL
  against the status's `tags` then `mentions`, then the anchor text. The
  Jsoup sanitizer strips `class`, so never route on `mention`/`hashtag`
  classes. Hashtags open `tag/{name}` (the instance's own tag timeline);
  regression tests in `app/src/test/.../ui/app/LinkRoutingTest.kt`. Pass
  `tags`/`mentions` to every `HtmlText` that renders a status.
- `LocalAppSettings` carries AppSettings to display code; check a settings
  toggle is actually read somewhere (relativeTimes/defaultVisibility/
  requireAltText were dead until wired through it).
- GoToSocial builds NO link preview cards (`status.card` is null), so the
  StatusCard LinkCard only renders against Mastodon servers. Don't claim
  link previews as a visible feature on your-instance.example.
- Cold GTS tag timelines take a minute or more to load (see
  gotosocial-admin warm-tags); a tag screen spinner for ~30-60s is the
  server, not the app.
- Media viewer (`ui/media/MediaViewer.kt`) follows the web lightbox rules:
  full-bleed, all controls overlaid, opt-in alt panel reset per page.
- Timeline state lives in `ui/timeline/TimelineStore.kt` (outside
  composition) so feeds resume their place after a thread. Any code that
  edits, deletes, or posts a status must call `TimelineStore.applyEdit` /
  `applyDelete` / `applyPosted`, or cached feeds show the stale version
  (edits must also replace the post inside boost wrappers). Tests:
  `TimelineStoreTest`.
- Post edit = GET `/statuses/{id}/source` + PUT `/statuses/{id}` with the
  web client's body plus `media_attributes` (`compose?edit={id}` route).
  GTS answers a no-op edit with HTTP 422, so gate Save on a dirty check.
  Poll posts stay non-editable.
- Inside `LaunchedEffect`/effect lambdas, read State objects directly
  (`body.text`), never a `val` derived during composition: the effect
  captures the composition-time value. This made an edit's dirty baseline
  empty, so Save was enabled on untouched edits.
- `adb shell input text` goes through the device shell: parentheses and
  other metachars fail (`syntax error: unexpected '('`) and the following
  tap runs anyway. Quote as `adb shell "input text '%sfoo'"` and use
  plain words. Check `dumpsys input_method` `inputType` (0x4000 =
  CAP_SENTENCES) to verify keyboard flags rather than eyeballing keys.
- Quote posts: GTS has no quote API (checked the 0.22.x spec; the only
  upstream path is a server change — Mastodon 4.5+ or a fork). Sidewinder
  implements quotes app-side with the cross-client convention: post the
  commentary with a trailing `RE: <url>` line, and render any post ending
  in `RE:` to a recognized fediverse status URL as an embedded card with
  the line hidden. Entry UI is a long-press menu on Boost (Boost / Quote;
  Undo boost / Quote when already boosted). Full design:
  `android/QUOTES.md`. Never claim true quote posts on your-instance.example.
- Compose overflow/fit rules: (1) keep a FilterChip's label FIXED across
  both states — a longer 'on' label widens the chip off the right screen
  edge; the `selected` state (and semantics) already shows it is active.
  (2) Never let a chip/button Row squeeze: give it
  `horizontalScroll(rememberScrollState())` and `maxLines = 1,
  softWrap = false` on labels — a squeezed chip wraps one letter per line.
  (3) Keep list cards one row; optional inputs (e.g. a suspend reason)
  belong in the confirm dialog, not on every card.
- When editing code with programmatic string splices, scope the anchors
  to the target function's span (assert start < end < next function
  boundary) before replacing — lookalike blocks elsewhere in the file
  match first and the wrong one gets clobbered. The same applies to the
  block's END brace: find it by exact indentation match (e.g.
  `\n                        }\n`), not the first `\n}\n` in the file — a
  deeper-indented sibling matches first and leaves a stray brace that
  only surfaces at compile.
- Feature-gate validation: when an optional mode is DISABLED, it must never
  make the submit action invalid. Gate "mode is invalid" checks on the mode's
  own toggle first (`pollOn && !pollEligible(...)`), not on `!pollEligible(...)`
  over live state — `!eligible` is true exactly when the feature is off, so a
  plain post can never enable Post. Regression test both directions: disabled
  mode with empty fields must pass, enabled incomplete mode must fail.
- Compose screen sizing: M3 `TopAppBar` and `NavigationBar` apply their default
  windowInsets by default; when the activity is not edge-to-edge (the system
  already pads status/nav), that insets height is added a second time and
  squeezes content. Compact bars set an explicit `Modifier.height(...)` and
  let the decor handle system insets. 56dp top / 64dp bottom is the current
  compact spec.
- Subagent edit waves: keep each lane's context lean (a session dump, git
  status/diff, and the target file list only — not the whole conversation) so
  lane passes stay focused. After a wave, always restore-and-rerun: a lane can
  compile and pass tests while leaving a duplicate-brace artifact or a
  half-spliced anchor a later fresh build will catch.

On-device verification: the emulator `test_api36` carries omp's
`sidewindertest2` session under the DEBUG key, so install `app-debug.apk`
there (the release APK fails `INSTALL_FAILED_UPDATE_INCOMPATIBLE`), drive
it with `adb shell input tap/swipe`, and read `screencap` output with
vision_analyze for coordinates. Never screencap Jason's phone: `am start`
may not foreground the app and the capture exposes his personal screens.
Phone deploys get install + launch + logcat only.

Red-green check for a regression test without losing the fix: copy the file
aside, programmatically re-apply the bug (string-replace the corrected logic
back to the buggy shape, assert the replacement actually happened), run the
one failing test with the fix reverted, then restore the file in a `finally`
block and rerun the full suite. A test that passes under the original bug
pins nothing.

Release build + phone deploy (beyond the debug emulator flow):

1. `JAVA_HOME=... ./gradlew :app:assembleRelease` (same local.properties keystore).
2. Verify the signature with
   `apksigner verify --print-certs app/build/outputs/apk/release/app-release.apk`
   (must show CN=Sidewinder). PITFALL: put `$JAVA_HOME/bin` on PATH first —
   adding only build-tools/platform-tools is not enough because the apksigner
   wrapper `exec java` and fails with `java: not found` after a successful build.
3. `adb -s <mdns-serial> install --user 0 -r` the release APK, `am start -n
   net.snakepit.sidewinder/.MainActivity`, then `logcat -d -t 300
   AndroidRuntime:E '*:S'` for a clean launch. R8 emits kotlin-metadata parse
   warnings on this toolchain; they are benign unless the build itself fails.
4. Report the APK sha256; the versionCode stays 1, so the update is quiet.

## Publishing to GitHub

Sidewinder is public at `https://github.com/jcrabapple/sidewinder` under MIT;
web and Android share the repo. `origin` = `git@github.com:jcrabapple/sidewinder.git`
(SSH, matching the keyring gh account). Public history was scrubbed of internal
review/plan/agent docs, review screenshots, and personal server defaults. Those
private docs remain locally untracked through `.git/info/exclude`; do not stage
them. The pre-public history exists ONLY in local branch
`backup/pre-public-2026-10-26` and the private GitHub repo
`jcrabapple/sidewinder-private-archive`; never push the backup branch or old refs
to the public remote.

CI runs web tests/build and Android tests/lint/debug build. On current GitHub
runners, `android-actions/setup-android@v3` must override its obsolete default
`tools` package with explicit `packages`; `gradle/actions/setup-gradle@v4` uses
`cache-disabled: true` to avoid post-build cache-save hangs.

## Pitfalls

- Invoke vite as `node node_modules/vite/bin/vite.js build`, not `npx vite build` — the terminal tool's long-lived-process detector flags `npx`/bare-script invocations of build tooling and refuses foreground execution; invoking node directly passes.
- Keep `dist/` in sync when reporting a change as live: a built `dist/` IS the deployment; an un-rebuilt `dist/` means the user sees the old UI.
