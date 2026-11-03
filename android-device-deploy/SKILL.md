---
name: android-device-deploy
version: 1.1.0
author: damien
license: MIT
metadata:
  hermes:
    tags: [android, adb, adb, deploy, sideload, apk-signing]
    related_skills: [android-dev]
description: Use when sideloading an APK to Jason's Android devices.
---

# Deploying APKs to Jason's Android devices

## When to Use

Sideloading an APK, installing/updating an app on the phone, emulator, or TV, testing an APK build against a device, or signing/release-building an APK before install.

## Procedure

1. Locate adb: `~/Android/Sdk/platform-tools/adb` (not on PATH; no SDK env vars set).
2. Run `adb devices` FIRST and pick the transport explicitly. Never install without `-s <transport>` — three devices are routinely attached and the default target is whichever connected last.
3. Identify the target before installing: `adb -s <dev> shell getprop ro.product.model` and `ro.build.version.sdk`. Match the model, not the address format — see references/devices.md.
4. Check for a same-package install on the target first (`pm list packages --user 0 | grep <pkg>`, then `dumpsys package <pkg>` for versionName/installer). Installing a release package that collides with a differently-signed build of the same app fails with a signature mismatch, so pick the right package name (e.g. a debug suffix vs the release package) BEFORE building or signing.
5. Verify APK integrity when a release ships a checksum: `sha256sum -c file.apk.sha256` from the download directory. Write the checksum file verbatim first (`curl -o`), then `sha256sum -c file.apk.sha256` directly; do NOT build the check line by hand with echo.
6. Install: `adb -s <dev> install --user 0 -r app.apk`.
7. Verify: the install output must say `Success`.
8. Smoke-test a user-facing install: launch it, confirm the foreground activity (`dumpsys window | grep mCurrentFocus`), then check `adb -s <dev> logcat -d -b crash | grep -i <pkg>` for crashes. See references/smoke-test.md.

## Signing an unsigned release APK

Zipalign BEFORE signing — apksigner's v2/v3 signature covers the whole file, so signing first then zipalign invalidates it. Use the newest build-tools: `BT=$(ls -d ~/Android/Sdk/build-tools/*/ | sort -V | tail -1)`. With a PKCS12 keystore:

    ${BT}zipalign -f -p 4 unsigned.apk aligned.apk
    ${BT}apksigner sign --ks release.jks --ks-key-alias <alias> --ks-pass file:storepass --out signed.apk aligned.apk
    ${BT}apksigner verify --print-certs signed.apk

- Pass ONLY `--ks-pass file:...`. Setting `--key-pass` to the same file makes apksigner read it twice and fail with "end of file reached"; PKCS12 key and store passwords are the same, so omit it.
- Keygen: `keytool -genkeypair -keystore release.jks -storetype PKCS12 -alias <alias> -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=..." -storepass:file storepass`. Create the key dir with `chmod 700` and a `umask 077` storepass file; never echo the password. Record the keystore path and cert SHA-256 in memory — an app updated under one signing key must keep that key forever, or updates require uninstall (data loss).
- Signing key material lives per-project under ~/.config/<project>-signing/ (see references/signing-keys.md for standing keys).

## Pitfalls

- Check `ro.build.version.sdk` on the target device before installing any APK built for a recent minSdk — an `INSTALL_FAILED_OLDER_SDK` failure means you picked the wrong device, not a broken APK.
- If a device shows `offline` or connect fails, disconnect it (`adb disconnect <dev>`) and check the other transports in `adb devices` before diagnosing the network; the right device is often already connected under a different transport.
- When the remembered `ip:port` form (e.g. `192.168.1.190:39611`) shows `device not found`, do NOT `adb connect` by hand — the mDNS TLS transport is usually already connected under a different name. Discover the current transport with `avahi-browse -rtp _adb-tls-connect._tcp` (grep lines starting with `=`; gives name, IP, port, and the `_adb-tls-connect._tcp` service string to pass to `-s`), then confirm with `adb devices -l`. mDNS transport names change per session; hardcoding a past one fails even when the phone is reachable.
- Debug builds with extra launcher entries (e.g. LeakCanary) open an Android chooser for the plain MAIN/LAUNCHER intent. Launch via `monkey -p <pkg> -c android.intent.category.LAUNCHER 1` or the activity component directly instead, then read focus from `dumpsys window`.

## References

- references/devices.md — the standing device/transport table and model→transport mapping.
- references/signing-keys.md — standing keystore locations and cert fingerprints for signed installs.
- references/smoke-test.md — post-install launch + crash-check recipe.