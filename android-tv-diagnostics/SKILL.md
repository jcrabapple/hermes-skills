---
name: android-tv-diagnostics
version: 1.0.0
author: jason
description: Use when diagnosing an Android TV / smart TV on the LAN.
metadata:
  hermes:
    tags: [android, tv, adb, diagnostics]
    related_skills: [android-dev, home-assistant-rest]
---

# Android TV diagnostics over the LAN

## When to use

Use when diagnosing a TV-side app on a Google TV / Android TV device on Jason's LAN — slow app after update, crashes, playback issues — via ADB logs and UI automation instead of asking Jason to babysit the remote.

## Procedure

1. **Discover the device via mDNS** (avahi-browse is preinstalled):
   - `timeout 8 avahi-browse -art | grep -iE '_androidtvremote2|_googlecast'` lists TVs and cast devices by friendly name (e.g. "Living Room TV", "Google-TV-Streamer").
   - Resolve an IPv4: `avahi-resolve -n <hostname-from-browse>.local`. avahi-browse `-r` output carries a hostname but not always an IPv4; resolve it explicitly.
2. **Bootstrap adb** (it is not preinstalled on this immutable host): download the official static zip into scratch — `curl -L -o $TMPDIR/platform-tools.zip https://dl.google.com/android/repository/platform-tools-latest-linux.zip && unzip -oq` in the scratch dir. No rpm-ostree/flatpak needed.
3. **Check whether network debugging is reachable before promising anything:** `timeout 3 bash -c '</dev/tcp/<IP>/5555'`. If refused, the device-side switch is off — do not proceed, go to step 4.
4. **Device-side enable needs Jason's hands.** Android TVs do not have wireless-debugging pairing like phones; the path is Settings > System > About > click 'Android TV OS build' 7 times, then System > Developer options > 'Network debugging', then accept the 'Always allow' RSA prompt when `adb connect <ip>:5555` first fires. Ask once, with these exact steps, then act on the answer — including accepting 'skip the TV side, server logs only' as a scope reduction without re-asking later.
5. **Once connected**, offer to drive the UI yourself: `adb shell input keyevent` for D-pad navigation plus screencap + vision analysis to see the screen, so Jason does not have to operate the remote for test cases. Cold-start timing via `adb shell am start -W <package>`; per-package version via `adb shell dumpsys package <pkg> | grep version`.

## Pairing on modern Google TV (Android 12+): TLS wireless debugging, not port 5555

Older notes about `adb connect <ip>:5555` don't apply to recent devices (e.g. Chromecast with Google TV 4K 'sabrina', Android 14). After enabling Wireless/Network debugging they advertise mDNS services instead:
- `_adb-tls-connect._tcp` = the connect port (use `adb connect <ip>:<that-port>`)
- `_adb-tls-pairing._tcp` = pairing service, only advertised while the TV's 'Pair device with pairing code' screen is OPEN
- Pairing: Jason opens that screen and reports the 6-digit code; port comes from the mDNS record: `adb pair <ip>:$(avahi-browse -rtp _adb-tls-pairing._tcp | grep -m1 '^=' | cut -d';' -f9) <code>`
- After pairing, the connect port persists across reconnects. Classic port 5555 stays closed; don't misread that as 'debugging off' — check mDNS first.
- On port-5555 (Network debugging) devices, first-enabling Developer options can leave adbd not started, so the toggle appears not to work. If 5555 is still closed right after enabling, have Jason reboot the device before concluding anything.
- Sibling devices advertise on the same mDNS types too (phones). Confirm identity via `getprop ro.product.model` after connecting, not by the mDNS instance name.

## First-run flow on a freshly signed-in TV app

Sign-in path: welcome screen > Sign In shows a 4-char code + plex.tv/link with a QR. plex.tv/link redirects to a sign-up page (cookie banner first: 'Accept All'); no plex.tv credentials are in the vault, so hand the code to Jason and let him complete the link. After linking: profile picker ('Who's watching?') > first-run 'Review Your Favorite Libraries' (Continue is reached with DPAD RIGHT from the last row, not DOWN) > what's-new carousel (BACK skips it, but BACK on the first slide exits the app entirely). Focus state is only trustworthy from a screencap - never assume a keypress landed.

## Measurement workflow (app transition timing)

One terminal call: `logcat -c`, note `date +%H:%M:%S.%3N`, send the keyevent, then loop `sleep 2; exec-out screencap -p > cap_NN.png` with timestamps, then `logcat -d > log.txt`. Bracket-render time by vision-analyzing an early and late cap, then binary-search. Health signals in the log: `grep -cE 'Skipped.*frames'` (0 = no jank), Choreographer/ANR/Exception lines, GC pauses. Cold start via `am start -W -n <pkg>/<launcher-activity>` (resolve the activity with `cmd package resolve-activity --brief -c android.intent.category.LEANBACK_LAUNCHER <pkg>`; guess-the-activity fails with Error type 3).

- TV apps log almost nothing at default logcat level — do not expect HTTP/OkHttp lines from the app. Take render timing from the screencap timeline and mark the user's click from system lines instead (MediaTek `libPowerHal` logs an INTERACTION boost at the input event). Single-activity Compose apps emit no `Displayed` lines, so activity-transition markers are absent too.

## Debloating (reversible package disabling)

See `references/debloat.md` for the cleanyourtv-style workflow: matching the repo's list to the device codename, batched `pm disable-user` with launcher screencaps between batches, recovery-JSON custody, and the reboot step that turns wireless debugging back off.

## CleanYourTV full launcher with Cast Fix on Chromecast

- Use the list for the exact device (`sabrina` = 4K, `boreal` = HD) and firmware. The keep-cast list preserves stock Home, setupwraith and ambient mode; the full launcher setup disables them and needs Cast Fix for phone casting.
- Before disabling setupwraith, parse `dumpsys wifi` for every `cname=` owner. If any saved network belongs to setupwraith, have Jason forget and rejoin it in Settings, then recheck for `cname=android.uid.system:1000`; disabling the wizard otherwise deletes that network and drops ADB.
- Build and pair Cast Fix before the Home handover. Pairing is `adb shell am broadcast -n com.thayford.castfix/.PairReceiver --ei port <pair-port> --es code <code>` while the TV's pairing dialog is open; success is `result=0, data="paired"`.
- For boot verification, `settings put global castfix_keep_debugging 1` keeps external Wireless debugging available after its run. Delete that setting afterward. A successful boot ends with `Cast credentials loaded`, custom Home restored, and `Casting ready`; transient adb stalls are acceptable only when its retry reconnects and the run reaches that final state.
- Do not revoke all ADB authorizations while Cast Fix is installed: that also deletes its loopback key. Leave Developer options available, but disable USB and Wireless debugging between runs with `settings put global adb_enabled 0` and `settings put global adb_wifi_enabled 0`. Cast Fix enables Wireless debugging only for its boot run.
- Verify the physical YouTube/Netflix buttons, held-volume ramp, and an actual phone cast with Jason. Injected keys do not exercise the launcher's accessibility key service, and credential logs alone do not prove a phone can cast.

## Pitfalls

- A fast result after a server-side fix is not a baseline: if the server's slowness (e.g. synchronous on-the-fly media analysis) was just mitigated the same day, you cannot reproduce the original symptom - say so instead of declaring the client innocent.
- Server-side and client-side are separate suspects for app slowness; check what each side can prove before blaming the app update. A remote media-server's logs may show the real stall (e.g. requests blocked on synchronous background analysis) while the episode data itself is served in milliseconds. Also check log retention first: short rotation windows can erase the pre-update baseline you were about to compare against.
- If a peer agent (hermes-peer-agents skill) owns the media server, task it for the server-log half rather than SSH-ing yourself; keep the two halves in one report.
- If the user's reported slow open does not reproduce on your own scripted click, re-open the SAME item minutes later yourself: instant response means the first request was held server-side (e.g. on-the-fly media analysis of a fresh import completing between the two attempts). One captured slow-open trace plus the server log for that exact minute beats any number of clean sweeps.
