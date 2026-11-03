---
name: android-build-test
description: Build, lint, test, install, and verify Android projects on this machine. Use for Gradle/JDK/toolbox selection, APK discovery, ADB deployment, logcat crash checks, and post-build verification. Project-agnostic; app-specific architecture belongs in separate skills.
category: software-development
version: 1.2.0
author: damien
license: MIT
metadata:
  hermes:
    tags: [android, gradle, adb, emulator, lint, testing]
    related_skills: [android-device-deploy, android-dev]
---

# Android Build and Test

Project-agnostic workflow for Android repositories.

## When to Use

Use for any Android repo build/lint/test/install/logcat/emulator verification on this machine. App-specific architecture and project docs belong in project skills, not here.

## Discovery

1. Inspect `settings.gradle`, `settings.gradle.kts`, and module directories.
2. Find the Gradle wrapper and available tasks.
3. Determine build variants with `./gradlew tasks` or `./gradlew :module:tasks`.
4. Read `local.properties` for SDK location.
5. Select the JDK required by the Android Gradle Plugin.

## Environment

Preferred JDK on this host:

```bash
export JAVA_HOME="$HOME/.local/share/jbr"
export PATH="$JAVA_HOME/bin:$PATH"
java -version
```

If the host lacks build dependencies, use the `hermes-android-build` toolbox and verify the project mount before building.

## Build Workflow

```bash
./gradlew --version
./gradlew :<module>:lint<Variant>
./gradlew :<module>:test<Variant>UnitTest
./gradlew :<module>:assemble<Variant>
```

Use the repository's documented variant. Do not guess module or flavor names. With product flavors, the shorthand task is often ambiguous (`Cannot locate tasks that match ':module:testDebugUnitTest' ... Candidates are: 'testFdroidDebugUnitTest', 'testPlayDebugUnitTest'`); use the fully flavored task name from `./gradlew tasks` in every command, including red-check scripts.

Kotlin Multiplatform projects: JVM-host Android tests run under `:module:testAndroidHostTest` (not `test<Variant>UnitTest`), and modules may have no unit-test task at all — list tasks per module before assuming names. Projects can also pin a repo-local JDK (`~/.jdks/<ver>`); if the AGP version mismatches the host-preferred JBR, export that project's `JAVA_HOME` for the build instead of switching the host default.

For resource changes or suspiciously stale output:

```bash
./gradlew :<module>:clean :<module>:assemble<Variant>
```

## APK Verification

Locate the generated APK under `<module>/build/outputs/apk/` and verify:

```bash
aapt dump badging /path/to/app.apk | head
sha256sum /path/to/app.apk
```

Check package name, version, label, minimum SDK, and expected build variant.

## Device Verification

```bash
adb devices
adb install -r -g /path/to/app.apk
adb shell monkey -p <package.name> 1
adb logcat -d -t 300 AndroidRuntime:E '*:S'
```

For a clean-install test:

```bash
adb shell pm clear <package.name>
adb install -r -g /path/to/app.apk
```

Only clear data when appropriate because it destroys local app state.

## Required Evidence

Before reporting success:

- Build command exited 0.
- Unit tests/lint passed, or absence of those tasks is explicitly reported.
- APK exists and package metadata is correct.
- Installation succeeded on the intended device/emulator.
- App launched.
- Recent logcat contains no crash for the package.

## Wireless ADB (Jason's S26 Ultra)

The phone is already paired with this desktop (pairing is one-time; re-pair only if the phone forgets it). Its connect port changes on every Wireless debugging toggle/reboot, so discover it rather than reuse an old one:

```bash
export PATH=$HOME/Android/Sdk/platform-tools:$PATH
# adb's own mDNS (openscreen) often lists nothing on this host; avahi works:
avahi-browse -rtp _adb-tls-connect._tcp | grep '^=' | grep IPv4   # field 8 = IP, 9 = port
adb connect <ip>:<port>
adb devices -l            # may list the phone twice (ip:port + adb-<serial>._adb-tls-connect._tcp); always pass -s <ip>:<port>
```

- New pairing: the user reads the `IP:port` + 6-digit code from Settings > Developer options > Wireless debugging > Pair device with pairing code; `adb pair <ip:port> <code>` (the pairing port differs from the connect port). The code is single-use and short-lived, so it's fine to use it when the user pastes it.
- The phone has a Samsung Work profile (user 10): `pm list packages` without `--user 0` prints a SecurityException for user 10 before the list. Use `pm list packages --user 0`, and install to the personal profile with `adb install --user 0 -r`.
- Phone: SM-S948U1, Android 17 (API 37). Emulator AVD `test_api36` is the fallback.

## Release Builds (Flutter)

- **Declare INTERNET in `src/main/AndroidManifest.xml`.** Flutter's template only puts it in `src/debug`, so every debug build works and every release build is silently offline. Check with `aapt2 dump permissions app-release.apk | grep INTERNET`.
- **Real signing key before the first release install.** Android refuses to update an app signed with a different key (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`), so switching a device from a debug-key install to the release key costs one uninstall (local data lost). Create the key first, keep it outside the repo (`~/.config/<app>-signing/`, 0700, random password written straight into `key.properties`, never printed), and warn the user before promising an in-place update.
- **Verify the signer, don't assume it:** `apksigner verify --print-certs` (needs `JAVA_HOME` set, else it prints nothing) and fail if the DN is `CN=Android Debug`.
- **Give debug builds `applicationIdSuffix = ".debug"` and a distinct label** so test installs don't overwrite the daily release install. Static `shortcuts.xml` hardcodes `targetPackage`, so the debug variant needs its own copy under `src/debug/res/xml/`.
- **Launch/splash colors:** replace the template's white `launch_background` and `?android:colorBackground` with the app's bg color (light in `values`, dark in `values-night`), plus `values-v31` `windowSplashScreenBackground` for Android 12+.

## Common Pitfalls

- **Deadline-proof poll loops should be a shared test helper, not per-class copies.** When several integration test classes need the same bounded real-time stage wait (monotonic `nanoTime` deadline, `waitForIdle` polling, stage-named failure), extract one file-level helper and delegate to it; two near-identical deadline loops drift apart and one fix fails to propagate. Keep the stage label at the call site so a timeout names which step failed.
- **ktlint and detekt fight over line wrapping.** detekt's `MaxLineLength` (default 120) is tighter than ktlint's style rules, and ktlint's `function-signature` rule rewrites a hand-wrapped expression body back onto one long line. For any signature that would exceed the limit, use a block body with a local `val` (ktlint does not collapse block bodies), and never run `ktlintFormat` after hand-wrapping expression bodies.
- **detekt's `MatchingDeclarationName` compares every top-level class against its FILE name.** A correctly-written class in a misnamed file fails lint; rename the file or move the class, do not suppress.
- **detekt's `TooManyFunctions` caps functions per file/object/class** (default threshold 11). When a repository, DAO, or Hilt `object` module trips it, split the API into a smaller seam file (e.g. a separate DI module for one feature's providers) instead of raising the limit.
- **detekt's `ComplexCondition` caps a single condition at 3 terms.** When a review fix grows an `if`, extract a named boolean before the condition (`val contextResolved = ...`) instead of suppressing the rule; in a Compose composable, compute it before the returned tree so it stays a normal local val.
- **A multi-stage gate (unit tests → ktlint/detekt) can pass every test and still exit non-zero.** Read the TEST RESULTS line from the log before diagnosing — a lint-stage failure is formatting/style, not a broken feature.
- **`~/.gradle/gradle.properties` pins `org.gradle.java.home` to JDK 21**, which beats `JAVA_HOME`. Projects whose Kotlin/Java targets need 17 fail with "Inconsistent JVM-target compatibility (17 vs 21)". Override per build with `./gradlew -Dorg.gradle.java.home=$HOME/.jdks/jdk-17.0.21+9 ...` (JDK 17 lives in `~/.jdks`); don't edit the global file.
- **AGP incremental resource merge can keep stale `<style>` definitions** (a fixed `parent=` still errors as "resource style/X not found"). Delete `app/build/intermediates/incremental/<variant>/merge<Variant>Resources` and `app/build/intermediates/merged_res/<variant>` before rebuilding. Also: the merger drops `parent=""`, so a dotted style name like `Widget.Foo.Bar` falls back to the implicit parent `Widget.Foo`; give such styles a real parent (`android:Widget`, `android:Widget.TextView`).
- **A res dir listed in two source sets breaks incremental merges.** If `build.gradle` puts `src/main/res` in both `main` and a flavor's `res.srcDirs` (Fedilab does), `merger.xml` lists every file twice and editing a `values` file can drop the default-config entry: symptoms are `Duplicate resources` for a single path, `Resources$NotFoundException`, or `Can't convert value at index N to dimension: type=0x1` at inflate. After resource edits, `rm -rf app/build/intermediates/incremental/*/merge*Resources app/build/intermediates/merged_res app/build/intermediates/packaged_res` before building. Never start a background build while still writing resource files; lint captures the half-written snapshot.
- **Lint counts androidTest and debug-source-set references as resource usage.** Referencing a dead resource from a test (or aliasing it to a token) makes `UnusedResources` go quiet, which looks like a lint improvement and is actually masking. When lint totals drop unexpectedly, diff the fingerprints before claiming a fix. For an intentionally ahead-of-use token library, `tools:ignore="UnusedResources"` on the `<resources>` root does work.
- **Kanban worker scopes are capped at 4GB `MemoryMax`, and Gradle/Kotlin daemons are shared across cgroups.** A daemon spawned by one worker serves later builds from other agents (and you) while charged to that worker's scope, then the memory-cgroup OOM killer takes it: the symptom is "Gradle build daemon disappeared unexpectedly" plus "Memory cgroup out of memory: Killed process ... (java)" in `journalctl -k`. When agents build in parallel, run Gradle with `--no-daemon -Pkotlin.compiler.execution.strategy=in-process` (wrap it in a locked script so nobody calls `./gradlew` raw). Check a scope's cap with `cat /sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/<scope>/memory.max`.
- **Never wrap an already-locking build script in an outer `flock`.** If `scripts/gradlew-locked.sh` or `scripts/gate.sh` acquires `$HOME/.gradle/hermes-android-gate.lock` itself, calling `flock $HOME/.gradle/hermes-android-gate.lock scripts/gradlew-locked.sh ...` self-deadlocks before any Gradle process starts and blocks every other lane. Invoke the locked script directly; use exactly one lock owner.
- **MockWebServer FIFO `enqueue()` order is meaningless when concurrent clients race on separate connections.** The request that arrives at the server first gets the first enqueued response regardless of which call sent it, so a loaded CI runner can swap older/newer pages between two concurrent fetches and fail a test with deterministic wrong data. Key responses to the request instead: a `Dispatcher` that selects by paging params (`max_id=`/`min_id=` in `request.path`) makes every response correct regardless of connection-arrival order.
- **A virtual-time timeout inside `runTest` cannot meter real IO.** `runTest`'s scheduler advances virtual time instantly when the test coroutine suspends, so `withTimeoutOrNull(250) { deferred.await() }` can expire without waiting at all and silently skip the rendezvous it exists to establish. Bound peer waits in REAL time via `withContext(Dispatchers.Default) { withTimeoutOrNull(...) { ... } }` and fail loudly (assert on the null result) when the peer never arrives.
- **A concurrency test that waits for a peer with `withTimeoutOrNull` silently skips its own setup when the timeout wins.** A test starting two coroutines and waiting for the second's observable effect via a silent-timeout fallback proceeds past the wait even when a loaded scheduler (CI) never got the second coroutine started — the race the test exists to pin is never established and the assertion runs on a vacuous interleaving. Wait for a peer with a bounded timeout that FAILS the test when it never arrives (assert/`error` on the null result), never a fallback-to-continue; local green runs prove nothing because the race window almost never trips locally.
- **`View.isShown()` is always false for views rendered off-screen** (inflated, measured and drawn into a Bitmap, never attached to a window): the parent walk ends at null instead of a ViewRootImpl. Screenshot-fixture verifiers must walk ancestors to the fixture root checking `getVisibility() == VISIBLE` instead.
- **Scope fixture-verifier queries to the component's own subtree.** A bounds check that gathers views by type from the fixture root picks up containers outside the component under test (e.g. the host screen's outer card), so the measured child gets compared against the wrong parent and fails while the UI is correct. Start each walk from the component's root id, not the fixture root.
- **Bound fixture measurement before allocating the screenshot bitmap.** Measuring a fixture with no height cap lets a scrolling child grow to an enormous height, and the OOM lands at bitmap creation where the stack points nowhere useful. Measure with a bounded spec and fail with the measured size before allocating.
- **Tests that inject a gating flag cannot see the classifier that sets it.** Fedilab's rollout tests all set `KEY_FRESH_INSTALL` themselves, so 155 green tests missed that real clean installs were classified EXISTING (`Account.getAll()` returns null for zero rows and for errors; the code mapped null to "1 account"). Before shipping any first-run/migration behavior, do a real cold install (`adb uninstall` then `adb install`), launch, and read the prefs back (`adb shell run-as <pkg> cat shared_prefs/<pkg>_preferences.xml`), then check the rendered accent by sampling screenshot pixels instead of trusting a description.
- **A test can leave the emulator rotated** (`user_rotation=1`, ROTATION_90); `values-land` then silently changes resolved dimens. Pin portrait before device suites (`settings put system accelerometer_rotation 0; settings put system user_rotation 0`) and set `configuration.orientation` explicitly in resource-contract tests.
- **Emulator `test_api36` has ~420MB free on /data** (5.8G image). `INSTALL_FAILED_INSUFFICIENT_STORAGE` appears when replacing a ~50MB APK in place; `pm trim-caches 8G` recovered ~95MB of accumulated cache once, so run it before each suite. Uninstall your own stale app/test pair first (never other projects' apps), and only one flavor's pair fits at a time.
- **A view missing `layout_width`/`layout_height` compiles fine and crashes at inflate time.** After bulk XML edits (especially by coder agents), run a static check for it; `~/projects/Fedilab-upstream/tools/redesign/check_layouts.py` is a reusable one (strips comments, honours styles that set sizes).
- **Second emulators are not categorically broken, but verify before relying on one.** Past second instances (new AVD, `-read-only` clone, `-gpu host` or `guest`) SEGV'd or crash-looped SurfaceFlinger/system_server; a second API26 AVD launched with `-gpu host` under `systemd-run` has since booted and cold-launched an app alongside `emulator-5554`. Start any second instance the same way, poll for `sys.boot_completed`, and treat a hang/crash-loop as the historical failure mode returning. If `emulator-5554` is shared with another session, check `dumpsys window | grep mCurrentFocus` before each screenshot; another app's ANR dialog can steal focus.
- `monkey -p <pkg>` can launch the wrong launcher activity in debug builds that bundle LeakCanary. Use `am start -n <pkg>/<activity>`; resolve it with `cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER <pkg>`.
- For a long-lived logcat capture during a live device test, run it under `systemd-run --user --unit=<name>` (`adb -s <serial> logcat -v time > file 2>&1`), never as a bare background process — background terminal processes are killed at turn end, and a manual user test spans turns. Clear the buffer (`logcat -c`) right before launch so the capture holds only the session's lines.

- `JAVA_HOME` points to a JRE or incompatible JDK.
- Host and toolbox use different Android SDK paths.
- Gradle daemon cached an old JDK; stop it with `./gradlew --stop`.
- Resource changes appear stale; clean the module before rebuilding.
- Reinstall preserves preferences and databases, masking fresh-install behavior.
- OAuth redirect schemes must match manifest placeholders across every build variant.
- **OAuth Custom Tabs and server-grant testing** moved to `references/oauth-device-testing.md` — redirect verification, DOM re-reads, current-state extraction, and consent walls.
- Build success alone does not prove runtime success. Always launch and inspect logcat.
- **When testing a re-entry variant of a screen (e.g. 'Add account' while already signed in), remember a shared ViewModel may already be in its terminal state.** The re-entry route re-renders with the old state and its `LaunchedEffect(state)` side effect fires instantly, so the feature looks broken on device even though a fresh process works. If the regression is real, the fix is a keyed/fresh ViewModel per entry point (or a dedicated reset), not a device-test workaround.
- **Cross-check the OAuth scope string against the endpoint scope matrix before a live login.** Granular scopes do not imply each other: one endpoint can need `read:follows` and another `read:lists`, so a signed-in Home timeline can still hide 401/403 on profile-relationship or list calls. Fix the requested scopes before blaming the repository/UI.
- **Rerun a failed Robolectric/Compose UI test focused and full-class before diagnosing.** One full-suite failure that passes on rerun is a timing/interference signal, not proof of a regression; check CI's own result instead of shipping a speculative fix.
- **Never run a red-check or scratch mutation while a gate/build is running in the same tree.** The gate builds whatever the working tree contains at compile time, so a red-check's temporary revert of production files can be compiled and executed by the concurrently running gate, producing failures in tests the change never touched. Serialize verification mutations with gates, or run the mutation on a separate worktree, and confirm the restored tree matches the commit before trusting the clean gate's result.
- **A fixed short wall-clock deadline in a UI/redirect poll loop is load-sensitive.** A 5 s `awaitCondition` around a sign-in/redirect flow can complete in 9 s under host load (another build, emulator, or pg_dump), so a passing run locally proves nothing about CI. Give poll loops a CI-appropriate real-time bound (20-30 s) that fails loudly at the bound; keep every assertion unchanged rather than widening only the one that happened to trip.
- **Robolectric + Compose UI tests in `:app` need the test manifest wired explicitly** (`android.testOptions.unitTests.includeAndroidResources = true`, `testManifest`/test-app dependency on the main manifest) — adding the `AuthRoute` test class without wiring does not fail at configure time, it silently drops the tests from the count; confirm the new tests appear in the gate's per-module test totals before claiming coverage.
- **A red-check on a guard behind a cancellation is vacuous unless the cancellation path is broken too.** Inverting only a `generation != accountGeneration` guard can leave the targeted test green because the earlier `job?.cancel()` wins the race and removes the stale result before the guard runs. For red-checks on stale-result/account-switch defense, remove (or invert) the cancellation AND the guard, then prove the named test fails; the guard may still be the second line of defense, not the one the test exercises.
- **Compose test APIs drift with the BOM.** On current Compose BOM/ui-test, `performImeAction()` takes NO argument (it performs the field's declared action; the framework itself fails a field left at `Default`), semantic config lookup must use `androidx.compose.ui.semantics.getOrNull(config, key)` (the `config[key]` operator throws when the key is absent), and `isHeading()` is a built-in matcher for heading semantics. Check the installed BOM's signatures before writing a matcher, not from memory.
- **Derive the launch package from `aapt dump badging`, not the source package.** Flavor `applicationIdSuffix` (e.g. `.debug`) means the base package fails `cmd package query-activities` and `am start` with `Activity class ... does not exist`. Use the suffixed application id with the unchanged activity name.
- **`aapt` is not on PATH by default** on this host; invoke the versioned binary directly (`$ANDROID_HOME/build-tools/<version>/aapt`) rather than assuming an SDK PATH entry.
- **Emulator 36.3.10 SEGVs on cold boot with software rendering on this host (2026-10-10)**: `test_api36` (android-36.1 playstore image) dumps core ~30-45 s in under `-no-window` with `-gpu swiftshader_indirect`, `-gpu guest`, `-gpu off`, and `-feature -Vulkan` alike. Crash is deterministic: `RenderThread` SIGSEGV inside the packaged `lib64/gles_swiftshader/libGLESv2.so` (visible via `coredumpctl info <pid>`). **Fix, verified: launch with `-gpu host`** — boots headless in ~30 s, stable. Also new today: `-wipe-data` erased the saved adb trust, so headless re-auth needs the on-screen dialog once; tap through by launching windowed (drop `-no-window`) and answering the "Allow USB debugging?" prompt (console `event mouse <x> <y> 0 <1|0>` works; window-coordinate clicks from the host don't reach the guest), checkbox + Allow, then relaunch headless. Launch as `systemd-run --user --unit=<name>` so a tool timeout or turn-end doesn't kill it, and wait with short polls, never one long blocking `adb wait-for-device`. Platform `android-37` installs as `platforms;android-37.0` via the SDK's `cmdline-tools/latest/bin/sdkmanager` (no bare `android-37`).
- **Emulator fails to boot or goes offline**: If `adb_emulator_wait_boot` times out or `adb_devices` shows the emulator as offline shortly after launch, inspect `adb_logcat -d -t 300 AndroidRuntime:E '*:S'` for crash logs and check the emulator's launch log (`emulator -avd <name> -verbose` for manual inspection). On this host never use `swiftshader_indirect` as a fallback for boot problems — it is the crasher (see the SEGV pitfall above); use `-gpu host`.

## Golden/Fixture Diffs

- Compare tools that exit non-zero on any change can't distinguish "new fixtures added" from "existing fixtures regressed". Read the diff output, not just the exit code: additions that were just approved are success; a changed hash on an existing golden is a regression or a deliberate redesign needing re-approval.
- When a device run fails, classify each failure as product bug, test bug, or environment drift before routing a fix round — hidden-view width 0, wrong reference view, and rotated emulator all look identical in a failing count.

## Responsive-Layout Device Check
For a small-screen / large-font device gate on the emulator, drive settings directly and always restore them:

```bash
adb shell wm density 540                 # ~320dp on a 1080p device
adb shell settings put system font_scale 1.3
# relaunch app, screencap, uiautomator dump, then RESTORE:
adb shell wm density reset
adb shell settings put system font_scale 1.0
```

Judge the screenshot for overlap/clipping/overflow (e.g. with a vision pass on the PNG), and read the uiautomator dump for text bounds — a pass on both is the gate. Restore density and font_scale immediately after capture: a forgotten density change silently poisons every later suite on that emulator (rotated-dpi dimens, failed bounds assertions).

## References

- `references/mastodon-4.6-api.md` documents generic Mastodon API compatibility useful to Android Mastodon clients.
- Project-specific build instructions should live with that project's skill or repository documentation, not here.
