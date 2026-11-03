---
name: flutter-android-native
description: "Flutter Android: native, Dart UI pitfalls, build/test gate."
version: 1.0.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [flutter, android, method-channel, foreground-service]
    related_skills: [android-build-test, omp-assistant-harness]
---

# Flutter ↔ Android Native

## When to Use

Load whenever a Flutter app's Android side is built, debugged, or reviewed: MethodChannel calls,
foreground services, notification actions, launch/share/shortcut intents, or the
analyze/test/build/install gate. Also load before triaging external review findings about that
native code, and when renaming/rebranding the app (recipe in references/).

Always-on rules below. Detailed mechanisms and recipes:
`references/flutter-android-native.md` — mechanisms and the rename recipe; `references/release-build.md` — the signed-release recipe (signing, debug/release coexistence, themed splash, release.sh).

## Build and device gate

- Env: `export JAVA_HOME="$HOME/.local/share/jbr"; export PATH="$HOME/development/flutter/bin:$HOME/Android/Sdk/platform-tools:$PATH"`.
- Never claim a release APK done without `apksigner verify --print-certs` — and run it with the jbr JDK on PATH (`PATH="$HOME/.local/share/jbr/bin:$PATH"`), it fails to find java otherwise. Same applies inside release scripts: apksigner is a shell wrapper that execs `java` from PATH, NOT `$JAVA_HOME`, so a script exporting only JAVA_HOME dies mid-release after the build (safe — it refuses before shipping — but the release stalls); put `$JAVA_HOME/bin` on PATH in the script. Read the signer DN: it must NOT be `CN=Android Debug`.
- Release signing lives in `android/app/build.gradle.kts` reading a `key.properties` file OUTSIDE the repo (`~/.config/omai-signing/`, gitignored dir, random password, never printed) with a debug-key fallback that emits a Gradle warning and is refused by the release script. Losing the key means uninstall + re-sign-in on every device; back the folder up.
- `INTERNET` permission must be declared in the MAIN manifest — Flutter templates put it in the debug manifest only, and a release APK built that way installs fine and has zero network access (silent failure, no crash). Test: `aapt2 dump badging app-release.apk | grep 'uses-permission.*INTERNET'`.
- Gate before claiming done: `flutter analyze && flutter test && flutter build apk --debug &&
  flutter build apk --release` — build BOTH variants; release catches Kotlin deprecations and
  minify issues the debug build hides.
- Judge manifest edits from the MERGED manifest
  (`build/app/intermediates/merged_manifests/<variant>/process<Variant>Manifest/AndroidManifest.xml`),
  never the source manifest alone — plugins inject entries.
- Install to the personal profile: `adb -s <ip:port> install --user 0 -r
  build/app/outputs/flutter-apk/app-debug.apk`. An app that talks to a dev server on the host
  needs `adb -s <ip:port> reverse tcp:<port> tcp:<port>` first; wireless adb does not share the
  host loopback.
- Pass the whole `am` command as ONE `adb shell` argument — adb splits a separately-quoted second
  string into argv and garbles extras (`adb shell "am start ... --es key probe ..."`).
- A screencap from a locked phone captures the lock screen: dumpsys/logcat plumbing checks work,
  but UI verification is impossible until the user unlocks. Never report UI verified from a
  lock-screen capture.
- Check what is actually foreground before screencap+vision (`dumpsys activity activities | grep
  mResumedActivity`) — an `am start` share intent delivered to a backgrounded instance can land
  silently while the user sits in the launcher/app drawer, and you analyze a launcher screenshot
  thinking it's your sheet.
- A release APK signed with a NEW key cannot install over an existing install
  of the app (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`) — you must uninstall first,
  which wipes app data (stored login/token gone). Before promising an
  in-place upgrade, check the installed app's signature (`dumpsys package
  <pkg> | grep -A3 signatures` or the install error) and say upfront when the
  user will have to sign in again.
- `adb install` kills the running app, so any UI flow the user had open is gone afterwards — say
  so when handing the phone back instead of expecting them to still be on the screen.

## Emulator hands-on review (Omai, verified 2026-10-13)

- Point the debug build at a throwaway gateway with its OWN token (detached worktree, see
  omp-assistant-harness "hands-on review instance", port 9327) via `http://10.0.2.2:9327`; the
  debug network config allows cleartext to 10.0.2.2/127.0.0.1. Never type the production token.
- Wireless S26 may be attached alongside the emulator: always `adb -s emulator-5554`; don't
  install to Jason's phone uninvited (install kills his open app).
- `uiautomator dump` + a text summary of text/content-desc/bounds beats screenshots for
  navigation; script at `~/.hermes/cache/scratch/emu.sh` (shot/ui/tap/text/key).
- `input keyevent 111` is ESCAPE, not "hide keyboard": it closes the open sheet, and the next
  tap lands on the list beneath (resumed a real saved session by accident). Dismiss the
  keyboard with `keyevent 4` only when no sheet is open; prefer tapping the sheet's own buttons.
  Select-all (`keycombination 113 29`) is unreliable in Flutter fields: MOVE_END (123) then
  many DEL (67) instead.
- An extended FAB covers the last list row unless the list's bottom padding clears it
  (56dp + 16dp margin ≈ 88dp); test by dragging to the end and asserting last row bottom <=
  FAB top.

## App-level pitfalls (Dart)

- A persisted store whose load is async must serialize every mutation behind the load (`await _ready()` on a load Completer before each write): a widget action in the first moments after open can read-modify-write an EMPTY store and silently erase all other saved entries (pins, hidden folders). If an existing test asserts the buggy overwrite, it pins the bug — rewrite it to assert the merge, don't keep it.
- Image accept/reject must decide ONLY on sniffed bytes: OS photo pickers
  mislabel mime (`image/jpg`, HEIC-declared JPEG); rejecting on declared mime
  drops valid photos. Sniff, send the sniffed type, ignore declared
  mismatches.
- Retry on a failed send restores content into the composer; when that send's
  Retry later acks, clear text+images+draft only if still byte-identical to
  what the failure restored (track the failed localId in controller state and
  compare snapshots — never timers), and keep user edits.
- Two different retries must never be conflated: a failed SEND retry is the
  client-side localId path, while retrying a turn the BACKEND failed is the
  gateway's `POST /sessions/{id}/retry` route — sending the text '/retry' as a
  prompt goes through the model and is not the same thing. Gate the backend
  retry chip on a failed-turn detector (last healthy assistant item before a
  later error marker), never on client send failures, and hide it while
  running and between accepted retry and the next turn start.
- When adding a field the web client and gateway already support, mirror the
  web client's wire convention: send the flag ONLY when it is on (or omit it
  entirely when default), so older gateways without the field never see it,
  and parse with a bool helper defaulting to false for missing keys.
- UI widgets must never write a Riverpod notifier's protected `.state` from the
  widget layer (the `// ignore: invalid_use_of_protected_member` pattern is a
  smell, not a solution): a read-modify-write there races in-flight WS frames
  and loses them. Expose an action method on the notifier that awaits the HTTP
  call, re-checks its generation/`ref.mounted`, and dispatches internally.
- Never accept an external review finding about framework semantics without
  reading the dependency's own source (`~/.pub-cache/hosted/pub.dev/<pkg>/lib`):
  a reviewer claimed `ref.listenManual` leaks subscriptions on unmount, but
  ConsumerStatefulElement tracks and closes manual listeners in dispose. Accept
  only findings with a concrete failure scenario you can reproduce in the code.
- Triage every review into a written accepted/rejected list BEFORE dispatching
  fix rounds; state each rejection's evidence (e.g. 'both routes shipped in the
  same gateway commit, so no version skew') so the coder doesn't 'fix' correct
  behaviour, and reject web-parity divergences that the web source deliberately
  encodes. Also NARROW accepted findings: when only part of a reviewer's scenario
  can occur (e.g. the server stamps every message with a timestamp, so the
  'untimed message' half of a dedupe bug is theoretical), instruct the coder to fix
  only the reachable part plus a cheap guard for the rest — otherwise the fix adds
  speculative machinery around a state the system cannot produce. Point the coder
  at the triage file as BINDING, say which findings are exempt from failing-first
  (a one-line guard with no observable behaviour change cannot fail against the
  old code), and note in the triage when a new test is a guard that passes at HEAD
  rather than claiming a red-green that does not exist.
- Entities keyed by a provisional key (`#<index>`) that get re-keyed when a
  real id arrives: any page opened on the provisional key loses the row on
  re-key. Look rows up by key OR stable index, pass both into the detail page,
  and listen for the id arriving (null -> non-null) to trigger the first load.
- A page-forward guard like `next > from` must allow the offset to REWIND when
  the response carries `reset: true` (gateway restarted the stream from a lower
  offset) — otherwise the reset chunk renders but 'Load more' disappears and
  paging dies for good.
- A `shrinkWrap: true` ListView placed directly in a `mainAxisSize: min` Column
  under a max-height constraint overflows with enough rows (Column gives it
  unbounded height). Wrap it in `Flexible`.
- Porting a feature the web dashboard already has: treat web/src as the source
  of truth and port BOTH the logic and its test cases; do not re-derive
  behaviour from the API doc. The web code encodes the sharp edges (which
  entries are forkable, when a retry chip hides, which fields may be missing)
  that a spec-level reimplementation gets wrong.
- New gateway routes go into GatewayClient once, as raw-map methods the
  feature parses itself; never add HTTP code per feature. Write them BEFORE
  fanning feature work out to coders so nobody collides on client.dart. Use
  null-aware map entries (`'k': ?v`) for optional query/body fields.
- Pages doing sequential async loads need a generation counter so a stale
  response from a previous load/connection can't overwrite a newer one.
- Retained images for failed-send Retry need an eviction bound (keep only the
  most recent few failed sends) and removal on ack BEFORE any mounted early
  return, or a page pop during send leaks the bytes.
- A modal sheet with an input must pad by `MediaQuery.viewInsetsOf(context).bottom`
  with a height cap (~85%), or the keyboard covers the content below it.
- Never give an autocomplete/popup menu a fixed `BoxConstraints(maxHeight: ...)`: with the
  keyboard up, the space above it can be smaller than menu + composer and the Column
  overflows (a fixed 320dp fails on 384dp-wide phones). Size the menu from the space actually
  left, capped, with the list scrolling inside, and reproduce in a widget test with
  `tester.view.viewInsets` set to a keyboard plus the target device's real metrics before
  trusting it. Base that budget on MEASURED parts, not constants: a 120dp one-line-composer
  assumption still overflows for a 4-line input, split screen, and landscape (screen −
  keyboard can already be negative, and `.clamp(96, 320)` re-inflates it to a forced minimum
  that overflows the parent Column). Measure the composer via a GlobalKey/RenderBox, count the
  REAL chrome above it (the app's header bar is taller than `kToolbarHeight` and grows an
  activity row while a turn runs), and when the available space is under a usable minimum
  (< ~48dp) render NO menu at all — the trigger state stays and the menu reappears when space
  returns — rather than clamping a minimum that crashes the parent.
- Read keyboard insets from RAW view metrics (`View.of(context)` physical size / viewInsets /
  padding), not `MediaQuery` inside a Scaffold body — a Scaffold strips `viewInsets.bottom`
  from the body's MediaQuery, so any MediaQuery-based keyboard-height calculation silently
  reads 0 with the keyboard up. Also remember a widget in a non-flex child slot of a Column
  gets UNBOUNDED height, so nothing inside it can react to the keyboard squeeze unless the
  sizing is computed explicitly.
- Server-side prompt processing produces transcript message roles the client never sent (omp
  scans user prompts for `@path` tokens and appends a `fileMention` message with each file's
  content; binary and >5MB files arrive with a `skippedReason` instead). Parse transcript
  roles defensively and RENDER the evidence — dropping an unknown role makes an attachment
  the model received look like nothing happened. Never put file content in a semantics label.
 Check the host agent's own dist source for the role shape before re-deriving it.
 Rendering multi-megabyte attachment content: never hand it to one `SelectableText` in a
 `SingleChildScrollView` — a 5 MB ParagraphBuilder layout locks the UI thread for seconds
 (ANR). Draw lazily (`ListView.builder` over ~2k-char line-aligned chunks), cap any
 'Show all' (e.g. 200k chars with a notice), and offer a 'Copy all' that puts the FULL
 content on the clipboard so nothing is actually lost.
 Key transcript items by the field the SERVER guarantees (omp stamps every message with a
 `timestamp`), but harden dedupe anyway: fall back to `m['id']` when no timestamp, and
 UPSERT same-key items (a later frame with the full file list must replace an earlier
 emptier one) instead of early-returning. Place server-injected items (fileMention) before
 any trailing run of LOCAL-ONLY user items (pending/queued/steer) so a row sent mid-turn
 never lands under the user's next message; never scan back past assistant/tool items.
- Enabling a 'disabled' rule for part of a surface must not delete the whole affordance: gate
  the specific actions the rule covers (e.g. fork is withheld from pending/failed sends) and
  keep the rest of the menu. Removing an entire menu to enforce one action's rule destroys
  rescue affordances — a failed send's text can still be copied — and is stricter than the
  surface's own contract; a coder handed 'keep the disabled rules' will make this mistake.
  When reviewing coder output, check what disappeared, not just what was added.
- Prefer 48dp touch targets fully INSIDE their item's box over offsets that
  hang outside: hit testing stops at the parent Stack/clip bounds and clips
  the target, so neighbours get hit instead.
- Segmented pickers: `SegmentedButton` sizes itself to its labels and ignores
  the available width — four options overflow a ~384dp phone even at 0.9
  system font scale. Don't park the overflow in a horizontal
  SingleChildScrollView (sideways scrolling reads as broken); build full-width
  equal segments (Row of Expanded + `FittedBox(fit: BoxFit.scaleDown)` label)
  and carry semantics yourself: `Semantics(selected, inMutuallyExclusiveGroup,
  onTap:, excludeSemantics: true)` — excludeSemantics strips the InkWell's tap
  action, so re-expose it on the node.
- Never `dart format` a whole tree before committing: it rewrites files the
  change didn't touch and can introduce lint errors in files you never opened.
  Format only the files this change edited (`dart format <explicit list>`), and
  `git checkout --` any file that shows as modified but isn't part of the change
  before trusting `flutter analyze`.
- When appending tests programmatically, append INSIDE `void main() {}`, not at
  end-of-file — Dart test files routinely end with helper classes/functions
  after main, and top-level `for` loops there are a parse error.
- `find.bySemanticsLabel` misses when the Semantics node gets merged into an
  ancestor's node (common near other semantic containers); assert with
  `find.byWidgetPredicate((w) => w is Semantics && w.properties.label == 'x')`
  instead of guessing at merge behavior.
- Faking a Riverpod store by overriding only `build()` still leaves the REAL
  `refresh()`/lifecycle methods live: a page that calls them on open runs them
  against the mock HTTP client (404 -> error state with the stale list showing,
  poll noise) instead of the state you pinned. Override the lifecycle methods
  too (count calls), and when a page loads prefs in its `initState`, gate the
  underlying dependency (Completer in the fake kv/prefs) so the load is
  genuinely in flight — microtask ordering makes an ungated race test pass even
  when the production `await` is missing, i.e. the test pins the bug instead of
  catching it. Verify by removing the production await and expecting the exact
  test to fail (rule 10).
- Widget tests asserting a control fits the screen must run at the target
  device's real metrics (`tester.view.physicalSize`/`devicePixelRatio` plus an
  injected `textScaler`) and at an extreme size, asserting `getRect` stays
  inside the viewport AND no horizontal-`SingleChildScrollView` ancestor
  exists. Enumerate `finder.evaluate().toList()` before looping over matches —
  finders are lazy and re-fire on every `ensureVisible`/`getRect` in the loop.

## Non-negotiable native rules (mechanisms in references/)

1. Every MethodChannel branch replies exactly once — a missing reply hangs the Dart `await`
   forever. After adding a method, grep every branch including error paths.
2. FlutterActivity OWNS its engine: destroying the activity kills the Dart isolate and any live
   WebSocket with it. A foreground service keeps the PROCESS alive, never the connection. Tie
   service teardown + notification cleanup to engine teardown.
3. Starting a foreground service on backgrounding is legal only inside a short grace window after
   the app leaves a visible state: the background path is ONE direct start call with ZERO awaits
   before it, made idempotent. Never gate it on POST_NOTIFICATIONS — an FGS runs without it; the
   drawer just hides the notification.
4. Cold-start intents (share / shortcut / notification tap) arrive before async auth settles:
   queue Dart-side, dispatch when the connection settles, and have Dart ACK before the native side
   forgets the payload. Ignore `FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY`.
5. Use `launchMode="singleTask"` with the default taskAffinity, or share/notification intents spawn
   a second engine. The launcher activity is exported: gate internal navigation extras behind an
   app-private action string.
6. Long-press on a message opens the message's own action menu directly (with
   HapticFeedback), the standard chat-app pattern. Anchor that menu at the FINGER:
   `onLongPressStart` with `details.globalPosition` — anchoring at the bubble's top-left
   opens the menu off-screen when a tall message is scrolled partway out. Anchor overflow
   buttons to their own RenderBox (via a Builder), not the whole message. Guard the menu
   with `Overlay.maybeOf`, never `Overlay.of` — the latter THROWS in teardown (an early
   `if (overlay == null) return` after `Overlay.of` protects nothing). TalkBack: give the
   message ONE stop — the outer Semantics carries label + long-press and the inner
   GestureDetector uses `excludeFromSemantics: true`, or every bubble reads as an empty
   container node followed by a duplicate text node. For grouped rows (attachments),
   `container: true` + `explicitChildNodes: true` so each child stays its own focusable
   button. Watch widget tests for vacuous gesture misses: `tester.longPress(find.byType(...))`
   can derive an offset that fails hit-testing (a warning is printed, the test passes doing
   nothing) — target the rendered text (`find.textContaining(..., findRichText: true)`)
   and prove the test fails when the gate under test is removed.
   Actions tucked into
   `SelectionArea.contextMenuBuilder` are NOT discoverable on device: the Android
   text-selection toolbar pushes extra items into its own overflow menu, so a
   'Fork from here' item exists but is never seen. Wrap the selectable text in a
   'Select text' menu action that opens a safe-area sheet with a SelectableText
   instead of leaving a SelectionArea under the bubble (the two also race for the
   long-press gesture).
7. Kotlin has no test harness in a Flutter repo: debug+release builds plus a merged-manifest read
   are the evidence. Dart fakes must count calls and be Completer-gateable — an always-answering
   fake hides native bugs.
8. Mutation checks on a file with UNCOMMITTED work: restore from your `$TMPDIR` backup copy,
   NEVER `git checkout -- <file>` — that reverts to HEAD and silently wipes every uncommitted
   edit in the file (happened to grouping.dart mid-feature; the green test run afterwards was
   the only tell). Copy the good file to `$TMPDIR/<name>.good` before the first sed.
9. After `dart format <files>`, check `git diff --stat`: an edited file that already had
   format drift gets rewritten wholesale (a 3-line change became a 330-line diff). Restore the
   HEAD version and re-apply only your edits rather than committing the churn.
10. Prove every regression test fails against the pre-fix code (stash the fix, run, pop) — and
   read WHAT failed: compile errors prove the feature didn't exist, not that the tests assert
   behavior. For each load-bearing rule (a flag set/cleared, a condition gating visibility),
   break it with sed and confirm the specific test that should catch it does; keep a backup copy
   in `$TMPDIR` (not `/tmp`) so restore always works.
11. When a client flow that starts work (share target, notification tap) then fails loading
   history with a server error, suspect the SERVER refusing a read because the session is
   busy — not an app bug. Before writing app-side retries, reproduce against the server's
   own reference client semantics and fix the server loader to fall back; an app retry of a
   refused read just refuses again.
