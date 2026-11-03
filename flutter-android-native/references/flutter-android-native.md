# Flutter ↔ Android native: mechanisms and recipes

## MethodChannel discipline
- Every Kotlin channel branch must reply exactly once — a Dart `await` on a channel call hangs
  forever on a missing reply. Grep the handler for every branch after touching it, including
  argument-cast failures.
- Keep one Dart-side surface interface between the feature coordinator and the platform channel so
  the coordinator unit-tests without the platform; the surface catches MissingPluginException too
  (tests and hot restart run without the plugin).
- Dart-side fakes in tests must count calls and be gateable (Completer). An always-answering fake
  proves nothing about the native side — it hides unhandled methods and call-order bugs until a
  real device run.

## Renaming the app (public release / rebrand)
Do it as one mechanical pass, then verify the APK — half-renames leave a second icon or a
strangler reference that only surfaces on device.
1. `applicationId` and `namespace` in `android/app/build.gradle.kts` MUST change for a public
   release — the applicationId is the permanent store identity and keeps the old name in it
   forever otherwise. The launcher label is a separate field (`AndroidManifest.xml
   `android:label`), and the icon carries over unchanged unless asked.
2. Dart package: change `name:` in `pubspec.yaml`, then rewrite every `package:<old>/` import
   across `lib/` AND `test/`. Exclude `test/fixtures/` — fixture content is wire data, not code,
   and rewriting it can break conformance expectations.
3. Kotlin side: `git mv` the package directory, then rewrite the `package` lines, MethodChannel
   name strings (Dart AND Kotlin constants), notification action strings, `shortcuts.xml`
   (`android:action`, `targetPackage`, `targetClass`), and the manifest label.
4. User-facing copy that names the app (notification text, screen titles) and the widget tests
   asserting that copy move TOGETHER — tests do `find.text('Connect to <old>')`, so renaming one
   without the other fails the suite.
5. Make user-facing copy edits with count-asserted replacements (assert the exact occurrence
   count before writing, fail loudly otherwise) instead of blind sed — a rename token like the
   old app name also appears in channel ids and paths where a blanket replace is wrong.
6. Docs the coders read (`README.md`, `AGENTS.md`, `docs/PLAN.md`) get the new name and an
   explicit "the app is called X, never Y" note — otherwise future coding agents reintroduce the
   old name from the plan.
7. Verify the build from the artifact, not the sources: `aapt2 dump badging app-debug.apk |
   grep -E '^package|application-label:'` (build-tools dir under `~/Android/Sdk/build-tools/`).
8. A new applicationId is a BRAND-NEW app on the device: fresh storage, user signs in again,
   drafts and local settings gone. Uninstall the old id too or the phone carries two identical
   icons. Server-side sessions/data are unaffected.
9. Don't rename the repo directory or the backend project it talks to unless asked — a folder
   rename breaks local scripts, notes and muscle memory for zero release benefit. Keep references
   to the differently-named backend intact in docs; only the app identity changes.

## Engine ownership / service lifetime
- FlutterActivity owns its engine: when the activity is destroyed the Dart isolate dies with it —
  WebSocket, timers, everything. `onDestroy` of a background ACTIVITY (not finishing) does NOT
  imply engine teardown (config changes recreate the activity), so tear down in
  `cleanUpFlutterEngine` and in `onDestroy` only when `isFinishing`.
- On teardown: stop the service and cancel every app notification, so no buttons wired to a dead
  channel linger in the drawer.
- Dead notification buttons degrade honestly: replace a dead approval with a plain "Open <app> to
  answer" notification whose content intent opens the session. Content `PendingIntent.getActivity`
  is legal; a BroadcastReceiver starting an activity is the trampoline pattern Android 12+ blocks.
- A channel `invokeMethod` with no handler is silently dropped, not an error — a null channel
  check is not enough; the Dart side can also be gone mid-call.

## Foreground-service starts on backgrounding
- Android grants a short grace window to start an FGS when the app "transitions from a
  user-visible state, such as an activity". Flutter's onHide fires before the activity stops, and
  paused shortly after — both inside the window. What actually breaks the start is DELAY: an await
  (permission round trip, settings read) between the lifecycle callback and
  `startForegroundService()` can burn the window → `ForegroundServiceStartNotAllowedException`.
  Background path = one direct start call, zero awaits before it, guarded idempotent.
- POST_NOTIFICATIONS is NOT required to run an FGS on 13+; the notification is just not drawn in
  the drawer (Task Manager / running-services still shows it). Never gate the keep-alive on that
  permission, and never await it in the background path.
- The notification-permission DIALOG needs a visible activity — it cannot be answered from the
  background. Ask in the foreground, once, the first time the feature actually runs.
- Handle start refusal (fall back to the normal pause path) and Android 15+ dataSync 6-hour
  `onTimeout` (stop cleanly + pause the session). Keep only the `onTimeout` overload compileSdk
  accepts (2-arg `(startId, fgsType)` on compileSdk 36); drop dead overloads.

## Start/stop races
- `startForegroundService` is async: a stop arriving before `onCreate` makes
  `instance?.stopSelf()` a no-op and the service comes up with nobody left to stop it. Stop with
  `context.stopService(Intent(...))` (cancels pending starts too), and in the service's
  `onDestroy` call `ServiceCompat.stopForeground(STOP_FOREGROUND_REMOVE)` +
  `NotificationManagerCompat.cancel(id)` — plain `stopSelf()` leaves the notification on several
  OEM builds.
- After any async start completes, re-check the reason for starting (turn still running? still
  backgrounded?) — state can flip during the await; if it did, stop and clean up immediately.
- Ticks must stop the service (not just skip work) once their reason is gone.
- Notification ids and PendingIntent request codes need one collision-free scheme (e.g. a
  per-request-id map with a base offset well away from the fixed service notification id);
  colliding ids make buttons trigger each other's actions.

## Launch intents (share / shortcut / notification taps)
- Cold start: Dart checks auth state that loads asynchronously, so an intent dispatched on the
  first frame is silently dropped. Queue the payload Dart-side until the connection notifier
  settles, then dispatch. A settled signed-out share keeps its text as a pending prompt offered
  after sign-in.
- Do NOT consume the native-side pending payload on read — Dart acknowledges after dispatching
  (readable `getInitialIntent`, plus a `launchHandled` call that clears it). Consuming on read
  makes the intent unrecoverable.
- Warm start: `onNewIntent` forwards straight to Dart (`invokeMethod("intent", payload)`).
- Ignore intents flagged `FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY`: relaunching from Recents
  re-delivers the original launch intent and would re-run an old share or shortcut.
- `launchMode="singleTask"` + default taskAffinity routes share/shortcut/notification intents to
  the existing activity. An empty `android:taskAffinity=""` forces a new task → second
  FlutterEngine → static channel references overwritten. Verify with
  `adb shell dumpsys activity activities` (exactly one task for the package).
- The launcher activity is exported: gate internal navigation extras (session ids) behind an
  app-private action string, or third-party apps can spoof navigation.

## UI
- A raw pointer Listener + Timer long-press conflicts with SelectionArea: on Android, long-press
  on text means select-word. Put custom actions in `SelectionArea.contextMenuBuilder`
  (AdaptiveTextSelectionToolbar.buttonItems + custom ContextMenuButtonItems). The toolbar builds
  in the root overlay, so capture any scoped state from a Builder context inside the tree, not at
  the toolbar's own context. Keep an explicit affordance (48dp overflow icon) for
  menu-without-selection, guarded for a null overlay.
- Derived stats use one clock: mixing server timestamps with the client clock produces garbage
  under skew, and dividing by a misread window produces absurd figures — hide the figure when the
  sample window is too small or unknown.
- Transport-health counters exclude voluntary transitions: a deliberate pause/resume is not a
  reconnect. Set the flag BEFORE the stream drops.
- Minimum touch targets are 48dp (BoxConstraints(minHeight:)) — check every newly added tappable
  ribbon/row.

## Sheets and shared controls
- A sheet opened with `isScrollControlled: true` and no `useSafeArea` grows to full height and
  bleeds up under the status bar — it affects EVERY sheet opened that way, not just the one the
  user reported. Route all of them through one shared helper that clamps the content below the
  top system inset, and prove it with a widget test: set `tester.view.physicalSize` small, inject
  a `MediaQuery` padding of ~40px for the status bar, pump the sheet, assert its top edge sits
  below that padding.
- When the same control (a picker, a toggle row) is duplicated across screens, each copy's option
  list is a snapshot that drifts from the API contract — diff BOTH copies against the API doc
  before touching either one (a copy silently missing newer accepted values is the usual find).
  Then extract one shared widget under `lib/widgets/` so the list exists exactly once, and test it
  by opening the menu, picking a value, and asserting what lands in the request body — not by
  finding a chip's text.
- DropdownButtonFormField recipe: `initialValue:` (not `value:`), `isExpanded: true`,
  `dropdownColor:` from the theme tokens, `borderRadius` for the menu, and an `InputDecoration`
  with `contentPadding` + a `BoxConstraints(minHeight:)` for the 48dp target. A current value the
  list doesn't know (a newer server-side option) must stay visible in the menu, never dropped;
  an unknown current value shows the hint instead.

## Tooling
- Run `dart format` (or the project formatter) BEFORE anchoring a patch to Dart files, and
  re-anchor against the FORMATTED text — the formatter may have rewrapped the line, and a stale
  anchor silently matches nothing (the edit 'succeeds' as a no-op and the test count never moves).
  Assert the insertion actually landed (the collected test count moves) before trusting a green run.
- aapt/apkanalyzer on the merged manifest is the fastest manifest-claims check; reading the merged
  file works too.
