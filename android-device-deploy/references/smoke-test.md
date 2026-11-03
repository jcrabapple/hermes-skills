# Post-install smoke test

After installing an APK for the user, verify it actually launches before reporting success:

```bash
adb -s <dev> logcat -c
adb -s <dev> shell monkey -p <pkg> -c android.intent.category.LAUNCHER 1   # dodges chooser dialogs
sleep 5
adb -s <dev> shell dumpsys window | grep -m1 mCurrentFocus      # expect the app's activity
adb -s <dev> logcat -d -b crash | grep -i <pkg>                  # expect no matches
```

- Use `monkey` or the explicit activity component (`am start -n <pkg>/<activity>`), not the plain MAIN/LAUNCHER intent: debug builds carrying extra launcher entries (LeakCanary et al.) open an Android chooser on the plain intent and the launch silently doesn't happen.
- `logcat -b crash` empty for the package = clean launch; report a crash trace verbatim if found.
