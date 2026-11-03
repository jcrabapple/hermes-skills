# Device-side OAuth testing (Custom Tabs + server-side grants)

Depth for Android apps using custom-scheme OAuth redirects on emulators. Keep the app's own redirect-URI/manifest rules in project docs; this file covers how to drive and verify the flow.

## Basic custom-scheme redirect test

- The app must be resolvable for `android.intent.action.VIEW` on the custom scheme before any redirect fires. On AOSP emulator images a custom-scheme `am start -d <url>` can open a ResolverActivity chooser (only Chrome/WebView Tester handle the scheme); dismiss the chooser, then bring MainActivity back with `am start -n <pkg>/<activity>` — the app still receives the redirect intent.
- To verify the post-OAuth state machine end-to-end without a real browser, drive the instance server side: capture `code_challenge`/`state`/`client_id` from the outgoing authorize URL, mint a Doorkeeper access grant server-side, fire the redirect URI back via `am start`, then check UI text and `shared_prefs` ciphertext (`run-as <pkg> cat shared_prefs/*.xml` must contain no plaintext token).
- Capture full logcat during the flow and grep for `access_token`/`client_secret`/`code_verifier`/`Bearer`. Any hit is a leak finding, not noise.

## Automated Custom Tabs login

- Re-read the web DOM after each state change. `uiautomator` may first expose only Chrome chrome; once web fields appear, tap from the dumped bounds and re-dump after every submit, because a failed login clears the password and scrolls the form.
- `Ctrl+A` is not reliable inside a web input: clear a polluted field with `MOVE_END` (keyevent 123) plus repeated `DEL` (67), verify the field is empty in the dump, then type once.
- Close the Custom Tab with its X to return to the app; `am start` on MainActivity may only bring the task forward without processing a redirect already delivered.
- Permission text and added scopes change the page height: a stored coordinate for the Authorize button can point at the permissions card. Re-dump and tap the current bounds.
- After `pm clear com.android.chrome`, the next Custom Tab is Chrome FirstRun. Tap "Stay signed out" at the clickable bounds below the label (the label's own y can do nothing), skip the Google account setup that may follow, then verify `mCurrentFocus` is CustomTabActivity before assuming the authorize page loaded.

## Server-side grants

- Pick a fresh CDP forward port per emulator. A `adb forward tcp:9222 localabstract:chrome_devtools_remote` can already be bound to the desktop's Chrome or another emulator; if `/json` returns an unexpected browser, pick the next port (`tcp:9223`, `tcp:9224`, ...) instead of trusting the old mapping.
- Mint a grant only from the CURRENT authorize request. `dumpsys activity activities` accumulates stale intents and its `state=` regex also matches activity lifecycle lines, so first/last `state=` matches can come from an old flow and the app rejects the redirect as a state mismatch. Read the focused Custom Tab's URL via `adb forward tcp:<port> localabstract:chrome_devtools_remote` + `GET http://127.0.0.1:<port>/json`, or the focused CustomTabActivity's intent block, and use exactly that `state`/`code_challenge`.
- CDP is reliable for reading the authorize URL and hidden form fields; do not assume a CDP click/`requestSubmit` actually navigates. Treat CDP as inspection, not form automation.
- A logged-in browser session can auto-authorize before a grant can be minted. If the test needs a different account, use a browser session that is not already authorized for that app.
- Stop at credential-consent walls: do not reset passwords, read credential storage, or take another blocked path to the same secret. Report the blocker and scope what remains verifiable; silence is not consent.
